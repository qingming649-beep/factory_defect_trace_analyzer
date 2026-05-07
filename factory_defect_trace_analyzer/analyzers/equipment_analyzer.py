from typing import List, Dict
from collections import defaultdict

from analyzers.base_analyzer import BaseAnalyzer, RiskEvidence
from models.inspection_record import InspectionRecord


class EquipmentAnalyzer(BaseAnalyzer):
    def get_source_type(self) -> str:
        return "设备"

    def _group_records(self) -> Dict[str, List[InspectionRecord]]:
        grouped = defaultdict(list)
        for record in self.records:
            grouped[record.equipment_id].append(record)
        return grouped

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
        
        baseline_defect_rate = baseline.get('defect_rate', 0.0)
        baseline_severity = baseline.get('avg_severity', 0.0)
        baseline_rework = baseline.get('rework_failure_rate', 0.0)

        if baseline_defect_rate > 0:
            rate_ratio = defect_rate / baseline_defect_rate
            if rate_ratio > 1.5:
                evidence.append(f"缺陷率高于基线 {round((rate_ratio - 1) * 100, 1)}% (当前: {round(defect_rate * 100, 1)}%, 基线: {round(baseline_defect_rate * 100, 1)}%)")
        elif defect_rate > 0:
            evidence.append(f"发现缺陷，而其他设备无缺陷 (缺陷率: {round(defect_rate * 100, 1)}%)")

        if baseline_severity > 0:
            severity_ratio = avg_severity / baseline_severity
            if severity_ratio > 1.3:
                evidence.append(f"缺陷严重程度高于基线 {round((severity_ratio - 1) * 100, 1)}% (当前: {round(avg_severity, 2)}, 基线: {round(baseline_severity, 2)})")
        elif avg_severity > 0:
            evidence.append(f"发现严重程度为 {round(avg_severity, 2)} 的缺陷")

        if rework_failure_rate > baseline_rework and rework_failure_rate > 0:
            evidence.append(f"返工失败率较高 ({round(rework_failure_rate * 100, 1)}% vs 基线 {round(baseline_rework * 100, 1)}%)")

        defect_types = defaultdict(int)
        for r in defective_records:
            if r.defect_type:
                defect_types[r.defect_type] += 1
        if defect_types:
            top_defects = sorted(defect_types.items(), key=lambda x: x[1], reverse=True)[:3]
            defect_str = ", ".join([f"{k}({v}次)" for k, v in top_defects])
            evidence.append(f"主要缺陷类型: {defect_str}")

        evidence.append(f"分析样本数: {len(records)} 条记录, 其中缺陷 {len(defective_records)} 条")
        
        return evidence
