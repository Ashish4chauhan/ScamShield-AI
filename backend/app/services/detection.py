import ipaddress
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from app.services.risk import score_risk

_ml_root = Path(__file__).resolve().parents[3] / "ml"
if str(_ml_root) not in sys.path:
    sys.path.insert(0, str(_ml_root))
try:
    from src.inference.message_model import predict_message
    from src.inference.url_model import predict_url
    from src.features.url_features import extract_url_features
except ImportError:
    predict_message = None
    predict_url = None
    extract_url_features = None


MESSAGE_RULES = [
    ("otp_request", re.compile(r"\b(?:otp|one[- ]time (?:password|code))\b", re.I), "Requests a one-time code."),
    ("credential_request", re.compile(r"\b(?:password|login credentials|bank details)\b", re.I), "Requests sensitive account or banking information."),
    ("payment_request", re.compile(r"\b(?:pay|payment|fee|deposit|transfer)\b", re.I), "Mentions a payment or transfer."),
    ("urgency", re.compile(r"\b(?:urgent|immediately|right now|within \d+ hours|account is locked)\b", re.I), "Uses urgent or threatening language."),
    ("reward_claim", re.compile(r"\b(?:claim|won|winner|reward|prize|free gift)\b", re.I), "Promises a reward or prize."),
    ("job_offer", re.compile(r"\b(?:job offer|hiring|work from home|salary)\b", re.I), "Contains employment-offer language."),
    ("link", re.compile(r"https?://\S+|www\.\S+", re.I), "Contains a link that should be checked separately."),
]


def analyze_message(text: str) -> dict:
    indicators = [{"type": name, "description": description, "evidence": match.group(0), "severity": "high" if name in {"otp_request", "credential_request", "payment_request"} else "medium"} for name, pattern, description in MESSAGE_RULES if (match := pattern.search(text))]
    indicator_score = min(100, sum(35 if item["severity"] == "high" else 18 for item in indicators))
    model_result = None
    if predict_message is not None:
        try:
            model_result = predict_message(text)
        except FileNotFoundError:
            pass
    risk = score_risk(model_result["spam_probability"] if model_result else None, indicator_score, None)
    has_social_engineering = any(item["type"] in {"otp_request", "credential_request"} for item in indicators)
    has_scam_context = any(item["type"] in {"payment_request", "job_offer", "reward_claim"} for item in indicators)
    prediction = "phishing_social_engineering" if has_social_engineering else "potential_scam" if has_scam_context else "spam" if model_result and model_result["prediction"] == "spam" else "legitimate" if model_result else "unclassified"
    return {
        "prediction": prediction,
        "confidence": model_result["confidence"] if model_result else None,
        "risk_score": risk.score,
        "risk_level": risk.level,
        "indicators": indicators,
        "recommendations": _message_recommendations(indicators),
        "model_version": model_result["model_version"] if model_result else "indicators-only-0.1",
        "explanation": "A binary SMS spam model is combined with transparent language indicators." if model_result else "This result uses transparent pattern indicators because the trained message model is unavailable.",
    }


def _message_recommendations(indicators: list[dict]) -> list[str]:
    recommendations = ["Do not share passwords, OTPs, or payment details in response to an unsolicited message."]
    if any(item["type"] == "link" for item in indicators):
        recommendations.append("Analyze links separately and avoid opening them until verified.")
    if any(item["type"] == "job_offer" for item in indicators):
        recommendations.append("Verify the employer and never pay upfront recruitment fees.")
    return recommendations


def analyze_url(value: str) -> dict:
    candidate = value.strip()
    scheme_match = re.match(r"^([a-z][a-z0-9+.-]*):", candidate, re.I)
    if scheme_match and scheme_match.group(1).lower() not in {"http", "https"}:
        remainder = candidate[len(scheme_match.group(0)):]
        possible_host = scheme_match.group(1).lower()
        is_host_port = remainder[:1].isdigit() and ("." in possible_host or possible_host == "localhost")
        if not is_host_port:
            return _invalid_url_result(candidate, "Only HTTP and HTTPS URLs can be analyzed.")
        normalized = f"https://{candidate}"
    else:
        normalized = candidate if scheme_match else f"https://{candidate}"
    try:
        parsed = urlsplit(normalized)
        host = (parsed.hostname or "").lower()
        parsed.port  # Validate the port before using URL-derived features.
    except ValueError:
        return _invalid_url_result(candidate, "The URL syntax, hostname, or port is invalid.")

    indicators = []
    invalid_url = parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname
    if invalid_url:
        return _invalid_url_result(candidate, "Only absolute HTTP or HTTPS URLs with a hostname can be analyzed.")
    try:
        ip_host = ipaddress.ip_address(host) is not None
    except ValueError:
        ip_host = False
    if ip_host:
        indicators.append({"type": "ip_address_host", "description": "The URL uses a raw IP address as its host.", "evidence": host, "severity": "high"})
    if "@" in parsed.netloc:
        indicators.append({"type": "userinfo", "description": "The URL contains user-info before its host.", "evidence": parsed.netloc, "severity": "high"})
    if len(candidate) > 120:
        indicators.append({"type": "long_url", "description": "The URL is unusually long.", "evidence": f"{len(candidate)} characters", "severity": "medium"})
    if "xn--" in host:
        indicators.append({"type": "punycode", "description": "The hostname uses an internationalized punycode label.", "evidence": host, "severity": "medium"})
    suspicious_terms = [term for term in ("verify", "login", "secure", "account", "wallet", "update", "signin", "password", "bank", "confirm") if term in candidate.lower()]
    if len(suspicious_terms) >= 2:
        indicators.append({"type": "sensitive_words", "description": "The URL combines account-related terms.", "evidence": ", ".join(suspicious_terms), "severity": "medium"})
    indicator_score = min(100, sum(55 if item["type"] == "ip_address_host" else 45 if item["severity"] == "high" else 20 for item in indicators if item["type"] != "invalid_url"))
    model_result = None
    if not invalid_url and predict_url is not None:
        try:
            model_result = predict_url(candidate)
        except FileNotFoundError:
            pass
    risk = score_risk(model_result["phishing_probability"] if model_result else None, indicator_score, None)
    return {
        "prediction": "unclassified" if invalid_url else "potential_phishing" if model_result and model_result["prediction"] == "phishing" else "legitimate" if model_result else "potential_phishing" if risk.score >= 25 else "unclassified",
        "confidence": model_result["confidence"] if model_result else None,
        "risk_score": risk.score,
        "risk_level": risk.level,
        "indicators": indicators,
        "features": extract_url_features(candidate) if extract_url_features else {},
        "visited": False,
        "recommendations": ["HTTPS alone does not establish trust.", "Verify the domain through a trusted source before entering credentials."],
        "model_version": model_result["model_version"] if model_result else "indicators-only-0.1",
        "explanation": "A model trained on URL-derived features and static indicators informed this result. The URL was not opened or resolved." if model_result else "The URL was parsed and scored locally; the application did not request it or resolve its destination.",
    }


def _invalid_url_result(candidate: str, description: str) -> dict:
    indicator = {"type": "invalid_url", "description": description, "severity": "low"}
    risk = score_risk(None, 0, None)
    return {
        "prediction": "unclassified",
        "confidence": None,
        "risk_score": risk.score,
        "risk_level": risk.level,
        "indicators": [indicator],
        "features": {},
        "visited": False,
        "recommendations": ["Enter a complete HTTP or HTTPS URL to analyze."],
        "model_version": "input-validation-1.0",
        "explanation": "The input did not meet the supported URL format. No request was made.",
    }
