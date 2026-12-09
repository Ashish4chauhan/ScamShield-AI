import subprocess
import sys
from pathlib import Path

from app.services.detection import analyze_message, analyze_url


def test_message_flags_multiple_social_engineering_signals():
    result = analyze_message("Your account is locked. Send your OTP now to claim your reward.")

    assert result["risk_level"] in {"high", "critical"}
    assert {item["type"] for item in result["indicators"]} >= {"otp_request", "urgency"}
    assert result["model_version"] == "uci-sms-spam-1.0"


def test_url_analysis_is_static_and_flags_ip_host():
    result = analyze_url("http://192.0.2.10/login?verify=1")

    assert result["features"]["ip_address_host"] is True
    assert result["risk_level"] in {"high", "critical"}
    assert result["visited"] is False


def test_url_analysis_does_not_treat_https_as_safety_proof():
    result = analyze_url("https://example.com/account")

    assert result["features"]["https"] is True
    assert "HTTPS alone does not establish trust." in result["recommendations"]


def test_url_analysis_uses_trained_url_model():
    result = analyze_url("http://192.0.2.10/login?user=1&verify=2")

    assert result["prediction"] == "potential_phishing"
    assert result["model_version"] == "uci-phiusiil-1.0"
    assert result["confidence"] is not None
    assert result["visited"] is False


def test_malformed_url_port_does_not_crash_static_analysis():
    result = analyze_url("https://example.com:bad/login")

    assert result["prediction"] == "unclassified"
    assert any(item["type"] == "invalid_url" for item in result["indicators"])


def test_non_http_scheme_is_rejected_as_unclassified():
    result = analyze_url("javascript:alert(1)")

    assert result["prediction"] == "unclassified"
    assert any(item["type"] == "invalid_url" for item in result["indicators"])


def test_malformed_ipv6_url_is_reported_as_invalid_instead_of_raising():
    result = analyze_url("https://[::1/login")

    assert result["prediction"] == "unclassified"
    assert result["visited"] is False
    assert result["model_version"] == "input-validation-1.0"


def test_url_indicators_are_not_duplicated():
    result = analyze_url("https://user@example.com/verify/login/" + "x" * 140)
    indicator_types = [item["type"] for item in result["indicators"]]

    assert indicator_types.count("userinfo") == 1
    assert indicator_types.count("long_url") == 1


def test_trained_models_load_when_server_starts_from_backend_directory():
    backend_dir = Path(__file__).resolve().parents[1]
    script = "from app.services.detection import analyze_message, analyze_url; print(analyze_message('FreeMsg claim your reward').get('model_version')); print(analyze_url('http://192.0.2.10/login').get('model_version'))"
    result = subprocess.run([sys.executable, "-c", script], cwd=backend_dir, capture_output=True, text=True)

    assert result.returncode == 0, result.stderr
    assert "uci-sms-spam-1.0" in result.stdout
    assert "uci-phiusiil-1.0" in result.stdout
