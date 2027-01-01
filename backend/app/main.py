from urllib.parse import urlsplit

from app.api import (
    admin,
    internal,
    applications,
    auth,
    chat,
    engagements,
    escrow,
    jobs,
    notifications,
    profiles,
    reference,
    reviews,
    verifications,
)
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.db.session import get_db
from app.models import City, JobCategory, Job, Engagement
from sqlalchemy import text, select, func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

settings = get_settings()
app = FastAPI(title="EMPOWER", version="0.1.0")
app.state.limiter = limiter
app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    if request.url.path.startswith("/api/auth/"):
        return JSONResponse(
            {"detail": [{"msg": e["msg"]} for e in exc.errors()]}, status_code=422
        )
    return await request_validation_exception_handler(request, exc)


@app.middleware("http")
async def cookie_csrf_guard(request: Request, call_next):
    if request.url.path != "/api/internal/lifecycle-sweeps" and request.method in {
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
    }:
        origin = request.headers.get("origin")
        if not origin:
            referer = urlsplit(request.headers.get("referer", ""))
            origin = (
                f"{referer.scheme}://{referer.netloc}"
                if referer.scheme and referer.netloc
                else None
            )
        if origin != settings.frontend_url:
            return JSONResponse({"detail": "Untrusted request origin"}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    if (
        request.url.path.startswith("/api/reference/")
        and response.status_code == 200
        and request.method == "GET"
    ):
        response.headers["Cache-Control"] = "public, max-age=300"
    if request.url.path.startswith(
        (
            "/api/auth",
            "/api/admin",
            "/api/internal",
            "/api/disputes",
            "/api/profiles",
            "/api/jobs",
            "/api/applications",
            "/api/engagements",
            "/api/conversations",
            "/api/notifications",
        )
    ):
        response.headers["Cache-Control"] = "no-store"
    return response


app.include_router(internal.router)
app.include_router(admin.participants)
for module in (admin, engagements, escrow, chat, reviews, notifications):
    app.include_router(module.router)
app.include_router(jobs.router)
app.include_router(applications.router)
app.include_router(auth.router)
app.include_router(reference.router)
app.include_router(profiles.router)
app.include_router(verifications.router)


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return JSONResponse(
            {
                "status": "error",
                "database": "unreachable",
                "environment": settings.environment,
            },
            status_code=503,
        )
    return {
        "status": "ok",
        "database": "connected",
        "environment": settings.environment,
    }


@app.get("/api/public/overview")
def overview(response: Response, db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    cities = {
        city.id: dict(id=city.id, name=city.name, open_jobs=0, top_categories=[])
        for city in db.scalars(select(City).where(City.is_active).order_by(City.name))
    }
    samples_by_city = {}
    count = func.count(Job.id)
    groups = (
        select(
            Job.city_id, JobCategory.name, count, count.filter(Job.is_sample_listing)
        )
        .join(JobCategory, JobCategory.id == Job.category_id)
        .where(Job.status == "OPEN", Job.city_id.in_(cities))
        .group_by(Job.city_id, JobCategory.name)
        .order_by(count.desc(), JobCategory.name)
    )
    for city_id, category, jobs, samples in db.execute(groups):
        city = cities[city_id]
        city["open_jobs"] += jobs
        if samples:
            samples_by_city[city_id] = samples_by_city.get(city_id, 0) + samples
        if len(city["top_categories"]) < 3:
            city["top_categories"].append(dict(name=category, open_jobs=jobs))
    return {
        "sample_jobs": sum(samples_by_city.values()),
        "listing_groups": [
            dict(city_id=key, is_sample_listing=sample, open_jobs=amount)
            for key, city in cities.items()
            for sample, amount in (
                (True, samples_by_city.get(key, 0)),
                (False, city["open_jobs"] - samples_by_city.get(key, 0)),
            )
            if amount
        ],
        "open_jobs": db.scalar(select(count).where(Job.status == "OPEN")),
        "categories": db.scalar(select(func.count(JobCategory.id))),
        "active_cities": len(cities),
        "cities": list(cities.values()),
        "completed_engagements": db.scalar(
            select(func.count(Engagement.id)).where(Engagement.status == "COMPLETED")
        ),
    }
