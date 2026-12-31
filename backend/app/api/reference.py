from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import City, JobCategory, Locality

router = APIRouter(prefix="/api/reference", tags=["reference"])


@router.get("/cities")
def cities(db: Session = Depends(get_db)):
    return [{"id": c.id, "name": c.name, "slug": c.slug, "state": c.state}
            for c in db.scalars(select(City).where(City.is_active.is_(True)).order_by(City.name))]


@router.get("/localities")
def localities(city_id: int = Query(gt=0), db: Session = Depends(get_db)):
    city = db.get(City, city_id)
    if not city or not city.is_active:
        raise HTTPException(404, "City not found")
    return [{"id": l.id, "city_id": l.city_id, "name": l.name, "pincode": l.pincode}
            for l in db.scalars(select(Locality).where(Locality.city_id == city_id).order_by(Locality.name))]


@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    return [{"id": c.id, "name": c.name, "slug": c.slug, "icon_name": c.icon_name,
             "requires_license": c.requires_license, "sort_order": c.sort_order}
            for c in db.scalars(select(JobCategory).order_by(JobCategory.sort_order))]
