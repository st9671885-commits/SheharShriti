import re
from difflib import SequenceMatcher


# ============================================================
# SHEHARSHRITI INCIDENT INTELLIGENCE ENGINE
# ============================================================
# FIX NOTES
# 1. Keywords are now matched as WHOLE WORDS. Before, "ev" matched
#    "every", "bus" matched "business", "tap" matched "tape", etc.
# 2. The submitted category wins a tie against another category.
# 3. Category/severity are returned both as plain text (for storing
#    on the incident) and inside the detailed analysis dictionary.
# ============================================================


CATEGORY_KEYWORDS = {
    "road": [
        "road", "pothole", "potholes", "street", "crater",
        "road damage", "broken road", "asphalt",
    ],
    "streetlight": [
        "streetlight", "street light", "lamp", "light pole",
        "lighting", "lights not working", "light not working",
    ],
    "waste": [
        "garbage", "waste", "trash", "dump", "dustbin",
        "rubbish", "waste collection",
    ],
    "drainage": [
        "drain", "drainage", "sewer", "sewage",
        "waterlogging", "flooded", "blocked drain",
    ],
    "water": [
        "water", "water supply", "pipe", "pipeline",
        "leakage", "water leak", "tap",
    ],
    "public-transport": [
        "bus", "bus stop", "public transport",
        "transport", "vehicle", "bus service",
    ],
    "ev-charging": [
        "ev", "electric vehicle", "charging",
        "charger", "charging station", "ev station",
    ],
}


SEVERITY_KEYWORDS = {
    "High": [
        "danger", "dangerous", "accident", "accidents", "injury",
        "injuries", "blocked", "major", "massive", "critical",
        "emergency", "unsafe", "risk", "hazard",
    ],
    "Medium": [
        "large", "damaged", "broken", "frequent",
        "serious", "problem", "issue",
    ],
    "Low": [
        "small", "minor", "slightly", "occasionally",
    ],
}

VALID_SEVERITIES = {"low": "Low", "medium": "Medium", "high": "High"}


# ============================================================
# TEXT HELPERS
# ============================================================

def normalize_text(text):
    if not text:
        return ""

    text = str(text).lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def contains_keyword(text, keyword):
    """
    Whole-word match (plural-friendly).
    'ev' matches 'ev' / 'evs' but NOT 'every' or 'level'.
    """
    keyword = normalize_text(keyword)

    if not keyword or not text:
        return False

    pattern = r"\b" + re.escape(keyword) + r"(?:s|es)?\b"

    return re.search(pattern, text) is not None


def normalize_category_name(value):
    if isinstance(value, dict):
        value = value.get("category", "")

    if value is None:
        return ""

    return str(value).strip().lower().replace("_", "-")


def normalize_severity_name(value, default="Medium"):
    if isinstance(value, dict):
        value = value.get("severity", "")

    if value is None:
        return default

    return VALID_SEVERITIES.get(str(value).strip().lower(), default)


# ============================================================
# CATEGORY CLASSIFICATION
# ============================================================

def classify_category(title, description, submitted_category):

    text = normalize_text(f"{title} {description}")
    title_text = normalize_text(title)

    scores = {}

    for category, keywords in CATEGORY_KEYWORDS.items():
        score = 0

        for keyword in keywords:
            if contains_keyword(text, keyword):
                score += 1

                if contains_keyword(title_text, keyword):
                    score += 1

        scores[category] = score

    submitted = normalize_category_name(submitted_category)

    best_category = max(scores, key=scores.get)
    best_score = scores[best_category]

    if best_score > 0:
        detected_category = best_category

        # The citizen's own choice wins a tie.
        if submitted in scores and scores[submitted] == best_score:
            detected_category = submitted
    else:
        detected_category = submitted or "other"

    highest_score = scores.get(detected_category, 0)

    if highest_score >= 3:
        confidence = "High"
    elif highest_score == 2:
        confidence = "Medium"
    else:
        confidence = "Low"

    return {
        "category": detected_category,
        "confidence": confidence,
        "scores": scores,
    }


# ============================================================
# SEVERITY ANALYSIS
# ============================================================

def analyze_severity(title, description, submitted_severity):

    text = normalize_text(f"{title} {description}")

    detected_severity = normalize_severity_name(submitted_severity)

    matched_keywords = []

    for severity, keywords in SEVERITY_KEYWORDS.items():
        for keyword in keywords:
            if contains_keyword(text, keyword):
                matched_keywords.append(normalize_text(keyword))

    # High severity terms override the citizen's selected severity.
    for keyword in SEVERITY_KEYWORDS["High"]:
        if contains_keyword(text, keyword):
            detected_severity = "High"
            break

    return {
        "severity": detected_severity,
        "matched_keywords": matched_keywords,
    }


# ============================================================
# TEXT / LOCATION SIMILARITY
# ============================================================

def calculate_text_similarity(text_a, text_b):

    a = normalize_text(text_a)
    b = normalize_text(text_b)

    if not a or not b:
        return 0.0

    return round(SequenceMatcher(None, a, b).ratio(), 2)


def calculate_location_similarity(location_a, location_b):

    a = normalize_text(location_a)
    b = normalize_text(location_b)

    if not a or not b:
        return 0.0

    return round(SequenceMatcher(None, a, b).ratio(), 2)


# ============================================================
# RELATED REPORT DETECTION
# ============================================================

def find_related_reports(new_report, existing_reports):

    related_reports = []

    new_text = f"{new_report['title']} {new_report['description']}"

    new_category = normalize_category_name(new_report.get("category"))

    for report in existing_reports:

        old_text = f"{report['title']} {report['description']}"

        text_similarity = calculate_text_similarity(new_text, old_text)

        location_similarity = calculate_location_similarity(
            new_report["location"],
            report["location"],
        )

        same_category = (
            new_category == normalize_category_name(report.get("category"))
        )

        relationship_score = 0

        if text_similarity >= 0.55:
            relationship_score += 1

        if location_similarity >= 0.60:
            relationship_score += 1

        if same_category:
            relationship_score += 1

        if relationship_score >= 2:
            related_reports.append({
                "incident_id": report["incident_id"],
                "text_similarity": text_similarity,
                "location_similarity": location_similarity,
                "same_category": same_category,
                "relationship_score": relationship_score,
            })

    return related_reports


# ============================================================
# EXPLANATION
# ============================================================

def generate_explanation(category_result, severity_result, related_reports):

    category = category_result["category"]
    confidence = category_result["confidence"]
    severity = severity_result["severity"]

    parts = [
        f"Issue classified as {category} "
        f"with {confidence.lower()} confidence.",
        f"Recommended severity: {severity}.",
    ]

    if related_reports:
        parts.append(
            f"{len(related_reports)} potentially related report(s) "
            "were detected using text, category and location similarity."
        )
    else:
        parts.append("No strongly related existing report was detected.")

    return " ".join(parts)


# ============================================================
# MAIN ANALYSIS PIPELINE
# ============================================================

def analyze_report(report, existing_reports):

    category_result = classify_category(
        title=report["title"],
        description=report["description"],
        submitted_category=report["category"],
    )

    severity_result = analyze_severity(
        title=report["title"],
        description=report["description"],
        submitted_severity=report["severity"],
    )

    analyzed_report = {
        **report,
        "category": category_result["category"],
        "severity": severity_result["severity"],
    }

    related_reports = find_related_reports(
        new_report=analyzed_report,
        existing_reports=existing_reports,
    )

    explanation = generate_explanation(
        category_result,
        severity_result,
        related_reports,
    )

    incident_type = (
        "Potential Related Incident"
        if related_reports
        else "Potential New Incident"
    )

    return {
        # Detailed dictionaries (kept for the AI explanation panel)
        "category": category_result,
        "severity": severity_result,

        # Plain-text values that are safe to store on the incident
        "category_name": category_result["category"],
        "severity_name": severity_result["severity"],

        "related_reports": related_reports,
        "incident_type": incident_type,
        "explanation": explanation,
    }
