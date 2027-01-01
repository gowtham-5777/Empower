"""Run from backend: python -m app.db.seed [--demo] [--showcase]. Migrate before seeding."""

import secrets
import argparse
import re
from datetime import date, timedelta, datetime, UTC

from app.core.config import get_settings
from app.core.security import hash_password
from app.models import (
    Application,
    City,
    EmployerProfile,
    Job,
    JobCategory,
    Locality,
    User,
    VerificationDocument,
    WorkerProfile,
)
from app.models.enums import (
    DocType,
    DocumentStatus,
    EmployerType,
    VerificationStatus,
    Workspace,
)
from app.services.matching_service import calculate_match
from sqlalchemy import select
from sqlalchemy.orm import Session

CITIES = {
    "Hyderabad": (
        "Telangana",
        [
            ("Kukatpally", "500072"),
            ("Madhapur", "500081"),
            ("Gachibowli", "500032"),
            ("Kondapur", "500084"),
            ("Ameerpet", "500016"),
            ("Secunderabad", "500003"),
            ("Banjara Hills", "500034"),
            ("Uppal", "500039"),
        ],
    ),
    "Chennai": (
        "Tamil Nadu",
        [
            ("T Nagar", "600017"),
            ("Adyar", "600020"),
            ("Velachery", "600042"),
            ("Anna Nagar", "600040"),
            ("Tambaram", "600045"),
            ("Guindy", "600032"),
            ("Mylapore", "600004"),
            ("Porur", "600116"),
        ],
    ),
    "Bangalore": (
        "Karnataka",
        [
            ("Whitefield", "560066"),
            ("Koramangala", "560034"),
            ("Indiranagar", "560038"),
            ("Jayanagar", "560041"),
            ("HSR Layout", "560102"),
            ("Electronic City", "560100"),
            ("Yelahanka", "560064"),
            ("Marathahalli", "560037"),
        ],
    ),
    "Delhi": (
        "Delhi",
        [
            ("Rohini", "110085"),
            ("Dwarka", "110075"),
            ("Saket", "110017"),
            ("Lajpat Nagar", "110024"),
            ("Karol Bagh", "110005"),
            ("Janakpuri", "110058"),
            ("Mayur Vihar", "110091"),
            ("Connaught Place", "110001"),
        ],
    ),
    "Mumbai": (
        "Maharashtra",
        [
            ("Andheri East", "400069"),
            ("Bandra West", "400050"),
            ("Dadar", "400014"),
            ("Powai", "400076"),
            ("Borivali West", "400092"),
            ("Chembur", "400071"),
            ("Kurla", "400070"),
            ("Lower Parel", "400013"),
        ],
    ),
}
CATEGORIES = [
    ("Driving & Private Chauffeur", "Car", True),
    ("Cooking, Chefs & Catering", "ChefHat", False),
    ("Agriculture & Seasonal Farm Labor", "Sprout", False),
    ("Construction, Masonry & Site Labor", "HardHat", False),
    ("Shop & Retail Assistance", "Store", False),
    ("Warehouse, Loading & Packaging", "Package", False),
    ("Delivery & Local Logistics", "Truck", False),
    ("Housekeeping & Domestic Help", "House", False),
    ("Event & Wedding Staff", "PartyPopper", False),
    ("Electrical & Wiring Services", "Zap", False),
    ("Plumbing & Sanitary Work", "Wrench", False),
    ("Carpentry & Woodwork", "Hammer", False),
    ("Painting & Renovation", "Paintbrush", False),
    ("AC & Appliance Repair", "AirVent", False),
    ("Security & Watchman Services", "Shield", False),
    ("Gardening & Landscaping", "Flower", False),
    ("Tutoring & Academic Coaching", "GraduationCap", False),
    ("Office Admin & Data Entry", "Laptop", False),
    ("Elder Care & Babysitting", "HeartHandshake", False),
    ("Vehicle Mechanic & Roadside Repair", "Wrench", False),
    ("Other / Custom Task", "Shapes", False),
]
DEMO_ACCOUNTS = [
    ("admin@empower.demo", "+919000000001", "Admin"),
    ("worker@empower.demo", "+919000000002", "Verified Worker"),
    ("individual@empower.demo", "+919000000003", "Individual Employer"),
    ("organization@empower.demo", "+919000000004", "Organization Employer"),
]


def slugify(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def seed(
    db: Session,
    *,
    showcase: bool = False,
    demo: bool = False,
    operations: bool = True,
    execution: bool = False,
):
    settings = get_settings()
    if demo and settings.environment == "production":
        raise ValueError("Demo accounts cannot be seeded in production")
    for name, (state, localities) in CITIES.items():
        city = db.scalar(select(City).where(City.name == name))
        if not city:
            city = City(name=name, slug=slugify(name), state=state)
            db.add(city)
            db.flush()
        for locality, pincode in localities:
            if not db.scalar(
                select(Locality).where(
                    Locality.city_id == city.id, Locality.name == locality
                )
            ):
                db.add(Locality(city_id=city.id, name=locality, pincode=pincode))
    for order, (name, icon, licensed) in enumerate(CATEGORIES, 1):
        if not db.scalar(select(JobCategory).where(JobCategory.slug == slugify(name))):
            db.add(
                JobCategory(
                    name=name,
                    slug=slugify(name),
                    icon_name=icon,
                    requires_license=licensed,
                    sort_order=order,
                )
            )
    db.flush()
    if showcase:
        seed_showcase(db)
        db.flush()
    if demo:
        city = db.scalar(select(City).where(City.name == "Hyderabad"))
        locality = db.scalar(
            select(Locality).where(
                Locality.city_id == city.id, Locality.name == "Kukatpally"
            )
        )
        category = db.scalar(select(JobCategory).where(JobCategory.sort_order == 1))
        for index, (email, phone, label) in enumerate(DEMO_ACCOUNTS):
            # Never reset passwords, promote existing users, or overwrite real profiles.
            if db.scalar(select(User).where(User.email == email)):
                continue
            user = User(
                email=email,
                phone=phone,
                password_hash=hash_password(settings.demo_password.get_secret_value()),
                is_admin=index == 0,
            )
            db.add(user)
            db.flush()
            if index == 0:
                continue
            common = {
                "user_id": user.id,
                "city_id": city.id,
                "locality_id": locality.id,
                "onboarding_completed": True,
                "verification_status": VerificationStatus.VERIFIED,
            }
            if index == 1:
                db.add(
                    WorkerProfile(
                        **common,
                        full_name="Arjun Kumar",
                        primary_category_ids=[category.id],
                        skills=["City driving"],
                        experience_years=3,
                        expected_wage=900,
                        languages=["Telugu", "Hindi"],
                    )
                )
            else:
                db.add(
                    EmployerProfile(
                        **common,
                        display_name="Priya Sharma" if index == 2 else "Ravi Rao",
                        employer_type=(
                            EmployerType.INDIVIDUAL
                            if index == 2
                            else EmployerType.ORGANIZATION
                        ),
                        business_name="Deccan Logistics Demo" if index == 3 else None,
                        industry="Logistics" if index == 3 else None,
                        business_reg_number="DEMO-REG-0001" if index == 3 else None,
                    )
                )
            db.add(
                VerificationDocument(
                    user_id=user.id,
                    target_workspace=(
                        Workspace.WORKER if index == 1 else Workspace.EMPLOYER
                    ),
                    doc_type=DocType.GSTIN if index == 3 else DocType.DRIVING_LICENSE,
                    doc_number_masked="****DEMO",
                    file_url="demo://synthetic-proof",
                    status=DocumentStatus.APPROVED,
                    reviewer_notes="Synthetic development fixture; no real identity document.",
                )
            )
        db.flush()
        seed_marketplace(db, operations)
        db.flush()
        if execution:
            seed_execution(db)
        db.flush()
        for doc in db.scalars(
            select(VerificationDocument).where(
                VerificationDocument.file_url.like("demo://%"),
                VerificationDocument.auto_score.is_(None),
            )
        ):
            approved = doc.status == "APPROVED"
            doc.document_number_masked = doc.doc_number_masked
            if doc.doc_type == "DRIVING_LICENSE":
                doc.expiry_date = date.today() + timedelta(days=1825)
                doc.license_class = "LMV"
            if approved:
                doc.verified_at = datetime.now(UTC)
            doc.auto_score = 95 if approved else 80
            doc.auto_verdict = "AUTO_VERIFIED" if approved else "MANUAL_REVIEW"
            doc.analysis_report_json = dict(
                pillars=dict(
                    format=30, registry=30, image=20, selfie=15 if approved else 0
                ),
                quality=dict(width=960, height=640, brightness=144, sharpness=340),
                risk_flags=[] if approved else ["SELFIE_REVIEW"],
                reasons=[] if approved else ["Renewal needs a clear selfie."],
            )
        if execution:
            db.flush()
            seed_activity(db)
    db.commit()


# City, locality, category order, title, scope, skill, type, days, rate, unit, seats
DEMO_JOBS = [
    (
        "Hyderabad",
        "Kukatpally",
        1,
        "Private driver for three months",
        "Drive a family to school and office on weekdays. A manual car is provided.",
        "City driving",
        "TEMPORARY",
        90,
        1000,
        "DAILY",
        1,
    ),
    (
        "Hyderabad",
        "Uppal",
        3,
        "Seasonal rice mill crew",
        "Weigh incoming sacks and move packaged rice to storage in teams.",
        "Grain handling",
        "SEASONAL",
        45,
        850,
        "DAILY",
        12,
    ),
    (
        "Hyderabad",
        "Madhapur",
        1,
        "Corporate shuttle drivers",
        "Cover office pickup routes in company vans. Valid licence required.",
        "City driving",
        "CONTRACTUAL",
        60,
        1200,
        "DAILY",
        8,
    ),
    (
        "Hyderabad",
        "Ameerpet",
        5,
        "Shop caretaker for 15 days",
        "Open a stationery store, handle billing and reconcile stock at closing.",
        "Billing",
        "TEMPORARY",
        15,
        800,
        "DAILY",
        1,
    ),
    (
        "Chennai",
        "Mylapore",
        2,
        "Wedding chef for a family celebration",
        "Prepare vegetarian lunches for 80 guests with two kitchen assistants.",
        "South Indian cooking",
        "TASK_BASED",
        3,
        12000,
        "FIXED",
        1,
    ),
    (
        "Chennai",
        "Guindy",
        6,
        "Warehouse loaders",
        "Receive cartons, scan barcodes and stage outgoing shipments.",
        "Packing",
        "TEMPORARY",
        30,
        950,
        "DAILY",
        15,
    ),
    (
        "Chennai",
        "Adyar",
        17,
        "Evening maths tutor",
        "Help a Class 9 student practise geometry three evenings a week.",
        "Algebra",
        "PART_TIME",
        60,
        450,
        "HOURLY",
        1,
    ),
    (
        "Chennai",
        "T Nagar",
        5,
        "Festival counter assistants",
        "Help shoppers select textiles and pack purchases during the festival rush.",
        "Customer service",
        "SEASONAL",
        20,
        900,
        "DAILY",
        9,
    ),
    (
        "Bangalore",
        "Whitefield",
        9,
        "Wedding event staff",
        "Set up banquet tables, direct guests and coordinate meal service.",
        "Guest service",
        "TEMPORARY",
        3,
        1300,
        "DAILY",
        10,
    ),
    (
        "Bangalore",
        "HSR Layout",
        10,
        "Apartment lighting installation",
        "Replace eight ceiling fixtures and check switch connections.",
        "Wiring",
        "TASK_BASED",
        1,
        2400,
        "FIXED",
        1,
    ),
    (
        "Bangalore",
        "Koramangala",
        7,
        "Local delivery riders",
        "Deliver lunch orders within a five kilometre radius. Fuel allowance included.",
        "Navigation",
        "PART_TIME",
        30,
        250,
        "HOURLY",
        14,
    ),
    (
        "Bangalore",
        "Jayanagar",
        16,
        "Terrace garden care",
        "Repot herbs, prune shrubs and inspect drip lines on Saturdays.",
        "Pruning",
        "PART_TIME",
        42,
        750,
        "WEEKLY",
        1,
    ),
    (
        "Delhi",
        "Dwarka",
        4,
        "Site masonry team",
        "Build partition walls at a school extension. Safety equipment provided.",
        "Masonry",
        "CONTRACTUAL",
        50,
        1150,
        "DAILY",
        18,
    ),
    (
        "Delhi",
        "Rohini",
        19,
        "Daytime elder companion",
        "Assist with walks, reading and meals for an older family member.",
        "Companionship",
        "TEMPORARY",
        60,
        22000,
        "MONTHLY",
        1,
    ),
    (
        "Delhi",
        "Saket",
        13,
        "Flat repainting crew",
        "Prepare walls and apply two coats in a two bedroom flat.",
        "Interior painting",
        "TASK_BASED",
        5,
        6200,
        "FIXED",
        3,
    ),
    (
        "Mumbai",
        "Andheri East",
        18,
        "Inventory data entry assistants",
        "Digitise dispatch records and reconcile missing invoice numbers.",
        "Excel",
        "TEMPORARY",
        30,
        19000,
        "MONTHLY",
        7,
    ),
    (
        "Mumbai",
        "Dadar",
        11,
        "Kitchen sink repair",
        "Replace a leaking trap and test drainage in a home kitchen.",
        "Plumbing",
        "TASK_BASED",
        1,
        950,
        "FIXED",
        1,
    ),
    (
        "Mumbai",
        "Powai",
        8,
        "Move-in cleaning team",
        "Deep clean an empty flat before furniture arrives. Supplies provided.",
        "Deep cleaning",
        "DAILY_WAGE",
        2,
        1000,
        "DAILY",
        2,
    ),
]


def seed_activity(db):
    from datetime import datetime, UTC, timedelta
    from app.models import PlatformEvent, Engagement, EscrowRecord
    from app.services.activity_service import record_platform_event

    users = {
        u.id: u
        for u in db.scalars(
            select(User).where(
                User.email.in_(
                    [
                        role + "@empower.demo"
                        for role in ("worker", "admin", "individual", "organization")
                    ]
                )
            )
        )
    }
    admin = next(u for u in users.values() if u.is_admin)
    if db.scalar(
        select(PlatformEvent.id).filter_by(
            actor_user_id=admin.id, event_type="DEMO_REVIEW"
        )
    ):
        return
    stamp = datetime.now(UTC) - timedelta(days=2)

    def add(uid, category, event, entity, key, summary, **context):
        nonlocal stamp
        stamp += timedelta(minutes=17)
        row = record_platform_event(
            db,
            actor=users[uid],
            event_category=category,
            event_type=event,
            entity_type=entity,
            entity_id=key,
            summary=summary,
            metadata=context,
        )
        row.created_at = stamp

    for uid in users:
        add(uid, "AUTH", "LOGIN_SUCCESS", "user", uid, "Signed in.")
    for d in db.scalars(
        select(VerificationDocument)
        .where(
            VerificationDocument.user_id.in_(users.keys()),
            VerificationDocument.file_url.like("demo://%"),
        )
        .order_by(VerificationDocument.id)
    ):
        add(
            d.user_id,
            "KYC",
            "KYC_SUBMITTED",
            "verification_document",
            d.id,
            "Submitted proof.",
        )
        add(
            d.user_id,
            "KYC",
            "KYC_" + d.auto_verdict,
            "verification_document",
            d.id,
            "Proof passed automated checks."
            if d.auto_verdict == "AUTO_VERIFIED"
            else "Proof flagged for review.",
            score=d.auto_score,
        )
    for job in db.scalars(
        select(Job).where(Job.employer_id.in_(users.keys())).order_by(Job.id)
    ):
        add(
            job.employer_id,
            "JOB",
            "JOB_PUBLISHED",
            "job",
            job.id,
            "Published a job.",
            city_id=job.city_id,
        )
    for a in db.scalars(
        select(Application)
        .where(Application.worker_id.in_(users.keys()))
        .order_by(Application.id)
    ):
        add(
            a.worker_id,
            "APPLICATION",
            "APPLICATION_SUBMITTED",
            "application",
            a.id,
            "Applied for a job.",
            job_id=a.job_id,
        )
    for e, s in db.execute(
        select(Engagement, EscrowRecord)
        .join(EscrowRecord)
        .where(
            Engagement.worker_id.in_(users.keys()),
            Engagement.employer_id.in_(users.keys()),
        )
        .order_by(Engagement.id)
    ):
        add(
            e.employer_id,
            "ESCROW",
            "ESCROW_FUNDED",
            "escrow",
            s.id,
            "Funded sandbox escrow.",
            amount=str(s.gross_amount),
        )
        if e.status == "DISPUTED":
            add(
                e.worker_id,
                "DISPUTE",
                "DISPUTE_OPENED",
                "engagement",
                e.id,
                "Opened a payment dispute.",
            )
        if e.status == "COMPLETED":
            add(
                e.worker_id,
                "ATTENDANCE",
                "ARRIVAL_OTP_VERIFIED",
                "engagement",
                e.id,
                "Verified arrival.",
            )
            add(
                e.employer_id,
                "ATTENDANCE",
                "ATTENDANCE_VERIFIED",
                "engagement",
                e.id,
                "Verified attendance.",
            )
            add(
                e.employer_id,
                "ESCROW",
                "ESCROW_RELEASED",
                "escrow",
                s.id,
                "Released sandbox escrow.",
                amount=str(s.net_worker_amount),
            )
    add(
        admin.id,
        "ADMIN",
        "DEMO_REVIEW",
        None,
        None,
        "Reviewed the demo verification queue.",
    )


# Locality, category order, title, scope, skill, days, daily rate and seats.
PILOT = {
    "Hyderabad": [
        (
            "Uppal",
            3,
            "Seasonal rice mill workers",
            "Weigh arrivals and stack labelled grain bags with the morning crew.",
            "Grain handling",
            45,
            900,
            12,
        ),
        (
            "Ameerpet",
            5,
            "15-day shop caretaker",
            "Open a bookshop and reconcile sales at closing during owner leave.",
            "Billing",
            15,
            950,
            1,
        ),
        (
            "Kondapur",
            14,
            "AC repair technician",
            "Service split units and document repairs across two apartment blocks.",
            "AC servicing",
            6,
            1600,
            1,
        ),
    ],
    "Chennai": [
        (
            "Mylapore",
            2,
            "Wedding chef",
            "Lead vegetarian breakfast and lunch preparation for 120 guests.",
            "Tamil cuisine",
            2,
            4200,
            1,
        ),
        (
            "Guindy",
            6,
            "Warehouse loading crew",
            "Scan and sort outgoing appliance cartons using pallet trolleys.",
            "Stock handling",
            21,
            950,
            10,
        ),
        (
            "Velachery",
            16,
            "Nursery gardener",
            "Pot seedlings and prepare balcony garden orders each morning.",
            "Plant care",
            10,
            800,
            1,
        ),
    ],
    "Bangalore": [
        (
            "Whitefield",
            8,
            "Conference catering staff",
            "Prepare buffet stations and serve delegates during a trade fair.",
            "Guest service",
            4,
            1200,
            16,
        ),
        (
            "Indiranagar",
            17,
            "Home tutor for science",
            "Coach two students through Class 10 revision for two hours each afternoon.",
            "Physics",
            12,
            900,
            1,
        ),
        (
            "HSR Layout",
            7,
            "Bakery delivery partner",
            "Deliver prepaid breakfast orders by scooter. Fuel allowance included.",
            "Navigation",
            20,
            1000,
            1,
        ),
    ],
    "Delhi": [
        (
            "Dwarka",
            1,
            "3-month private driver",
            "Drive a family sedan on weekday school and office routes.",
            "City driving",
            90,
            1250,
            1,
        ),
        (
            "Saket",
            19,
            "Elder care assistant",
            "Provide daytime companionship and help with walks and meal preparation.",
            "Companionship",
            30,
            1100,
            1,
        ),
        (
            "Rohini",
            12,
            "Community hall painters",
            "Prepare interior surfaces and apply two coats before reopening.",
            "Painting",
            8,
            1200,
            8,
        ),
    ],
    "Mumbai": [
        (
            "Powai",
            18,
            "Office records assistant",
            "Index supplier invoices and reconcile monthly spreadsheets.",
            "Excel",
            14,
            1100,
            1,
        ),
        (
            "Dadar",
            11,
            "Exhibition carpenter",
            "Assemble modular stalls and fit display shelves from supplied plans.",
            "Joinery",
            5,
            1500,
            2,
        ),
        (
            "Kurla",
            20,
            "Scooter service mechanic",
            "Complete routine brake and oil checks for a local delivery fleet.",
            "Vehicle maintenance",
            10,
            1400,
            1,
        ),
    ],
}


def seed_showcase(db):
    email = "pilot-showcase@empower.internal"
    name = "EMPOWER Pilot Partner"
    publisher = db.scalar(select(User).filter_by(email=email).with_for_update())
    places = {
        (city, place): (cid, lid)
        for city, place, cid, lid in db.execute(
            select(City.name, Locality.name, City.id, Locality.id).join(Locality)
        )
    }
    categories = dict(db.execute(select(JobCategory.slug, JobCategory.id)).all())
    if publisher is None:
        cid, lid = places["Hyderabad", "Uppal"]
        publisher = User(
            email=email,
            phone="internal-pilot",
            is_active=False,
            is_admin=False,
            password_hash=hash_password(secrets.token_urlsafe(48)),
        )
        publisher.employer_profile = EmployerProfile(
            city_id=cid,
            locality_id=lid,
            display_name=name,
            business_name=name,
            employer_type=EmployerType.ORGANIZATION,
            industry="Marketplace",
            business_reg_number="INTERNAL-PILOT",
            onboarding_completed=True,
            verification_status=VerificationStatus.VERIFIED,
        )
        db.add(publisher)
        db.flush()
    elif (
        publisher.is_active
        or publisher.is_admin
        or publisher.phone != "internal-pilot"
        or not publisher.employer_profile
        or publisher.employer_profile.business_name != name
    ):
        raise ValueError("Showcase identity conflict")
    for city, listings in PILOT.items():
        for offset, (place, order, title, scope, skill, days, rate, seats) in enumerate(
            listings
        ):
            start = date.today() + timedelta(days=7 + offset)
            job = db.scalar(
                select(Job).filter_by(
                    employer_id=publisher.id, title=title, is_sample_listing=True
                )
            )
            if job:
                job.start_date = start
                job.status = "OPEN"
                continue
            cid, lid = places[city, place]
            db.add(
                Job(
                    employer_id=publisher.id,
                    city_id=cid,
                    locality_id=lid,
                    category_id=categories[slugify(CATEGORIES[order - 1][0])],
                    title=title,
                    description=scope,
                    required_skills=[skill],
                    employment_type="SEASONAL" if order == 3 else "TEMPORARY",
                    compensation_min=rate,
                    compensation_max=rate,
                    pay_frequency="DAILY",
                    duration_text=f"{days} days",
                    start_date=start,
                    working_hours="2 pm to 4 pm"
                    if order == 17
                    else "Day shift, 8 hours",
                    vacancies=seats,
                    is_bulk_campaign=seats > 5,
                    is_sample_listing=True,
                    status="OPEN",
                )
            )


def seed_marketplace(db, operations):
    users = dict(
        db.execute(
            select(User.email, User.id)
            .join(VerificationDocument, VerificationDocument.user_id == User.id)
            .where(VerificationDocument.file_url == "demo://synthetic-proof")
        ).all()
    )
    worker = db.scalar(
        select(WorkerProfile).where(
            WorkerProfile.user_id == users.get("worker@empower.demo")
        )
    )
    places = {
        (city, name): (cid, lid)
        for city, name, cid, lid in db.execute(
            select(City.name, Locality.name, City.id, Locality.id).join(Locality)
        )
    }
    categories = dict(db.execute(select(JobCategory.sort_order, JobCategory.id)).all())
    for i, (
        city,
        place,
        category,
        title,
        scope,
        skill,
        kind,
        days,
        pay,
        unit,
        seats,
    ) in enumerate(DEMO_JOBS):
        owner = users.get(
            "organization@empower.demo" if seats > 5 else "individual@empower.demo"
        )
        if not owner:
            continue
        job = db.scalar(select(Job).where(Job.employer_id == owner, Job.title == title))
        if job:
            continue
        cid, lid = places[city, place]
        job = Job(
            employer_id=owner,
            category_id=categories[category],
            city_id=cid,
            locality_id=lid,
            title=title,
            description=scope,
            employment_type=kind,
            compensation_min=pay,
            compensation_max=pay,
            pay_frequency=unit,
            duration_text=f"{days} days",
            start_date=date.today() + timedelta(days=7 + i),
            working_hours=(
                "Flexible by appointment"
                if unit in ("HOURLY", "FIXED", "WEEKLY")
                else "Day shift, 8 hours"
            ),
            required_skills=[skill],
            vacancies=seats,
            is_bulk_campaign=seats > 5,
            status="OPEN",
        )
        db.add(job)
        db.flush()
        if worker and i in (0, 2):
            db.add(
                Application(
                    job_id=job.id,
                    worker_id=worker.user_id,
                    cover_note="I have three years of driving experience in Hyderabad.",
                    status="SHORTLISTED" if i == 2 else "APPLIED",
                    **calculate_match(worker, job),
                )
            )

    if operations and worker and users.get("organization@empower.demo"):
        seed_operations(
            db,
            worker,
            users["organization@empower.demo"],
            places["Hyderabad", "Madhapur"],
            categories[1],
        )


def seed_operations(db, worker, owner, place, category):
    from datetime import UTC, datetime
    from decimal import Decimal
    from app.models import Dispute, EscrowRecord, Conversation, Message
    from app.models.enums import AccountBucket as B
    from app.services.application_service import engagement
    from app.services.escrow_service import post_entries

    for uid, role, kind in [
        (worker.user_id, Workspace.WORKER, DocType.DRIVING_LICENSE),
        (owner, Workspace.EMPLOYER, DocType.GSTIN),
    ]:
        url = f"demo://renewal/{kind}"
        if not db.scalar(
            select(VerificationDocument.id).filter_by(user_id=uid, file_url=url)
        ):
            db.add(
                VerificationDocument(
                    user_id=uid,
                    target_workspace=role,
                    doc_type=kind,
                    doc_number_masked="****2026",
                    file_url=url,
                )
            )

    title = "Airport shuttle for conference delegates"
    if db.scalar(select(Job.id).filter_by(employer_id=owner, title=title)):
        return
    job = Job(
        title=title,
        employer_id=owner,
        city_id=place[0],
        locality_id=place[1],
        category_id=category,
        description="Complete three airport transfers and submit signed trip slips.",
        employment_type="TASK_BASED",
        compensation_min=Decimal(1001),
        compensation_max=Decimal(1001),
        pay_frequency="FIXED",
        duration_text="One day",
        start_date=date.today(),
        working_hours="08:00 to 16:00",
        status="OPEN",
        vacancies_filled=1,
    )
    db.add(job)
    db.flush()
    app = Application(
        job_id=job.id,
        worker_id=worker.user_id,
        status="ACCEPTED",
        **calculate_match(worker, job),
    )
    db.add(app)
    db.flush()
    e = engagement(job, app)
    job.status = "FILLED"
    e.worker_signed_at = e.employer_signed_at = datetime.now(UTC)
    e.status = "DISPUTED"
    chat = Conversation(job_id=job.id, worker_id=worker.user_id, employer_id=owner)
    db.add_all([e, chat])
    db.flush()
    escrow = EscrowRecord(
        engagement_id=e.id,
        mode="SANDBOX_SIMULATED",
        status="DISPUTED",
        gross_amount=e.agreed_amount,
        net_worker_amount=e.net_worker_amount,
        platform_fee_amount=e.platform_fee_amount,
        razorpay_order_id=f"order_sandbox_{e.id}",
        razorpay_payment_id=f"pay_sandbox_{e.id}",
    )
    db.add_all(
        [
            escrow,
            Message(
                conversation_id=chat.id,
                sender_id=worker.user_id,
                body="The third group cancelled at pickup. I have the dispatch note.",
            ),
            Dispute(
                engagement_id=e.id,
                raised_by_id=owner,
                reason_category="Incomplete service",
                description="Only two signed slips were submitted for three scheduled transfers.",
                evidence_urls=["https://example.org/trip-slips.pdf"],
            ),
        ]
    )
    db.flush()
    post_entries(
        db, escrow, "Funding", B.EMPLOYER_SANDBOX, {B.ESCROW_HOLD: escrow.gross_amount}
    )


def seed_execution(db):
    import secrets
    from decimal import Decimal
    from app.models import Review, EscrowRecord
    from app.models.enums import AccountBucket as B
    from app.services.application_service import engagement
    from app.services.escrow_service import post_entries, release
    from app.services.trust_service import recalculate_trust

    worker = db.scalar(
        select(User).filter_by(email="worker@empower.demo")
    ).worker_profile
    owner = db.scalar(select(User.id).filter_by(email="organization@empower.demo"))
    for title, days, offset in [
        ("Conference pickup", 1, -21),
        ("Weekend shuttle", 1, -7),
        ("Festival shuttle team", 4, 2),
    ]:
        if db.scalar(select(Job.id).filter_by(employer_id=owner, title=title)):
            continue
        job = Job(
            title=title,
            employer_id=owner,
            city_id=worker.city_id,
            locality_id=worker.locality_id,
            category_id=worker.primary_category_ids[0],
            description="Drive delegates between the station and event venue.",
            employment_type="TEMPORARY",
            compensation_min=Decimal(1200 * days),
            compensation_max=Decimal(1200 * days),
            pay_frequency="FIXED",
            duration_text=f"{days} days",
            start_date=date.today() + timedelta(days=offset),
            working_hours="09:00 to 17:00",
            status="OPEN",
            vacancies_filled=1,
        )
        db.add(job)
        db.flush()
        a = Application(
            job_id=job.id,
            worker_id=worker.user_id,
            status="ACCEPTED",
            **calculate_match(worker, job),
        )
        db.add(a)
        db.flush()
        e = engagement(job, a)
        job.status = "FILLED"
        e.worker_signed_at = e.employer_signed_at = datetime.now(UTC) + timedelta(
            days=min(0, offset - 1)
        )
        e.status = "ACTIVE"
        db.add(e)
        db.flush()
        s = EscrowRecord(
            engagement_id=e.id,
            mode="SANDBOX_SIMULATED",
            status="FUNDS_HELD",
            gross_amount=e.agreed_amount,
            net_worker_amount=e.net_worker_amount,
            platform_fee_amount=e.platform_fee_amount,
            razorpay_order_id=f"order_sandbox_{e.id}",
            razorpay_payment_id=f"pay_sandbox_{e.id}",
        )
        db.add(s)
        db.flush()
        post_entries(
            db, s, "Funding", B.EMPLOYER_SANDBOX, {B.ESCROW_HOLD: s.gross_amount}
        )
        if offset < 0:
            e.status = "COMPLETED"
            release(db, s)
            db.add(
                Review(
                    engagement_id=e.id,
                    reviewer_id=owner,
                    reviewee_id=worker.user_id,
                    rating=5 if offset == -7 else 4,
                    comment="Arrived early and kept passengers informed.",
                    behavioral_ratings_json=dict(
                        punctuality=5, work_quality=4, conduct=5, reliability=5
                    ),
                )
            )
            db.add(
                Review(
                    engagement_id=e.id,
                    reviewer_id=worker.user_id,
                    reviewee_id=owner,
                    rating=5,
                    comment="Clear routes and prompt payment.",
                )
            )
        else:
            e.start_otp_code = f"{secrets.randbelow(10000):04d}"
    recalculate_trust(db, worker.user_id)
    recalculate_trust(db, owner, "employer")


if __name__ == "__main__":
    from app.db.session import SessionLocal

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--showcase", action="store_true")
    args = parser.parse_args()
    with SessionLocal() as session:
        seed(session, showcase=args.showcase, demo=args.demo, execution=args.demo)
    print(
        "Seed complete: 5 cities, 40 localities, 20 curated categories + Other / Custom Task."
    )
