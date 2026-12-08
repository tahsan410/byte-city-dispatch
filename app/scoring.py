"""Priority score and level (Section 5.1)."""

from app.constants import KEYWORDS, TYPE_BONUS


def priority_score(incident_type: str, severity: int, people_affected: int, description: str) -> int:
    text = description.lower()
    keyword_bonus = sum(5 for word in KEYWORDS if word in text)  # each keyword counts once
    score = (
        severity * 20
        + min(people_affected, 10) * 2
        + TYPE_BONUS[incident_type]
        + keyword_bonus
    )
    return min(score, 100)


def priority_level(score: int) -> str:
    if score >= 80:
        return "CRITICAL"
    if score >= 60:
        return "HIGH"
    if score >= 40:
        return "MEDIUM"
    return "LOW"
