from typing import List, Dict
from collections import defaultdict

from analyzers.base_analyzer import BaseAnalyzer, RiskEvidence
from models.inspection_record import InspectionRecord


class ReworkFailureAnalyzer(BaseAnalyzer):
    def get_source_type(self) -> str:
        return "返工失败风险"

    def _group_records(self) -> Dict[str, List[InspectionRecord]]:
        grouped = defaultdict(list)
        defective_with_rework = [r for r in self.records if r.is_defective and r.rework_success is not None]
        
        for record in defective_with_rework:
            key = record.defect_type or "未知缺陷"
            grouped[key].append(record)
        
        return grouped

    def analyze(self) -> List[RiskEvidence]:
        results = []
        for group_id, records in self.grouped_records.items():
            evidence = self._analyze_group(group_id, records)
            if evidence:
                results.append(evidence)
        
        results.sort(key=lambda x: x.rework_failure_rate, reverse=True)
        return results

    def _analyze_group(self, group_id: str, records: List[InspectionRecord]) -> RiskEvidence:
        total_records = len(records)
        
        if total_records < 2:
            return None
        
        rework_failed = [r for r in records if not r.rework_success]
        rework_failure_rate = len(rework_failed) / total_records if total_records > 0 else 0.0
        
        severity_scores = [r.severity_score for r in records]
        avg_severity = sum(severity_scores) / len(severity_scores) if severity_scores else 0.0
        
        from config.risk_weights import REWORK_FAILURE_PENALTY
        risk_score = rework_failure_rate * avg_severity * REWORK_FAILURE_PENALTY
        
        defective_count = len(records)
        defect_rate = 1.0
        
        evidence_details = self._gather_evidence_details(
            group_id, records, records, defect_rate,
            avg_severity, rework_failure_rate, self._calculate_baseline()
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

    def _gather_evidence_details(
        self,
        group_id: str,
        records: List[InspectionRecord],
        defective_records: List[InspectionRecord],
        defect_rate: float,
        avg_severity: float,
        rework_failure_rate: float,
        baseline: Dict
    ) -> List[str]:
        evidence = []
        
        evidence.append(f"缺陷类型 '{group_id}' 的返工失败率为 {round(rework_failure_rate * 100, 1)}%")
        
        if rework_failure_rate >= 0.5:
            evidence.append(f"警告: 该缺陷类型返工失败率超过50%，需要特别关注")
        elif rework_failure_rate >= 0.3:
            evidence.append(f"注意: 该缺陷类型返工失败率较高，建议检查返工流程")

        sources = defaultdict(lambda: {'total': 0, 'failed': 0})
        for r in records:
            sources[r.equipment_id]['total'] += 1
            if not r.rework_success:
                sources[r.equipment_id]['failed'] += 1
        
        high_failure_equip = []
        for equip, stats in sources.items():
            if stats['total'] >= 2:
                fail_rate = stats['failed'] / stats['total']
                if fail_rate > rework_failure_rate * 1.2:
                    high_failure_equip.append(f"{equip}({round(fail_rate * 100, 1)}%)")
        
        if high_failure_equip:
            evidence.append(f"以下设备该缺陷返工失败率高于平均: {', '.join(high_failure_equip)}")

        operators = defaultdict(lambda: {'total': 0, 'failed': 0})
        for r in records:
            operators[r.operator]['total'] += 1
            if not r.rework_success:
                operators[r.operator]['failed'] += 1
        
        high_failure_ops = []
        for op, stats in operators.items():
            if stats['total'] >= 2:
                fail_rate = stats['failed'] / stats['total']
                if fail_rate > rework_failure_rate * 1.2:
                    high_failure_ops.append(f"{op}({round(fail_rate * 100, 1)}%)")
        
        if high_failure_ops:
            evidence.append(f"以下操作员该缺陷返工失败率高于平均: {', '.join(high_failure_ops)}")

        avg_sev_str = f"平均严重程度: {round(avg_severity, 2)}"
        evidence.append(avg_sev_str)

        evidence.append(f"分析样本数: {len(records)} 条缺陷记录")
        
        return evidence
