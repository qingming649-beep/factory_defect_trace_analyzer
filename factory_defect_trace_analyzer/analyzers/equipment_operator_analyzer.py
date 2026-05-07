from typing import List, Dict
from collections import defaultdict

from analyzers.base_analyzer import BaseAnalyzer, RiskEvidence
from models.inspection_record import InspectionRecord


class EquipmentOperatorAnalyzer(BaseAnalyzer):
    def get_source_type(self) -> str:
        return "设备-操作员组合"

    def _group_records(self) -> Dict[str, List[InspectionRecord]]:
        grouped = defaultdict(list)
        for record in self.records:
            key = f"{record.equipment_id}-{record.operator}"
            grouped[key].append(record)
        return grouped

    def analyze(self) -> List[RiskEvidence]:
        results = []
        for group_id, records in self.grouped_records.items():
            evidence = self._analyze_group(group_id, records)
            if evidence:
                evidence = self._compare_with_individual_performance(evidence, records)
                results.append(evidence)
        
        results.sort(key=lambda x: x.risk_score, reverse=True)
        return results

    def _compare_with_individual_performance(self, evidence: RiskEvidence, records: List[InspectionRecord]) -> RiskEvidence:
        equipment_id = evidence.source_id.split('-')[0]
        operator = '-'.join(evidence.source_id.split('-')[1:])

        equipment_records = [r for r in self.records if r.equipment_id == equipment_id]
        operator_records = [r for r in self.records if r.operator == operator]

        eq_defective = [r for r in equipment_records if r.is_defective]
        eq_rate = len(eq_defective) / len(equipment_records) if equipment_records else 0

        op_defective = [r for r in operator_records if r.is_defective]
        op_rate = len(op_defective) / len(operator_records) if operator_records else 0

        comb_rate = evidence.defect_rate

        if comb_rate > eq_rate * 1.3 and comb_rate > op_rate * 1.3:
            evidence.risk_score *= 1.4
            evidence.evidence_details.insert(
                0,
                f"关键发现: 组合缺陷率 ({round(comb_rate * 100, 1)}%) 显著高于单独设备 ({round(eq_rate * 100, 1)}%) "
                f"和单独操作员 ({round(op_rate * 100, 1)}%) 的表现，说明设备与操作员之间存在交互问题"
            )
        elif comb_rate > eq_rate * 1.2:
            evidence.evidence_details.append(
                f"组合表现略差于单独设备表现 (组合: {round(comb_rate * 100, 1)}%, 设备单独: {round(eq_rate * 100, 1)}%)"
            )
        elif comb_rate > op_rate * 1.2:
            evidence.evidence_details.append(
                f"组合表现略差于单独操作员表现 (组合: {round(comb_rate * 100, 1)}%, 操作员单独: {round(op_rate * 100, 1)}%)"
            )

        return evidence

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
        
        equipment_id = group_id.split('-')[0]
        operator = '-'.join(group_id.split('-')[1:])
        
        baseline_defect_rate = baseline.get('defect_rate', 0.0)
        baseline_severity = baseline.get('avg_severity', 0.0)

        if baseline_defect_rate > 0:
            rate_ratio = defect_rate / baseline_defect_rate
            if rate_ratio > 1.5:
                evidence.append(f"设备 {equipment_id} 与操作员 {operator} 组合缺陷率高于基线 {round((rate_ratio - 1) * 100, 1)}%")
        elif defect_rate > 0:
            evidence.append(f"设备 {equipment_id} 与操作员 {operator} 组合存在缺陷记录 (缺陷率: {round(defect_rate * 100, 1)}%)")

        if avg_severity > baseline_severity and avg_severity > 0:
            evidence.append(f"组合缺陷严重程度较高 (当前: {round(avg_severity, 2)} vs 基线: {round(baseline_severity, 2)})")

        if rework_failure_rate > 0:
            evidence.append(f"返工失败率: {round(rework_failure_rate * 100, 1)}%")

        product_batches = set(r.product_batch for r in records)
        if len(product_batches) > 1:
            evidence.append(f"涉及 {len(product_batches)} 个产品批次")

        raw_materials = set(r.raw_material_batch for r in records)
        evidence.append(f"使用 {len(raw_materials)} 批原料")

        defect_types = defaultdict(int)
        for r in defective_records:
            if r.defect_type:
                defect_types[r.defect_type] += 1
        if defect_types:
            top_defects = sorted(defect_types.items(), key=lambda x: x[1], reverse=True)[:2]
            defect_str = ", ".join([f"{k}({v}次)" for k, v in top_defects])
            evidence.append(f"主要缺陷类型: {defect_str}")

        evidence.append(f"分析样本数: {len(records)} 条记录, 缺陷 {len(defective_records)} 条")
        
        return evidence
