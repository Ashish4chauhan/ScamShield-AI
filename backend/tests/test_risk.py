from app.services.risk import score_risk


def test_risk_score_renormalizes_when_threat_intelligence_is_missing():
    result = score_risk(model_probability=0.8, indicator_score=50, threat_score=None)

    assert result.score == 67
    assert result.level == "high"
    assert result.sources == ["model", "indicators"]


def test_risk_score_marks_no_evidence_as_low():
    result = score_risk(model_probability=0.0, indicator_score=0, threat_score=None)

    assert result.score == 0
    assert result.level == "low"
