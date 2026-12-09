from dataclasses import dataclass


@dataclass(frozen=True)
class RiskResult:
    score: int
    level: str
    sources: list[str]
    version: str = "risk-1.0"


def score_risk(model_probability: float | None, indicator_score: float | None, threat_score: float | None) -> RiskResult:
    components = []
    if model_probability is not None:
        components.append((0.45, max(0.0, min(100.0, model_probability * 100)), "model"))
    if indicator_score is not None:
        components.append((0.35, max(0.0, min(100.0, indicator_score)), "indicators"))
    if threat_score is not None:
        components.append((0.20, max(0.0, min(100.0, threat_score)), "threat_intelligence"))
    weight = sum(item[0] for item in components)
    score = round(sum(w * value for w, value, _ in components) / weight) if weight else 0
    level = "critical" if score >= 75 else "high" if score >= 50 else "medium" if score >= 25 else "low"
    return RiskResult(score=score, level=level, sources=[source for _, _, source in components])
