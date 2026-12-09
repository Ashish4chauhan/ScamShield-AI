import ipaddress
import math
from collections import Counter
from urllib.parse import urlsplit


SUSPICIOUS_TERMS = ("verify", "login", "secure", "account", "wallet", "update", "signin", "password", "bank", "confirm")


def extract_url_features(value: str) -> dict[str, float]:
    candidate = value.strip()
    parsed = urlsplit(candidate if "://" in candidate else f"https://{candidate}")
    host = (parsed.hostname or "").lower().rstrip(".")
    path = parsed.path or ""
    labels = [part for part in host.split(".") if part]
    try:
        ip_address_host = ipaddress.ip_address(host) is not None
    except ValueError:
        ip_address_host = False
    try:
        explicit_port = parsed.port is not None
    except ValueError:
        explicit_port = False
    counts = Counter(host)
    host_entropy = -sum((count / max(1, len(host))) * math.log2(count / max(1, len(host))) for count in counts.values())
    letter_count = sum(char.isalpha() for char in candidate)
    digit_count = sum(char.isdigit() for char in candidate)
    return {
        "url_length": float(len(candidate)),
        "domain_length": float(len(host)),
        "hostname_length": float(len(host)),
        "dot_count": float(host.count(".")),
        "subdomain_count": float(max(0, len(labels) - 2)),
        "https": parsed.scheme.lower() == "https",
        "ip_address_host": ip_address_host,
        "special_symbol_count": float(sum(candidate.count(char) for char in "@%_")),
        "path_length": float(len(path)),
        "query_parameter_count": float(sum(bool(part) for part in parsed.query.split("&"))),
        "percent_encoding_count": float(candidate.lower().count("%")),
        "punycode": "xn--" in host,
        "digit_ratio": float(digit_count / max(1, len(candidate))),
        "letter_ratio": float(letter_count / max(1, len(candidate))),
        "hostname_entropy": float(host_entropy),
        "path_depth": float(sum(bool(part) for part in path.split("/"))),
        "hyphen_count": float(host.count("-")),
        "sensitive_term_count": float(sum(term in candidate.lower() for term in SUSPICIOUS_TERMS)),
        "explicit_port": explicit_port,
        "encoded_scheme_or_separators": float("%2f" in candidate.lower() or "%3a" in candidate.lower()),
    }
