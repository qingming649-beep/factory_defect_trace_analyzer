from typing import List, Dict
from collections import defaultdict

from analyzers.base_analyzer import BaseAnalyzer
from models.inspection_record import InspectionRecord


class ProductionLineAnalyzer(BaseAnalyzer):
    def get_source_type(self) -> str:
        return "生产线"

    def _group_records(self) -> Dict[str, List[InspectionRecord]]:
        grouped = defaultdict(list)
        for record in self.records:
            grouped[record.production_line].append(record)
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
                evidence.append(f"生产线 {group_id} 缺陷率高于基线 {round((rate_ratio - 1) * 100, 1)}% (当前: {round(defect_rate * 100, 1)}%, 基线: {round(baseline_defect_rate * 100, 1)}%)")
        elif defect_rate > 0:
            evidence.append(f"生产线 {group_id} 存在缺陷记录 (缺陷率: {round(defect_rate * 100, 1)}%)")

        if avg_severity > baseline_severity and avg_severity > 0:
            evidence.append(f"缺陷严重程度较高 (当前: {round(avg_severity, 2)} vs 基线: {round(baseline_severity, 2)})")

        if rework_failure_rate > baseline_rework and rework_failure_rate > 0:
            evidence.append(f"返工失败率较高 ({round(rework_failure_rate * 100, 1)}%)")

        equipments = set(r.equipment_id for r in records)
        evidence.append(f"生产线 {group_id} 包含 {len(equipments)} 台设备: {', '.join(sorted(equipments))}")

        operators = set(r.operator for r in records)
        evidence.append(f"涉及 {len(operators)} 名操作员")

        raw_materials = set(r.raw_material_batch for r in records)
        evidence.append(f"使用 {len(raw_materials)} 批原料")

        evidence.append(f"分析样本数: {len(records)} 条记录, 缺陷 {len(defective_records)} 条")
        
        return evidence
