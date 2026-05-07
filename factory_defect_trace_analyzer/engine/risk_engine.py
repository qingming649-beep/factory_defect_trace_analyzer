from dataclasses import dataclass
from typing import List, Dict, Any
from collections import defaultdict

from models.inspection_record import InspectionRecord
from analyzers.base_analyzer import RiskEvidence
from analyzers.equipment_analyzer import EquipmentAnalyzer
from analyzers.operator_analyzer import OperatorAnalyzer
from analyzers.raw_material_analyzer import RawMaterialAnalyzer
from analyzers.production_line_analyzer import ProductionLineAnalyzer
from analyzers.equipment_operator_analyzer import EquipmentOperatorAnalyzer
from analyzers.rework_failure_analyzer import ReworkFailureAnalyzer
from config.risk_weights import RISK_LEVELS


@dataclass
class BatchRiskResult:
    product_batch: str
    risk_score: float
    risk_level: str
    total_records: int
    defective_count: int
    defect_rate: float
    top_risk_sources: List[Dict[str, Any]]
    summary: str


@dataclass
class LineSummary:
    production_line: str
    total_records: int
    defective_count: int
    defect_rate: float
    avg_severity: float
    rework_failure_rate: float
    key_observations: List[str]


@dataclass
class AnalysisResult:
    all_risk_evidences: List[RiskEvidence]
    batch_risks: List[BatchRiskResult]
    line_summaries: List[LineSummary]
    suspicious_sources_ranked: List[Dict[str, Any]]
    overall_summary: str


class RiskAssessmentEngine:
    def __init__(self, records: List[InspectionRecord]):
        self.records = records
        self._setup_analyzers()

    def _setup_analyzers(self):
        self.analyzers = {
            'equipment': EquipmentAnalyzer(self.records),
            'operator': OperatorAnalyzer(self.records),
            'raw_material': RawMaterialAnalyzer(self.records),
            'production_line': ProductionLineAnalyzer(self.records),
            'equipment_operator': EquipmentOperatorAnalyzer(self.records),
            'rework_failure': ReworkFailureAnalyzer(self.records)
        }

    def run_all_analyses(self) -> AnalysisResult:
        all_evidences = []
        
        for analyzer_name, analyzer in self.analyzers.items():
            evidences = analyzer.analyze()
            all_evidences.extend(evidences)
        
        ranked_sources = self._rank_suspicious_sources(all_evidences)
        
        batch_risks = self._analyze_batch_risks()
        
        line_summaries = self._generate_line_summaries()
        
        overall_summary = self._generate_overall_summary(all_evidences, batch_risks, line_summaries)
        
        return AnalysisResult(
            all_risk_evidences=all_evidences,
            batch_risks=batch_risks,
            line_summaries=line_summaries,
            suspicious_sources_ranked=ranked_sources,
            overall_summary=overall_summary
        )

    def _rank_suspicious_sources(self, all_evidences: List[RiskEvidence]) -> List[Dict[str, Any]]:
        type_weights = {
            "原料批次": 1.8,
            "设备-操作员组合": 1.5,
            "返工失败风险": 1.4,
            "设备": 1.3,
            "生产线": 1.1,
            "操作员": 1.0
        }
        
        scored_sources = []
        for evidence in all_evidences:
            weight = type_weights.get(evidence.source_type, 1.0)
            final_score = evidence.risk_score * weight
            
            if evidence.risk_score <= 1.0 and evidence.defect_rate < 0.05:
                continue
                
            scored_sources.append({
                "source_type": evidence.source_type,
                "source_id": evidence.source_id,
                "risk_score": round(evidence.risk_score, 3),
                "weighted_score": round(final_score, 3),
                "defect_rate": round(evidence.defect_rate * 100, 1),
                "severity_score": round(evidence.severity_score, 2),
                "rework_failure_rate": round(evidence.rework_failure_rate * 100, 1),
                "total_records": evidence.total_records,
                "defective_count": evidence.defective_count,
                "evidence_details": evidence.evidence_details
            })
        
        scored_sources.sort(key=lambda x: x["weighted_score"], reverse=True)
        
        return scored_sources

    def _analyze_batch_risks(self) -> List[BatchRiskResult]:
        from collections import defaultdict
        
        batch_records = defaultdict(list)
        for record in self.records:
            batch_records[record.product_batch].append(record)
        
        batch_risks = []
        
        for batch, records in batch_records.items():
            total = len(records)
            defective = [r for r in records if r.is_defective]
            defective_count = len(defective)
            
            if total == 0:
                continue
                
            defect_rate = defective_count / total
            
            severity_scores = [r.severity_score for r in defective]
            avg_severity = sum(severity_scores) / len(severity_scores) if severity_scores else 0.0
            
            batch_risk_score = defect_rate * avg_severity * 2.0
            
            if defective_count > 0:
                rework_needed = [r for r in defective if r.rework_success is not None]
                rework_failed = [r for r in rework_needed if not r.rework_success]
                if rework_failed:
                    batch_risk_score *= 1.3
            
            risk_level = self._get_risk_level(batch_risk_score)
            
            top_sources = self._identify_batch_risk_sources(batch, records)
            
            summary = self._generate_batch_summary(batch, records, defective, risk_level)
            
            batch_risk = BatchRiskResult(
                product_batch=batch,
                risk_score=round(batch_risk_score, 3),
                risk_level=risk_level,
                total_records=total,
                defective_count=defective_count,
                defect_rate=round(defect_rate * 100, 1),
                top_risk_sources=top_sources,
                summary=summary
            )
            
            batch_risks.append(batch_risk)
        
        batch_risks.sort(key=lambda x: x.risk_score, reverse=True)
        
        return batch_risks

    def _identify_batch_risk_sources(self, batch: str, records: List[InspectionRecord]) -> List[Dict[str, Any]]:
        from collections import defaultdict
        
        defective = [r for r in records if r.is_defective]
        
        if not defective:
            return []
        
        sources = []
        
        eq_counts = defaultdict(int)
        for r in defective:
            eq_counts[r.equipment_id] += 1
        
        for eq, count in eq_counts.items():
            if count >= 2:
                sources.append({
                    "type": "设备",
                    "id": eq,
                    "count": count,
                    "reason": f"该设备在本批次产生 {count} 个缺陷"
                })
        
        mat_counts = defaultdict(int)
        for r in defective:
            mat_counts[r.raw_material_batch] += 1
        
        for mat, count in mat_counts.items():
            if count >= 2:
                sources.append({
                    "type": "原料",
                    "id": mat,
                    "count": count,
                    "reason": f"该原料批次在本批次产生 {count} 个缺陷"
                })
        
        op_counts = defaultdict(int)
        for r in defective:
            op_counts[r.operator] += 1
        
        for op, count in op_counts.items():
            if count >= 2:
                sources.append({
                    "type": "操作员",
                    "id": op,
                    "count": count,
                    "reason": f"该操作员在本批次产生 {count} 个缺陷"
                })
        
        sources.sort(key=lambda x: x["count"], reverse=True)
        
        return sources[:5]

    def _generate_batch_summary(self, batch: str, records: List[InspectionRecord],
                                 defective: List[InspectionRecord], risk_level: str) -> str:
        total = len(records)
        defective_count = len(defective)
        
        if defective_count == 0:
            return f"批次 {batch} 共 {total} 件产品，无缺陷记录，风险等级：{risk_level}。"
        
        defect_rate = defective_count / total * 100
        
        from collections import defaultdict
        defect_types = defaultdict(int)
        for r in defective:
            if r.defect_type:
                defect_types[r.defect_type] += 1
        
        type_str = ""
        if defect_types:
            top_types = sorted(defect_types.items(), key=lambda x: x[1], reverse=True)[:3]
            type_str = f"主要缺陷类型：{', '.join([f'{k}({v}次)' for k, v in top_types])}。"
        
        rework_needed = [r for r in defective if r.rework_success is not None]
        rework_failed = [r for r in rework_needed if not r.rework_success]
        
        rework_str = ""
        if rework_failed:
            rework_str = f"其中 {len(rework_failed)} 件返工失败。"
        
        summary = (f"批次 {batch} 共 {total} 件产品，发现 {defective_count} 个缺陷，"
                   f"缺陷率 {round(defect_rate, 1)}%。{type_str}{rework_str}"
                   f"风险等级：{risk_level}。")
        
        return summary

    def _generate_line_summaries(self) -> List[LineSummary]:
        from collections import defaultdict
        
        line_records = defaultdict(list)
        for record in self.records:
            line_records[record.production_line].append(record)
        
        line_summaries = []
        
        for line, records in line_records.items():
            total = len(records)
            defective = [r for r in records if r.is_defective]
            defective_count = len(defective)
            
            if total == 0:
                continue
                
            defect_rate = defective_count / total
            
            severity_scores = [r.severity_score for r in defective]
            avg_severity = sum(severity_scores) / len(severity_scores) if severity_scores else 0.0
            
            rework_needed = [r for r in defective if r.rework_success is not None]
            rework_failed = [r for r in rework_needed if not r.rework_success]
            rework_failure_rate = len(rework_failed) / len(rework_needed) if rework_needed else 0.0
            
            observations = self._generate_line_observations(line, records, defective, rework_failed)
            
            line_summary = LineSummary(
                production_line=line,
                total_records=total,
                defective_count=defective_count,
                defect_rate=round(defect_rate * 100, 1),
                avg_severity=round(avg_severity, 2),
                rework_failure_rate=round(rework_failure_rate * 100, 1),
                key_observations=observations
            )
            
            line_summaries.append(line_summary)
        
        line_summaries.sort(key=lambda x: x.defect_rate, reverse=True)
        
        return line_summaries

    def _generate_line_observations(self, line: str, records: List[InspectionRecord],
                                      defective: List[InspectionRecord],
                                      rework_failed: List[InspectionRecord]) -> List[str]:
        observations = []
        
        from collections import defaultdict
        
        if defective:
            equipments = defaultdict(int)
            for r in defective:
                equipments[r.equipment_id] += 1
            
            if equipments:
                top_eq = max(equipments.items(), key=lambda x: x[1])
                observations.append(f"缺陷最多的设备：{top_eq[0]} ({top_eq[1]} 个缺陷)")
        
        if rework_failed:
            rework_equipments = defaultdict(int)
            for r in rework_failed:
                rework_equipments[r.equipment_id] += 1
            if rework_equipments:
                top_rework_eq = max(rework_equipments.items(), key=lambda x: x[1])
                observations.append(f"返工失败最多的设备：{top_rework_eq[0]}")
        
        materials = defaultdict(int)
        for r in defective:
            materials[r.raw_material_batch] += 1
        
        if materials:
            mat_items = [(k, v) for k, v in materials.items() if v >= 2]
            if mat_items:
                mat_items.sort(key=lambda x: x[1], reverse=True)
                mat_str = ", ".join([f"{k}({v}次)" for k, v in mat_items[:3]])
                observations.append(f"需关注的原料批次：{mat_str}")
        
        all_equipments = set(r.equipment_id for r in records)
        observations.append(f"生产线包含 {len(all_equipments)} 台设备")
        
        operators = set(r.operator for r in records)
        observations.append(f"涉及 {len(operators)} 名操作员")
        
        return observations

    def _get_risk_level(self, score: float) -> str:
        for level_name, level_info in RISK_LEVELS.items():
            if level_info["min_score"] <= score < level_info["max_score"]:
                return level_name
        return "极高"

    def _generate_overall_summary(self, all_evidences: List[RiskEvidence],
                                   batch_risks: List[BatchRiskResult],
                                   line_summaries: List[LineSummary]) -> str:
        total_records = len(self.records)
        defective = [r for r in self.records if r.is_defective]
        defective_count = len(defective)
        
        if total_records == 0:
            return "无数据可供分析。"
        
        overall_defect_rate = defective_count / total_records * 100
        
        high_risk_batches = [b for b in batch_risks if b.risk_level in ["高", "极高"]]
        high_risk_count = len(high_risk_batches)
        
        high_risk_lines = [l for l in line_summaries if l.defect_rate >= 10]
        
        rework_needed = [r for r in defective if r.rework_success is not None]
        rework_failed = [r for r in rework_needed if not r.rework_success]
        rework_failure_rate = len(rework_failed) / len(rework_needed) * 100 if rework_needed else 0
        
        summary_parts = []
        summary_parts.append(f"共分析 {total_records} 条质检记录，发现缺陷 {defective_count} 个，整体缺陷率 {round(overall_defect_rate, 1)}%。")
        
        if high_risk_count > 0:
            summary_parts.append(f"发现 {high_risk_count} 个高/极高风险批次，建议优先处理。")
        
        if high_risk_lines:
            summary_parts.append(f"缺陷率较高的生产线：{', '.join([l.production_line for l in high_risk_lines])}。")
        
        if rework_failure_rate > 20:
            summary_parts.append(f"返工失败率为 {round(rework_failure_rate, 1)}%，需要关注返工流程。")
        
        if all_evidences:
            top_source = self._rank_suspicious_sources(all_evidences)
            if top_source:
                top = top_source[0]
                summary_parts.append(f"最可疑风险来源：{top['source_type']} {top['source_id']}。")
        
        return " ".join(summary_parts)
