SEVERITY_POINTS = {
    "low": 10,
    "medium": 25,
    "high": 45,
    "critical": 70,
}


def calculate_waste_score(problems):
    score = sum(SEVERITY_POINTS.get(problem["severity"], 0) for problem in problems)
    return min(score, 100)


def get_risk_level(waste_score):
    if waste_score >= 75:
        return "critical"
    if waste_score >= 50:
        return "high"
    if waste_score >= 25:
        return "medium"
    return "low"
