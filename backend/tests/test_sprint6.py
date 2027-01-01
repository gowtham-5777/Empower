from datetime import date, timedelta
from io import BytesIO
import pytest
from PIL import Image, ImageDraw
from app.models import (
    VerificationDocument as Doc,
    VerificationDocumentBlob as Blob,
    WorkerProfile,
    EmployerProfile,
    Job,
    JobCategory,
)
from app.services.kyc_service import valid_number
from app.schemas.job import JobInput
from app.core.config import get_settings

BASE = "/api/verifications"
FUTURE = str(date.today() + timedelta(days=365))


def login(c, role="worker"):
    r = c.post(
        "/api/auth/login",
        json={"email": role + "@empower.demo", "password": "EmpowerDemo!2026"},
    )
    assert r.status_code == 200
    return r.json()["id"]


def photo(fmt="PNG", size=(640, 400), blank=False):
    im = Image.new("RGB", size, "#ddddee")
    if not blank:
        draw = ImageDraw.Draw(im)
        for y in range(20, 320, 30):
            draw.rectangle((40, y, 540, y + 6), fill="navy")
    buf = BytesIO()
    im.save(buf, fmt)
    return ("proof." + fmt.lower(), buf.getvalue(), "image/" + fmt.lower())


def send(c, kind="PAN", number="ABCPK1234Z", selfie=True, file=None, **fields):
    files = {"document_file": file or photo()}
    if selfie:
        files["selfie_file"] = photo("JPEG")
    data = (
        dict(
            target_profile_type="WORKER",
            doc_type=kind,
            document_number=number,
            holder_name="Arjun Kumar",
            holder_dob="1990-04-05",
        )
        | fields
    )
    return c.post(BASE + "/submit", data=data, files=files)


@pytest.mark.parametrize(
    "kind,good,bad",
    [
        ("PAN", "ABCPK1234Z", "ABCCK1234Z"),
        ("DRIVING_LICENSE", "TS0920191234567", "TS092019123456"),
        ("PASSPORT", "A1234567", "A12345678"),
        ("GSTIN", "27AAPFU0939F1ZV", "27AAPFU0939F1ZA"),
        ("AADHAAR_OKYC", "234567890124", "234567890125"),
        ("VOTER_ID", "ABC1234567", "ABC"),
        ("STUDENT_ID", "UNI20267", "!"),
        ("TRADE_LICENSE", "TRADE/28", "///"),
    ],
)
def test_format(kind, good, bad):
    assert valid_number(kind, good)
    assert not valid_number(kind, bad)


@pytest.mark.parametrize(
    "file",
    [
        ("x", b"", "image/png"),
        ("x", b"bad", "image/jpeg"),
        photo(size=(100, 80)),
        ("x", b"a" * (5 * 1024**2 + 1), "image/webp"),
        ("x", photo()[1], "text/html"),
        ("x", photo()[1], "image/jpeg"),
    ],
)
def test_bad_upload(client, db, file):
    login(client)
    assert send(client, file=file).status_code == 400
    assert not db.query(Blob).count()


def test_private_stream(client, db):
    login(client)
    result = send(client)
    assert result.status_code == 201, result.text
    item = result.json()
    assert item["auto_verdict"] == "AUTO_VERIFIED" and item["auto_score"] >= 85
    assert sum(item["analysis_report_json"]["pillars"].values()) == item["auto_score"]
    assert db.query(Blob).count() == 2
    for blob in db.query(Blob):
        assert blob.byte_size == len(blob.data) <= 800 * 1024
        assert Image.open(BytesIO(blob.data)).format == "WEBP"
    for key in ("document_url", "selfie_url"):
        r = client.get(item[key])
        assert (
            r.status_code == 200 and r.headers["cache-control"] == "private, no-store"
        )
        assert r.headers["content-disposition"].startswith("inline")
    client.post("/api/auth/logout")
    assert client.get(item["document_url"]).status_code == 401
    login(client, "individual")
    assert client.get(item["document_url"]).status_code == 403
    login(client, "admin")
    assert client.get(item["selfie_url"]).status_code == 200


@pytest.mark.parametrize(
    "number,status", [("234567890124", "APPROVED"), ("234567890125", "REJECTED")]
)
def test_okyc(client, db, number, status):
    login(client)
    r = send(
        client, "AADHAAR_OKYC", number, file=(number + ".png", photo()[1], "image/png")
    )
    assert r.json()["status"] == status
    assert r.json()["document_number_masked"].startswith("OKYC-TOKEN-")
    assert not db.query(Blob).count()
    assert number not in str(vars(db.get(Doc, r.json()["id"])))
    assert number not in r.text + client.get(BASE + "/my").text
    login(client, "admin")
    assert number not in client.get("/api/admin/verifications").text


@pytest.mark.parametrize(
    "fields,flag",
    [
        ({"holder_dob": str(date.today())}, "UNDER_18"),
        ({"number": "INVALID"}, "INVALID_NUMBER"),
        ({"file": photo(blank=True)}, "UNREADABLE"),
        (
            {
                "kind": "DRIVING_LICENSE",
                "number": "TS0920191234567",
                "expiry_date": str(date.today()),
                "license_class": "LMV",
            },
            "EXPIRED",
        ),
        ({"kind": "PASSPORT", "number": "A1234567"}, "MISSING_EXPIRY"),
    ],
)
def test_rejected(client, fields, flag):
    login(client)
    d = send(client, **fields).json()
    assert d["auto_verdict"] == "AUTO_REJECTED" and d["reviewer_notes"]
    assert flag in d["analysis_report_json"]["risk_flags"]


@pytest.mark.parametrize("params", [{"selfie": False}, {"holder_name": "Arjun FLAG"}])
def test_review_and_duplicate(client, params):
    login(client)
    d = send(client, **params).json()
    assert d["auto_verdict"] == "MANUAL_REVIEW" and 50 <= d["auto_score"] < 85
    login(client, "individual")
    other = send(
        client,
        number="abcpk-1234z",
        target_profile_type="EMPLOYER",
        holder_name="Priya Sharma",
    ).json()
    assert other["auto_verdict"] == "AUTO_REJECTED"
    assert "DUPLICATE_IDENTITY" in other["analysis_report_json"]["risk_flags"]


def test_gates(client, db):
    uid = login(client)
    w = db.query(WorkerProfile).filter_by(user_id=uid).one()
    job = (
        db.query(Job)
        .join(JobCategory)
        .filter(JobCategory.requires_license.is_(True))
        .first()
    )
    job = Job(employer_id=job.employer_id, **JobInput.model_validate(job).model_dump())
    job.start_date = date.today() + timedelta(days=30)
    db.add(job)
    db.flush()
    path = f"/api/jobs/{job.id}/apply"
    w.verification_status = "PENDING"
    db.commit()
    assert "verified_identity" in client.post(path).json()["detail"]["missing"]
    w.verification_status = "VERIFIED"
    doc = db.query(Doc).filter_by(user_id=uid).one()
    for expiry in [None, date.today(), date.today() + timedelta(days=10)]:
        doc.expiry_date = expiry
        db.commit()
        assert client.post(path).status_code == 403
    d = send(
        client,
        "DRIVING_LICENSE",
        "TS-09 20191234567",
        expiry_date=FUTURE,
        license_class="LMV",
    ).json()
    assert d["status"] == "APPROVED"
    ready = client.get("/api/profiles/worker/readiness").json()
    assert ready["completion_pct"] == 100 and ready["has_valid_driving_license"]
    assert client.post(path).status_code == 201


def test_business(client, db):
    uid = login(client, "organization")
    p = db.query(EmployerProfile).filter_by(user_id=uid).one()
    data = JobInput.model_validate(db.query(Job).first()).model_dump(mode="json")
    data.update(vacancies=6, status="DRAFT")
    draft = client.post("/api/jobs", json=data).json()
    p.verification_status = "PENDING"
    db.commit()
    assert client.post("/api/jobs", json=data).status_code == 403
    assert client.post(f"/api/jobs/{draft['id']}/publish").status_code == 403
    d = send(
        client,
        "GSTIN",
        "27AAPFU0939F1ZV",
        target_profile_type="EMPLOYER",
        holder_name=p.business_name,
    ).json()
    assert d["status"] == "APPROVED"
    assert client.post(f"/api/jobs/{draft['id']}/publish").status_code == 200


def test_local(client, monkeypatch):
    login(client)
    monkeypatch.setattr(get_settings(), "storage_backend", "local")
    item = send(client, "PASSPORT", "A1234567", expiry_date=FUTURE).json()
    assert item["status"] == "APPROVED"
    monkeypatch.setattr(get_settings(), "storage_backend", "db")
    assert client.get(item["document_url"]).status_code == 200


def test_manual_pdf(client):
    login(client)
    d = send(client, file=("proof.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")).json()
    assert d["status"] == "PENDING"
    assert client.get(d["document_url"]).headers["content-type"] == "application/pdf"


def test_corrupt_rejection_record(client, db):
    login(client)
    result = send(client, file=("bad.jpg", b"bad", "image/jpeg"))
    assert result.status_code == 400
    item = client.get(BASE + "/my").json()[0]
    assert item["auto_verdict"] == "AUTO_REJECTED" and item["auto_score"] < 50
    assert "CORRUPT_IMAGE" in item["analysis_report_json"]["risk_flags"]
    assert db.query(Blob).count() == 0


def test_incomplete_worker(client, db):
    login(client)
    db.query(WorkerProfile).one().skills = []
    db.commit()
    r = client.get("/api/profiles/worker/readiness").json()
    assert (
        not r["can_apply"] and r["missing"] == ["skills"] and r["completion_pct"] < 100
    )


def test_provider_configuration(client, monkeypatch):
    login(client)
    monkeypatch.setattr(get_settings(), "kyc_provider", "setu")
    assert send(client).status_code == 503
    monkeypatch.setattr(get_settings(), "kyc_provider", "sandbox")
    monkeypatch.setattr(get_settings(), "storage_backend", "cloudinary")
    monkeypatch.setattr(get_settings(), "cloudinary_api_key", "")
    assert send(client).status_code == 503
