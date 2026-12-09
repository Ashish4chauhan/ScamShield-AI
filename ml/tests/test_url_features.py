from ml.src.features.url_features import extract_url_features


def test_url_feature_extraction_is_static_and_includes_host_and_path_signals():
    features = extract_url_features("https://192.0.2.4/login?user=1&verify=2")

    assert features["https"] == 1
    assert features["ip_address_host"] == 1
    assert features["path_length"] == 6
    assert features["query_parameter_count"] == 2
    assert features["sensitive_term_count"] == 2

