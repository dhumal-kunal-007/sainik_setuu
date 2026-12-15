"""Transparent, advisory suggestions based on the user's extracted skills."""

from veterans.models import SkillExtraction, VeteranProfile
from veterans.skill_extraction import extract_profile

CAREER_PATHS = [
    {"id": "logistics", "title": "Logistics coordinator", "description": "Coordinate supplies, inventory and transport.", "required_skills": ["Logistics coordination", "Inventory management", "Transport coordination", "Record keeping"]},
    {"id": "operations", "title": "Operations coordinator", "description": "Support planning, reporting and day-to-day operations.", "required_skills": ["Operations planning", "Administrative coordination", "Reporting", "Cross-team coordination"]},
    {"id": "maintenance", "title": "Equipment maintenance technician", "description": "Inspect, maintain and troubleshoot equipment.", "required_skills": ["Equipment maintenance", "Technical operations", "Problem solving", "Safety and risk awareness"]},
    {"id": "training", "title": "Training coordinator", "description": "Help organize training and support learners.", "required_skills": ["Training and mentoring", "Personnel coordination", "Briefing and presentation", "Administrative coordination"]},
    {"id": "security", "title": "Security operations coordinator", "description": "Support site safety, risk awareness and security procedures.", "required_skills": ["Security operations", "Safety and risk awareness", "Emergency response", "Reporting"]},
    {"id": "communications", "title": "Communications systems technician", "description": "Support communication systems and technical equipment.", "required_skills": ["Communications systems", "Equipment maintenance", "Technical operations", "Problem solving"]},
]

TRANSLATIONS = {
    "Team leadership": "Supervise people, coordinate their work and support team performance.",
    "Training and mentoring": "Teach procedures, coach colleagues and support skill development.",
    "Personnel coordination": "Coordinate staff activities and support team administration.",
    "Operations planning": "Plan activities, organize resources and track operational tasks.",
    "Safety and risk awareness": "Identify hazards and follow safety and risk controls.",
    "Security operations": "Apply security procedures, monitoring and incident awareness.",
    "Emergency response": "Respond to incidents and support emergency procedures.",
    "Equipment maintenance": "Inspect, maintain and troubleshoot equipment.",
    "Communications systems": "Operate or support communication systems and equipment.",
    "Vehicle and fleet operations": "Operate, coordinate or maintain vehicles and fleets.",
    "Technical operations": "Support technical equipment, systems and processes.",
    "Logistics coordination": "Coordinate the movement and availability of supplies.",
    "Inventory management": "Track stock, stores and inventory records.",
    "Procurement and supply": "Support purchasing, materials and supply processes.",
    "Transport coordination": "Coordinate transport, routes and movement of resources.",
    "Record keeping": "Maintain accurate records and documentation.",
    "Reporting": "Prepare reports, updates and operational briefings.",
    "Administrative coordination": "Organize schedules, records and administrative activities.",
    "Resource planning": "Plan and allocate resources for operational needs.",
}


def _key(value):
    return " ".join(value.split()).casefold()


def current_extraction(user):
    profile = VeteranProfile.objects.filter(user=user).select_related("source_resume").first()
    if not profile or not profile.profile_confirmed:
        return "profile_required", None
    extraction = SkillExtraction.objects.filter(profile=profile).first()
    if not extraction:
        return "not_started", None
    _, fingerprint, _ = extract_profile(profile)
    if extraction.source_fingerprint != fingerprint:
        return "stale", None
    return "completed", extraction.result


def compare_skills(required, skills):
    by_name = {_key(skill["name"]): skill for skill in skills}
    matched = []
    gaps = []
    for requirement in required:
        skill = by_name.get(_key(requirement))
        if skill:
            matched.append({"requirement": requirement, "evidence": skill.get("evidence", [])})
        else:
            gaps.append(requirement)
    return {
        "score": round(100 * len(matched) / len(required)) if required else None,
        "matched": matched,
        "gaps": gaps,
        "required_count": len(required),
    }


def build_workspace(user, target):
    status, result = current_extraction(user)
    skills = result.get("skills", []) if result else []
    translations = [
        {"skill": skill["name"], "civilian_description": TRANSLATIONS.get(skill["name"], skill["name"]), "evidence": skill.get("evidence", [])}
        for skill in skills
    ]
    suggestions = []
    for path in CAREER_PATHS:
        comparison = compare_skills(path["required_skills"], skills)
        suggestions.append({**path, "matching_skills": [item["requirement"] for item in comparison["matched"]]})
    suggestions.sort(key=lambda item: (-len(item["matching_skills"]), item["title"]))
    match = compare_skills(target.required_skills, skills) if target and result else None
    return {"extraction_status": status, "translations": translations, "suggestions": suggestions,
            "match": match}
