from typing import List, Dict
from collections import defaultdict

from analyzers.base_analyzer import BaseAnalyzer
from models.inspection_record import InspectionRecord


class OperatorAnalyzer(BaseAnalyzer):
    def get_source_type(self) -> str:
        return "操作员"

    def _group_records(self) -> Dict[str, List[InspectionRecord]]:
        grouped = defaultdict(list)
        for record in self.records:
            grouped[record.operator].append(record)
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
                evidence.append(f"操作员 {group_id} 的缺陷率高于基线 {round((rate_ratio - 1) * 100, 1)}%")
        elif defect_rate > 0:
            evidence.append(f"操作员 {group_id} 存在缺陷记录 (缺陷率: {round(defect_rate * 100, 1)}%)")

        if avg_severity > baseline_severity and avg_severity > 0:
            evidence.append(f"操作员 {group_id} 的缺陷严重程度较高 (当前: {round(avg_severity, 2)} vs 基线: {round(baseline_severity, 2)})")

        if rework_failure_rate > baseline_rework and rework_failure_rate > 0:
            evidence.append(f"操作员 {group_id} 的返工失败率较高 ({round(rework_failure_rate * 100, 1)}%)")

        equipments = defaultdict(int)
        for r in records:
            equipments[r.equipment_id] += 1
        if len(equipments) > 1:
            evidence.append(f"该操作员操作过 {len(equipments)} 台不同设备: {', '.join(equipments.keys())}")

        evidence.append(f"分析样本数: {len(records)} 条记录")
        
        return evidence
