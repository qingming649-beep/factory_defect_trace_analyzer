from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from collections import defaultdict
from abc import ABC, abstractmethod

from models.inspection_record import InspectionRecord
from config.risk_weights import (
    SEVERITY_WEIGHTS,
    REWORK_FAILURE_PENALTY,
    MINIMUM_SAMPLES_FOR_ANALYSIS
)


@dataclass
class RiskEvidence:
    source_type: str
    source_id: str
    risk_score: float
    defect_rate: float
    severity_score: float
    total_records: int
    defective_count: int
    evidence_details: List[str]
    rework_failure_rate: float = 0.0


class BaseAnalyzer(ABC):
    def __init__(self, records: List[InspectionRecord]):
        self.records = records
        self.grouped_records = self._group_records()

    @abstractmethod
    def _group_records(self) -> Dict[str, List[InspectionRecord]]:
        pass

    def _calculate_baseline(self) -> Dict[str, float]:
        total_records = len(self.records)
        defective_records = [r for r in self.records if r.is_defective]
        
        if total_records == 0:
            return {
                'defect_rate': 0.0,
                'avg_severity': 0.0,
                'rework_failure_rate': 0.0
            }
        
        defect_rate = len(defective_records) / total_records
        
        total_severity = sum(r.severity_score for r in defective_records)
        avg_severity = total_severity / len(defective_records) if defective_records else 0.0
        
        rework_needed = [r for r in defective_records if r.rework_success is not None]
        rework_failed = [r for r in rework_needed if not r.rework_success]
        rework_failure_rate = len(rework_failed) / len(rework_needed) if rework_needed else 0.0
        
        return {
            'defect_rate': defect_rate,
            'avg_severity': avg_severity,
            'rework_failure_rate': rework_failure_rate,
            'total_records': total_records
        }

    def _analyze_group(self, group_id: str, records: List[InspectionRecord]) -> Optional[RiskEvidence]:
        if len(records) < MINIMUM_SAMPLES_FOR_ANALYSIS:
            return None
        
        total_records = len(records)
        defective_records = [r for r in records if r.is_defective]
        defective_count = len(defective_records)
        defect_rate = defective_count / total_records if total_records > 0 else 0.0
        
        severity_scores = [r.severity_score for r in defective_records]
        avg_severity = sum(severity_scores) / len(severity_scores) if severity_scores else 0.0
        
        rework_needed = [r for r in defective_records if r.rework_success is not None]
        rework_failed = [r for r in rework_needed if not r.rework_success]
        rework_failure_rate = len(rework_failed) / len(rework_needed) if rework_needed else 0.0
        
        baseline = self._calculate_baseline()
        
        risk_score = self._calculate_risk_score(
            defect_rate, avg_severity, rework_failure_rate,
            baseline['defect_rate'], baseline['avg_severity'], baseline['rework_failure_rate']
        )
        
        evidence_details = self._gather_evidence_details(
            group_id, records, defective_records, defect_rate,
            avg_severity, rework_failure_rate, baseline
        )
        
        return RiskEvidence(
            source_type=self.get_source_type(),
            source_id=group_id,
            risk_score=risk_score,
            defect_rate=defect_rate,
            severity_score=avg_severity,
            total_records=total_records,
            defective_count=defective_count,
            evidence_details=evidence_details,
            rework_failure_rate=rework_failure_rate
        )

    def _calculate_risk_score(
        self,
        defect_rate: float,
        avg_severity: float,
        rework_failure_rate: float,
        baseline_defect_rate: float,
        baseline_severity: float,
        baseline_rework: float
    ) -> float:
        if baseline_defect_rate > 0:
            rate_ratio = defect_rate / baseline_defect_rate
        else:
            rate_ratio = defect_rate * 2 if defect_rate > 0 else 0
        
        if baseline_severity > 0:
            severity_ratio = avg_severity / baseline_severity
        else:
            severity_ratio = avg_severity / 2 if avg_severity > 0 else 0
        
        if baseline_rework > 0:
            rework_ratio = (rework_failure_rate + 0.001) / (baseline_rework + 0.001)
        else:
            rework_ratio = rework_failure_rate * REWORK_FAILURE_PENALTY if rework_failure_rate > 0 else 0
        
        risk_score = (
            rate_ratio * 0.4 +
            severity_ratio * 0.35 +
            rework_ratio * 0.25
        )
        
        return risk_score

    @abstractmethod
    def get_source_type(self) -> str:
        pass

    @abstractmethod
    def _gather_evidence_details(
        self,
        group_id: str,
        records: List[InspectionRecord],
        defective_records: List[InspectionRecord],
        defect_rate: float,
        avg_severity: float,
        rework_failure_rate: float,
        baseline: Dict[str, float]
    ) -> List[str]:
        pass

    def analyze(self) -> List[RiskEvidence]:
        results = []
        for group_id, records in self.grouped_records.items():
            evidence = self._analyze_group(group_id, records)
            if evidence:
                results.append(evidence)
        
        results.sort(key=lambda x: x.risk_score, reverse=True)
        return results
