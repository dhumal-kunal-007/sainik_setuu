import hashlib
import json
import re

from .models import VeteranProfile

ENGINE_VERSION = "sainiksetu-taxonomy-v1"
MAX_SKILLS = 80
MAX_EVIDENCE = 8

# Each suggested skill is grounded in a phrase found in the veteran's submitted data.
SKILL_TAXONOMY = {
    "leadership": {
        "Team leadership": ("team leadership", "team leader", "led a team", "supervised", "commanded", "leadership", "नेतृत्व", "संघाचे नेतृत्व"),
        "Training and mentoring": ("trained", "training", "mentored", "instructed", " प्रशिक्षित", "प्रशिक्षण दिले"),
        "Personnel coordination": ("personnel", "staff coordination", "team coordination", "managed staff", "कर्मचारी व्यवस्थापन"),
    },
    "operational": {
        "Operations planning": ("operations planning", "mission planning", "operational planning", "योजना", "नियोजन"),
        "Safety and risk awareness": ("risk assessment", "safety", "hazard", "सुरक्षा", "जोखीम"),
        "Security operations": ("security", "surveillance", "patrol", "force protection", "सुरक्षा व्यवस्था"),
        "Emergency response": ("emergency response", "incident response", "disaster response", "आपत्कालीन प्रतिसाद"),
    },
    "technical": {
        "Equipment maintenance": ("equipment maintenance", "technical maintenance", "maintained equipment", "repair", "troubleshooting", "दुरुस्ती", "देखभाल"),
        "Communications systems": ("communication systems", "radio communications", "radio operator", "communications equipment", "संचार प्रणाली", "दळणवळण"),
        "Vehicle and fleet operations": ("vehicle maintenance", "fleet", "driving", "vehicle operator", "वाहन देखभाल"),
        "Technical operations": ("technical operations", "electronics", "network systems", "computer systems", "technical systems"),
    },
    "logistics": {
        "Logistics coordination": ("logistics", "supply chain", "supply operations", "रसद", "लॉजिस्टिक्स"),
        "Inventory management": ("inventory", "stock control", "stores management", "warehouse", "साठा व्यवस्थापन"),
        "Procurement and supply": ("procurement", "supplies", "supply management", "material management", "पुरवठा"),
        "Transport coordination": ("transport coordination", "transport operations", "movement coordination", "वाहतूक"),
    },
    "management": {
        "Record keeping": ("maintained records", "record keeping", "documentation", "records management", "नोंदी"),
        "Reporting": ("reports", "report writing", "briefings", "situation reports", "अहवाल"),
        "Administrative coordination": ("administration", "administrative", "scheduling", "coordination", "प्रशासन"),
        "Resource planning": ("resource planning", "resource management", "allocation", "planning resources"),
    },
    "communication": {
        "Written communication": ("written communication", "correspondence", "documentation", "report writing"),
        "Briefing and presentation": ("briefing", "briefings", "presentation", "presented to"),
        "Cross-team coordination": ("liaison", "stakeholder", "coordinated with", "interdepartmental", "समन्वय"),
    },
    "soft": {
        "Problem solving": ("problem solving", "problem-solving", "resolved issues", "critical thinking", "समस्या समाधान"),
        "Team collaboration": ("teamwork", "collaborated", "worked with teams", "team collaboration", "सहकार्य"),
        "Adaptability": ("adaptability", "adaptable", "flexible", "managed change", "अनुकूलन"),
        "Attention to detail": ("attention to detail", "quality control", "inspection", "accuracy", "तपशील"),
        "Time management": ("time management", "prioritized", "met deadlines", "समय प्रबंधन"),
    },
    "domain_knowledge": {
        "Maritime operations": ("maritime", "naval operations", "shipboard", "समुद्री संचालन"),
        "Aviation operations": ("aviation", "air operations", "aircraft", "विमान संचालन"),
        "Medical and first aid": ("first aid", "medical response", "combat medic", "चिकित्सा", "प्राथमिक उपचार"),
        "Defense and security domain": ("defense operations", "military operations", "force protection", "defence", "रक्षा क्षेत्र"),
        "Emergency management": ("emergency management", "disaster management", "disaster response", "आपदा प्रबंधन"),
    },
}

_OUTCOME_TERMS = ("achieved", "improved", "reduced", "increased", "delivered", "completed", "awarded", "recognized", "saved", "उपलब्धि", "सुधार")
_NUMBERED_OUTCOME = re.compile(r"\b\d+(?:\.\d+)?\s*(?:%|(?:percent|people|personnel|vehicles|units|projects|hours|days|months|years)\b)", re.IGNORECASE)
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?।])\s+|[\r\n•]+")


def _normalise(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _split_entries(value):
    parts = re.split(r"[,;\n•]+", str(value or ""))
    return list(dict.fromkeys(item.strip(" -\t") for item in parts if item.strip(" -\t")))


def _find_term(text, term):
    pattern = re.escape(term)
    if " " not in term and all(ord(character) < 128 for character in term):
        pattern = rf"(?<!\w){pattern}(?!\w)"
    return re.search(pattern, text, re.IGNORECASE)


def _source_material(profile):
    source = {
        "service_branch": profile.get_service_branch_display() if profile.service_branch else "",
        "service_role": _normalise(profile.service_role),
        "responsibilities": _normalise(profile.responsibility_notes)[:10_000],
        "equipment": _normalise(profile.equipment_used)[:10_000],
        "self_described_skills": _normalise(profile.self_described_skills)[:5_000],
        "military_training": _normalise(profile.military_training)[:5_000],
        "career_interest": _normalise(profile.career_interest),
        "education_level": profile.get_education_level_display() if profile.education_level else "",
        "education_details": _normalise(profile.education_details),
        "certifications": _normalise(profile.certifications)[:5_000],
        "maintains_records": bool(profile.maintains_records),
        "logistics_experience": bool(profile.logistics_experience),
        "trains_personnel": bool(profile.trains_personnel),
        "technical_maintenance": bool(profile.technical_maintenance),
        "communication_systems": bool(profile.communication_systems),
        "supervises_people": bool(profile.supervises_people),
        "team_size": profile.team_size,
        "service_start_date": profile.service_start_date.isoformat() if profile.service_start_date else None,
        "service_end_date": profile.service_end_date.isoformat() if profile.service_end_date else None,
        "profile_source": profile.profile_source,
        "resume_text": "",
    }
    if profile.profile_source == VeteranProfile.CareerProfileSource.RESUME and profile.source_resume_id:
        source["resume_text"] = _normalise(profile.source_resume.extracted_text)[:250_000]
    return source


def source_fingerprint(source):
    encoded = json.dumps(source, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _service_years(profile, source_text):
    if profile.service_start_date and profile.service_end_date:
        days = (profile.service_end_date - profile.service_start_date).days
        return round(max(0, days) / 365.2425, 1)
    match = re.search(r"\b(\d{1,2}(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:military\s+)?(?:service|experience)\b", source_text, re.IGNORECASE)
    if match:
        return float(match.group(1))
    return None


def extract_profile(profile):
    source = _source_material(profile)
    fingerprint = source_fingerprint(source)
    text_fields = {
        "service_role": source["service_role"],
        "responsibilities": source["responsibilities"],
        "equipment": source["equipment"],
        "self_described_skills": source["self_described_skills"],
        "military_training": source["military_training"],
        "career_interest": source["career_interest"],
        "resume": source["resume_text"],
    }
    combined = "\n".join(value for value in text_fields.values() if value)
    detected = []
    seen = set()
    for category, named_terms in SKILL_TAXONOMY.items():
        for skill_name, terms in named_terms.items():
            if skill_name.casefold() in seen:
                continue
            evidence = []
            for field, value in text_fields.items():
                match = next((match for term in terms if (match := _find_term(value, term))), None)
                if match:
                    start = max(0, match.start() - 100)
                    evidence.append({"source": field, "text": value[start:start + 240]})
            boolean_fields = {
                "Record keeping": "maintains_records",
                "Logistics coordination": "logistics_experience",
                "Training and mentoring": "trains_personnel",
                "Equipment maintenance": "technical_maintenance",
                "Communications systems": "communication_systems",
                "Team leadership": "supervises_people",
            }
            field_name = boolean_fields.get(skill_name)
            if field_name and source[field_name]:
                evidence.append({"source": "guided_profile", "text": "Veteran selected this experience in the profile builder."})
            if evidence:
                detected.append({"name": skill_name, "category": category, "evidence": evidence[:MAX_EVIDENCE]})
                seen.add(skill_name.casefold())

    for explicit_skill in _split_entries(source["self_described_skills"]):
        if len(explicit_skill) > 1 and explicit_skill.casefold() not in seen:
            detected.append({"name": explicit_skill[:80], "category": "self_described", "evidence": [{"source": "self_described_skills", "text": explicit_skill[:240]}]})
            seen.add(explicit_skill.casefold())
    detected = detected[:MAX_SKILLS]

    statements = []
    for field in ("responsibilities", "resume"):
        for sentence in _SENTENCE_SPLIT.split(text_fields[field]):
            sentence = _normalise(sentence).strip(" -•")
            if len(sentence) >= 22 and sentence.casefold() not in {item.casefold() for item in statements}:
                statements.append(sentence[:500])
    achievements = [
        item for item in statements
        if _NUMBERED_OUTCOME.search(item) or any(term in item.casefold() for term in _OUTCOME_TERMS)
    ][:20]

    education = list(dict.fromkeys(item[:160] for item in [source["education_level"], *_split_entries(source["education_details"])] if item))[:20]
    certifications = list(dict.fromkeys(item[:160] for item in _split_entries(source["certifications"])))[:30]
    training = list(dict.fromkeys(item[:160] for item in _split_entries(source["military_training"])))[:30]
    roles = [source["service_role"][:160]] if source["service_role"] else []
    if profile.supervises_people and profile.team_size:
        statements.append(f"Supervised a team of approximately {profile.team_size} people.")
    if profile.maintains_records:
        statements.append("Maintained records or reports (selected in guided profile).")
    if profile.logistics_experience:
        statements.append("Handled logistics or supplies (selected in guided profile).")
    if profile.trains_personnel:
        statements.append("Trained or mentored others (selected in guided profile).")
    if profile.technical_maintenance:
        statements.append("Maintained technical equipment (selected in guided profile).")
    if profile.communication_systems:
        statements.append("Used communication systems (selected in guided profile).")

    result = {
        "engine": ENGINE_VERSION,
        "profile_source": profile.profile_source,
        "skills": detected,
        "transferable_skills": list(dict.fromkeys(
            item["name"] for item in detected if item["category"] != "domain_knowledge"
        ))[:MAX_SKILLS],
        "domain_knowledge": list(dict.fromkeys(
            item["name"] for item in detected if item["category"] == "domain_knowledge"
        ))[:MAX_SKILLS],
        "experience": {
            "roles": roles,
            "years_of_service": _service_years(profile, combined),
            "responsibilities": statements[:40],
            "team_size": profile.team_size if profile.supervises_people else None,
            "summary": " ".join(statements[:3])[:1200],
        },
        "education": education,
        "certifications": certifications,
        "military_training": training,
        "achievements": achievements,
        "career_interest": source["career_interest"],
        "keywords": list(dict.fromkeys([item["name"] for item in detected] + ([source["service_branch"]] if source["service_branch"] else [])))[:100],
        "review_note": "Suggestions are grounded in the details you provided. Review them for accuracy before using them in applications.",
    }
    return source, fingerprint, result
