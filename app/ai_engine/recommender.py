def build_smart_recommendations(problems, has_no_data=False):
    if has_no_data:
        return [
            "Start by adding this month's income and expenses.",
            "Create expense categories so future insights can identify spending patterns.",
        ]

    recommendations = []
    seen = set()

    for problem in problems:
        recommendation = problem["recommendation"]
        if recommendation not in seen:
            recommendations.append(recommendation)
            seen.add(recommendation)

    if not recommendations:
        recommendations.append("Your current month does not show major financial waste signals.")

    return recommendations
