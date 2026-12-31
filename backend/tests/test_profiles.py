import json

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.models import VerificationDocument


def payload(client, *, employer=None):
    city = client.get("/api/reference/cities").json()[0]
    locality = client.get("/api/reference/localities", params={"city_id": city["id"]}).json()[0]
    data = {"city_id": city["id"], "locality_id": locality["id"],
            "proof": {"doc_type": "DRIVING_LICENSE", "doc_number_masked": "****1234"}}
    if employer:
        data.update(employer_type=employer, display_name="Test Person")
        if employer == "ORGANIZATION":
            data.update(business_name="Test Logistics", industry="Logistics", business_reg_number="REG-1234",
                        proof={"doc_type": "GSTIN", "doc_number_masked": "****5678"})
    else:
        data.update(full_name="Test Worker", primary_category_ids=[client.get("/api/reference/categories").json()[0]["id"]],
                    skills=["Driving"], expected_wage="800.00", experience_years=2)
    return data


def submit(client, track, data, *, method="post", file=True, content=b"%PDF-1.4\nsynthetic test proof"):
    return getattr(client, method)("/api/profiles/" + track, data={"data": json.dumps(data)},
           files={"proof_file": ("proof.pdf", content, "application/pdf")} if file else None)


def test_worker_onboarding_and_update(client, registered, db):
    data = payload(client)
    response = submit(client, "worker", data)
    assert response.status_code == 201, response.text
    assert response.json()["verification_status"] == "PENDING"
    me = client.get("/api/auth/me").json()
    assert me["worker_profile"]["onboarding_completed"] is True
    assert me["employer_profile"] is None
    assert client.get("/api/profiles/worker").status_code == 200
    assert submit(client, "worker", data).status_code == 409
    data.pop("proof")
    data["skills"] = ["Driving", "Navigation"]
    assert submit(client, "worker", data, method="put", file=False).status_code == 200
    assert db.scalar(select(func.count()).select_from(VerificationDocument).where(VerificationDocument.user_id == registered["id"])) == 1


@pytest.mark.parametrize("tier", ["INDIVIDUAL", "ORGANIZATION"])
def test_employer_tiers_and_dual_workspace(client, registered, tier):
    assert submit(client, "worker", payload(client)).status_code == 201
    response = submit(client, "employer", payload(client, employer=tier))
    assert response.status_code == 201, response.text
    assert response.json()["employer_type"] == tier
    assert bool(response.json()["business_name"]) == (tier == "ORGANIZATION")
    me = client.get("/api/auth/me").json()
    assert me["worker_profile"]["onboarding_completed"]
    assert me["employer_profile"]["onboarding_completed"]


@pytest.mark.parametrize("field", ["business_name", "industry", "business_reg_number"])
def test_organization_fields_required(client, registered, field):
    data = payload(client, employer="ORGANIZATION")
    del data[field]
    assert submit(client, "employer", data).status_code == 422


def test_individual_rejects_business_fields(client, registered):
    data = payload(client, employer="INDIVIDUAL")
    data["business_name"] = "Wrong track"
    assert submit(client, "employer", data).status_code == 422


@pytest.mark.parametrize("track,tier,doc", [
    ("worker", None, "AADHAAR"), ("worker", None, "GSTIN"),
    ("employer", "INDIVIDUAL", "STUDENT_ID"), ("employer", "ORGANIZATION", "PAN"),
])
def test_proof_type_matches_track(client, registered, track, tier, doc):
    data = payload(client, employer=tier)
    data["proof"]["doc_type"] = doc
    assert submit(client, track, data).status_code == 422


@pytest.mark.parametrize("mutation", ["locality", "category", "raw_number", "empty_skills", "negative_wage", "privilege"])
def test_invalid_worker_data(client, registered, mutation):
    data = payload(client)
    if mutation == "locality":
        other_city = client.get("/api/reference/cities").json()[1]
        data["locality_id"] = client.get("/api/reference/localities", params={"city_id": other_city["id"]}).json()[0]["id"]
    elif mutation == "category":
        data["primary_category_ids"] = [9999]
    elif mutation == "raw_number":
        data["proof"]["doc_number_masked"] = "123456789012"
    elif mutation == "empty_skills":
        data["skills"] = []
    elif mutation == "negative_wage":
        data["expected_wage"] = "-1"
    else:
        data["verification_status"] = "VERIFIED"
    assert submit(client, "worker", data).status_code == 422


def test_missing_and_invalid_upload(client, registered):
    data = payload(client)
    assert submit(client, "worker", data, file=False).status_code == 422
    assert submit(client, "worker", data, content=b"<script>invalid</script>").status_code == 422
    assert submit(client, "worker", data, content=b"%PDF-" + b"x" * (5 * 1024 * 1024)).status_code == 413
    assert not list(get_settings().upload_dir.glob("*"))


def test_proofs_are_private(client, registered, db):
    assert submit(client, "worker", payload(client)).status_code == 201
    doc = db.scalar(select(VerificationDocument).where(VerificationDocument.user_id == registered["id"]))
    response = client.get(f"/api/profiles/documents/{doc.id}")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert doc.doc_number_masked == "****1234"
    assert client.get("/uploads/" + doc.file_url).status_code == 404
    client.post("/api/auth/logout")
    client.post("/api/auth/login", json={"email": "worker@empower.demo", "password": "EmpowerDemo!2026"})
    assert client.get(f"/api/profiles/documents/{doc.id}").status_code == 404


def test_switching_employer_tier_requires_new_proof(client, registered):
    assert submit(client, "employer", payload(client, employer="INDIVIDUAL")).status_code == 201
    data = payload(client, employer="ORGANIZATION")
    proof = data.pop("proof")
    assert submit(client, "employer", data, method="put", file=False).status_code == 422
    data["proof"] = proof
    assert submit(client, "employer", data, method="put").status_code == 200


def test_update_without_profile_and_unauthenticated_access(client, registered):
    data = payload(client)
    assert submit(client, "worker", data, method="put").status_code == 404
    client.post("/api/auth/logout")
    assert submit(client, "worker", data).status_code == 401
