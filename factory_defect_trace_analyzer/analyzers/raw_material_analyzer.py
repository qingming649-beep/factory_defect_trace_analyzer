from typing import List, Dict
from collections import defaultdict

from analyzers.base_analyzer import BaseAnalyzer, RiskEvidence
from models.inspection_record import InspectionRecord
from config.risk_weights import CROSS_LINE_CONSISTENCY_BONUS


class RawMaterialAnalyzer(BaseAnalyzer):
    def get_source_type(self) -> str:
        return "原料批次"

    def _group_records(self) -> Dict[str, List[InspectionRecord]]:
        grouped = defaultdict(list)
        for record in self.records:
            grouped[record.raw_material_batch].append(record)
        return grouped

    def analyze(self) -> List[RiskEvidence]:
        results = []
        for group_id, records in self.grouped_records.items():
            evidence = self._analyze_group(group_id, records)
            if evidence:
                evidence = self._adjust_for_cross_line_consistency(evidence, records)
                results.append(evidence)
        
        results.sort(key=lambda x: x.risk_score, reverse=True)
        return results

    def _adjust_for_cross_line_consistency(self, evidence: RiskEvidence, records: List[InspectionRecord]) -> RiskEvidence:
        lines = defaultdict(list)
        for r in records:
            lines[r.production_line].append(r)
        
        if len(lines) >= 2:
            line_defect_rates = {}
            for line, line_records in lines.items():
                defective = [r for r in line_records if r.is_defective]
                defect_rate = len(defective) / len(line_records) if line_records else 0
                line_defect_rates[line] = defect_rate
            
            all_high = all(rate > 0.05 for rate in line_defect_rates.values()) if line_defect_rates else False
            
            if all_high:
                evidence.risk_score *= (1 + CROSS_LINE_CONSISTENCY_BONUS)
                evidence.evidence_details.append(
                    f"重要: 该原料批次在 {len(lines)} 条不同生产线均出现缺陷，说明问题很可能来自原料而非特定设备或生产线"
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
        
        baseline_defect_rate = baseline.get('defect_rate', 0.0)
        baseline_severity = baseline.get('avg_severity', 0.0)

        if baseline_defect_rate > 0:
            rate_ratio = defect_rate / baseline_defect_rate
            if rate_ratio > 1.5:
                evidence.append(f"原料批次 {group_id} 缺陷率高于基线 {round((rate_ratio - 1) * 100, 1)}%")
        elif defect_rate > 0:
            evidence.append(f"原料批次 {group_id} 存在缺陷记录 (缺陷率: {round(defect_rate * 100, 1)}%)")

        if avg_severity > baseline_severity and avg_severity > 0:
            evidence.append(f"缺陷严重程度较高 (当前: {round(avg_severity, 2)} vs 基线: {round(baseline_severity, 2)})")

        lines = set(r.production_line for r in records)
        if len(lines) >= 2:
            evidence.append(f"该原料批次跨 {len(lines)} 条生产线使用: {', '.join(sorted(lines))}")

        equipments = set(r.equipment_id for r in records)
        if len(equipments) >= 2:
            evidence.append(f"涉及 {len(equipments)} 台不同设备")

        defect_types = defaultdict(int)
        for r in defective_records:
            if r.defect_type:
                defect_types[r.defect_type] += 1
        if defect_types:
            top_defect = max(defect_types.items(), key=lambda x: x[1])
            evidence.append(f"主要缺陷类型: {top_defect[0]} (出现 {top_defect[1]} 次)")

        evidence.append(f"分析样本数: {len(records)} 条记录, 缺陷 {len(defective_records)} 条")
        
        return evidence
