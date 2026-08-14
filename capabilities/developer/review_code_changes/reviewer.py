import logging
from typing import Any, Dict, List, Optional, Tuple

from capabilities.developer.review_code_changes.configuration import ReviewCodeConfig
from capabilities.developer.review_code_changes.models import ReviewFinding

logger = logging.getLogger("AURA.Capabilities.ReviewCode.Reviewer")


class CodeReviewer:
    def __init__(self, config: Optional[ReviewCodeConfig] = None):
        self.config = config or ReviewCodeConfig()

    def process_and_evaluate_findings(
        self,
        raw_findings: List[ReviewFinding],
        severity_threshold: str = "INFO",
    ) -> Tuple[List[ReviewFinding], str, str, float]:
        severity_rank = {"CRITICAL": 5, "HIGH": 4, "MEDIUM": 3, "LOW": 2, "INFO": 1}
        min_rank = severity_rank.get(severity_threshold.upper(), 1)

        filtered: List[ReviewFinding] = []
        for f in raw_findings:
            if f.confidence >= self.config.confidence_threshold:
                if severity_rank.get(f.severity.upper(), 1) >= min_rank:
                    filtered.append(f)

        if len(filtered) > self.config.max_findings:
            filtered = filtered[:self.config.max_findings]

        severities = [f.severity for f in filtered]
        overall_risk = "LOW"
        if "CRITICAL" in severities:
            overall_risk = "CRITICAL"
        elif "HIGH" in severities or severities.count("MEDIUM") >= 3:
            overall_risk = "HIGH"
        elif "MEDIUM" in severities:
            overall_risk = "MEDIUM"

        release_readiness = "READY"
        if overall_risk in ("CRITICAL", "HIGH"):
            release_readiness = "NOT_READY"
        elif overall_risk == "MEDIUM":
            release_readiness = "READY_WITH_WARNINGS"

        confidence_vals = [f.confidence for f in filtered] if filtered else [0.95]
        avg_confidence = sum(confidence_vals) / len(confidence_vals)

        return filtered, overall_risk, release_readiness, avg_confidence
