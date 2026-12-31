from decimal import Decimal

import pytest
from app.db.seed import seed
from app.models import (
    Application,
    EmployerProfile,
    Engagement,
    Job,
    Notification,
    User,
    WorkerProfile,
)
from app.schemas.job import JobInput
from app.services.matching_service import calculate_match
from sqlalchemy import select

J = "/api/jobs"
A = "/api/applications"


def login(client, role):
    r = client.post(
        "/api/auth/login",
        json={"email": role + "@empower.demo", "password": "EmpowerDemo!2026"},
    )
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture
def data(db):
    return JobInput.model_validate(db.scalar(select(Job).order_by(Job.id))).model_dump(
        mode="json"
    )


def test_discovery(client, db):
    for _ in range(2):
        seed(db, demo=True, operations=False)
    assert db.query(Job).count() == 18 and db.query(Application).count() == 2
    rows = client.get(J, params={"limit": 100}).json()["items"]
    assert len(rows) == 18
    for field, ref, size in [
        ("city_id", "cities", 5),
        ("category_id", "categories", 21),
    ]:
        options = client.get("/api/reference/" + ref).json()
        assert len(options) == size
        for option in options:
            expected = [j for j in rows if j[field] == option["id"]]
            assert (
                client.get(J, params={field: option["id"]}).json()["items"] == expected
            )
    j = rows[0]
    assert client.get(
        J,
        params={
            k: j[k]
            for k in (
                "locality_id",
                "employment_type",
                "pay_frequency",
                "is_bulk_campaign",
            )
        },
    ).json()["items"] == [j]
    assert client.get(J + "?q=city%20driving").json()["total"] == 2
    result = client.get(
        J + "?min_pay=1000&max_pay=5000&sort_by=highest_pay&limit=2&page=2"
    ).json()
    assert [float(j["compensation_max"]) for j in result["items"]] == sorted(
        [
            float(j["compensation_max"])
            for j in rows
            if 1000 <= float(j["compensation_max"]) <= 5000
        ],
        reverse=True,
    )[2:4]
    assert client.get(J + "?sort_by=best_match").status_code == 403
    login(client, "worker")
    best = client.get(J + "/recommended?limit=3").json()["items"]
    assert best == client.get(J + "?sort_by=best_match&limit=3").json()["items"]
    assert best[0]["match_score"] == 95 and best[0]["match_reasons"]


def test_matching(db):
    w = db.scalar(select(WorkerProfile))
    job = db.scalar(select(Job).order_by(Job.id))
    w.avg_rating = 5
    result = calculate_match(w, job)
    assert result == calculate_match(w, job) and result["match_score"] == 100
    w.locality_id += 1
    assert calculate_match(w, job)["match_score"] == 90
    w.city_id += 1
    assert calculate_match(w, job)["match_score"] == 70
    w.skills = []
    w.expected_wage = 99999
    assert calculate_match(w, job)["match_score"] == 40
    w.primary_category_ids = []
    w.availability_status = "BUSY"
    w.verification_status = "PENDING"
    w.avg_rating = 0
    assert calculate_match(w, job)["match_score"] == 0


@pytest.mark.parametrize(
    "role,bulk,seats,code",
    [
        ("individual", False, 5, 201),
        ("individual", True, 1, 403),
        ("individual", False, 6, 403),
        ("organization", True, 15, 201),
        ("worker", False, 1, 403),
    ],
)
def test_limits(client, data, role, bulk, seats, code):
    login(client, role)
    assert (
        client.post(
            J, json=dict(data, is_bulk_campaign=bulk, vacancies=seats)
        ).status_code
        == code
    )


def test_states_and_ownership(client, data):
    assert client.post(J, json=data).status_code == 401
    login(client, "individual")
    assert client.post(J, json=dict(data, locality_id=999)).status_code == 422
    path = J + "/" + str(client.post(J, json=dict(data, status="DRAFT")).json()["id"])
    assert client.patch(path, json={"vacancies": 7}).status_code == 403
    assert client.patch(path, json={"title": " "}).status_code == 422
    assert client.patch(path, json={"status": "OPEN"}).status_code == 409
    assert client.put(path, json={"title": "Temporary driver"}).status_code == 200
    login(client, "organization")
    assert client.get(path).status_code == 404
    assert client.patch(path, json={"title": "Other"}).status_code == 403
    for suffix in ("/publish", "/close", "/cancel"):
        assert client.post(path + suffix).status_code == 403
    for suffix in ("/applications", "/recommended-workers"):
        assert client.get(path + suffix).status_code == 403
    login(client, "individual")
    assert client.post(path + "/publish").status_code == 200
    assert client.post(path + "/publish").status_code == 409
    assert client.post(path + "/close").status_code == 200
    assert client.post(path + "/cancel").status_code == 409
    login(client, "worker")
    assert client.post(path + "/apply").status_code == 409


def test_self_application(client, db, data):
    uid = login(client, "worker")["id"]
    db.add(
        EmployerProfile(
            user_id=uid,
            display_name="Both",
            employer_type="INDIVIDUAL",
            city_id=data["city_id"],
            locality_id=data["locality_id"],
            onboarding_completed=True,
        )
    )
    db.commit()
    job = client.post(J, json=data).json()
    assert client.post(f"{J}/{job['id']}/apply").status_code == 403


def test_apply_withdraw_and_privacy(client, db, data):
    owner = login(client, "individual")
    path = J + "/" + str(client.post(J, json=data).json()["id"])
    worker = login(client, "worker")
    r = client.post(path + "/apply", json={"cover_note": "Available"})
    assert r.status_code == 201, r.text
    app = r.json()
    url = A + "/" + str(app["id"])
    assert db.scalar(select(Notification)).user_id == owner["id"]
    assert client.post(path + "/apply").status_code == 409
    assert client.get(A + "/my").json()[0]["job"]["title"] == data["title"]
    login(client, "organization")
    assert client.patch(url, json={"status": "ACCEPTED"}).status_code == 403
    login(client, "individual")
    for suffix in ("/applications", "/recommended-workers"):
        assert worker["phone"] not in client.get(path + suffix).text
    assert client.patch(url, json={"status": "SHORTLISTED"}).status_code == 200
    for suffix in ("/applications", "/recommended-workers"):
        assert worker["phone"] in client.get(path + suffix).text
    login(client, "worker")
    assert client.post(url + "/withdraw").status_code == 200
    assert client.post(url + "/withdraw").status_code == 409
    assert client.post(path + "/apply").status_code == 201
    login(client, "individual")
    assert client.patch(url, json={"status": "ACCEPTED"}).status_code == 409


def test_batch_capacity(client, db, data):
    login(client, "organization")
    job = client.post(J, json=dict(data, vacancies=2, is_bulk_campaign=True)).json()
    path = f"{J}/{job['id']}/applications/bulk-action"
    apps = []
    for i in range(3):
        u = User(
            email=f"applicant{i}@example.org",
            phone=f"+91987234567{i}",
            password_hash="unused",
        )
        db.add(u)
        db.flush()
        apps.append(Application(job_id=job["id"], worker_id=u.id))
    db.add_all(apps)
    db.commit()
    ids = [a.id for a in apps]

    def bulk(group, action="ACCEPT"):
        return client.post(path, json={"application_ids": group, "action": action})

    assert bulk(ids[:1] * 2).status_code == 422
    assert bulk(ids + [999]).status_code == 404
    assert bulk(ids).status_code == 409
    assert db.query(Engagement).count() == db.query(Notification).count() == 0
    assert db.get(Job, job["id"]).vacancies_filled == 0
    assert all(a.status == "APPLIED" for a in apps)
    assert bulk(ids, "SHORTLIST").status_code == 200
    assert bulk(ids[:2]).status_code == 200
    assert bulk(ids[2:]).status_code == 409
    assert bulk(ids[2:], "REJECT").status_code == 200
    assert db.query(Notification).count() == 6
    filled = client.get(J + "/my?status=FILLED").json()[0]
    assert filled["vacancies_filled"] == 2 and filled["applicant_count"] == 3
    contracts = db.query(Engagement).all()
    assert len(contracts) == 2
    for e in contracts:
        assert (
            e.status == "PENDING_SIGNATURE"
            and e.contract_terms_json["title"] == data["title"]
        )
        assert (
            e.agreed_amount
            == e.platform_fee_amount + e.net_worker_amount
            == Decimal(1000)
        )
        assert e.platform_fee_amount == 50


@pytest.mark.parametrize("amount,pct", [(999, 6), (5000, 4), (20000, 3)])
def test_single_accept(client, db, data, amount, pct):
    login(client, "individual")
    job = client.post(
        J, json=dict(data, compensation_min=amount, compensation_max=amount + 100)
    ).json()
    login(client, "worker")
    app = client.post(f"{J}/{job['id']}/apply").json()
    login(client, "individual")
    url = A + "/" + str(app["id"])
    assert client.patch(url, json={"status": "ACCEPTED"}).status_code == 200
    assert client.patch(url, json={"status": "ACCEPTED"}).status_code == 409
    assert db.query(Engagement).one().platform_fee_pct == pct
    assert db.get(Job, job["id"]).status == "FILLED"
    login(client, "worker")
    assert client.post(url + "/withdraw").status_code == 409


def test_snapshot_survives_edit_and_foreign_batch_is_atomic(client, db, data):
    login(client, "individual")
    job = client.post(J, json=data).json()
    path = f"{J}/{job['id']}"
    login(client, "worker")
    original = client.post(path + "/apply").json()
    login(client, "individual")
    assert (
        client.patch(path, json={"required_skills": ["Other skill"]}).status_code == 200
    )
    rows = client.get(path + "/applications?status=APPLIED&sort_by=match_score").json()
    for key in ("match_score", "match_reasons"):
        assert rows[0][key] == original[key]
    other = db.scalar(select(Application).where(Application.job_id != job["id"]))
    result = client.post(
        path + "/applications/bulk-action",
        json={"action": "ACCEPT", "application_ids": [original["id"], other.id]},
    )
    assert result.status_code == 404
    assert db.get(Application, original["id"]).status == "APPLIED"
    assert db.query(Engagement).count() == 0


def test_draft_cancel_and_incomplete_profiles(client, data, registered):
    assert client.post(J, json=data).status_code == 403
    assert client.get(J + "/recommended").status_code == 403
    assert client.get(A + "/my").status_code == 403
    login(client, "individual")
    job = client.post(J, json=dict(data, status="DRAFT")).json()
    path = f"{J}/{job['id']}"
    assert client.post(path + "/cancel").json()["status"] == "CANCELLED"
    assert client.post(path + "/publish").status_code == 409
    assert client.patch(path, json={"title": "Changed"}).status_code == 409
