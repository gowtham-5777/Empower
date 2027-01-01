from app.models.enums import Availability, VerificationStatus


def calculate_match(worker, job):
    reasons = []

    def award(points, reason):
        if points:
            reasons.append(f"{reason} (+{points})")
        return points

    category = job.category_id in worker.primary_category_ids
    required = {s.strip().casefold() for s in job.required_skills}
    shared = required.intersection(s.strip().casefold() for s in worker.skills)
    score = award((25 if required else 40) if category else 0, "Preferred category")
    if required:
        score += award(
            15 * len(shared) // len(required), "Skills: " + ", ".join(sorted(shared))
        )
    if worker.city_id == job.city_id:
        local = worker.locality_id == job.locality_id
        score += award(30 if local else 20, "Same locality" if local else "Same city")
    if (
        worker.wage_unit == job.pay_frequency
        and worker.expected_wage <= job.compensation_max
    ):
        score += award(15, "Budget meets expected wage")
    base = score
    score += award(
        5 if worker.availability_status == Availability.AVAILABLE else 0, "Available"
    )
    score += award(
        5 if worker.verification_status == VerificationStatus.VERIFIED else 0,
        "Verified",
    )
    score += award(round(worker.avg_rating), "Worker rating")
    if worker.verification_status == VerificationStatus.VERIFIED:
        tier = getattr(worker, "trust_tier", None)
        score += award(
            min(base + 15 - score, {"SILVER": 1, "GOLD": 2, "ELITE": 3}.get(tier, 0)),
            f"{tier} trust tier",
        )
    return {
        "match_score": score,
        "match_reasons": reasons or ["No matching criteria yet"],
    }
