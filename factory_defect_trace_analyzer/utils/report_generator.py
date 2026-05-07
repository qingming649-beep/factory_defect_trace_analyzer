from pathlib import Path
from typing import List, Dict, Any
import json

from engine.risk_engine import AnalysisResult


class ReportGenerator:
    @staticmethod
    def generate_text_report(result: AnalysisResult) -> str:
        lines = []
        
        lines.append("=" * 80)
        lines.append("工厂产品缺陷追溯分析报告")
        lines.append("=" * 80)
        lines.append("")
        
        lines.append("一、总体概述")
        lines.append("-" * 40)
        lines.append(result.overall_summary)
        lines.append("")
        
        lines.append("二、可疑来源排名 (按风险评分)")
        lines.append("-" * 40)
        
        if result.suspicious_sources_ranked:
            for idx, source in enumerate(result.suspicious_sources_ranked[:10], 1):
                lines.append(f"\n排名 {idx}: {source['source_type']} - {source['source_id']}")
                lines.append(f"  风险评分: {source['weighted_score']} (原始: {source['risk_score']})")
                lines.append(f"  缺陷率: {source['defect_rate']}%, 严重程度: {source['severity_score']}")
                lines.append(f"  返工失败率: {source['rework_failure_rate']}%")
                lines.append(f"  分析样本: {source['total_records']} 条记录, 缺陷 {source['defective_count']} 条")
                lines.append("  证据说明:")
                for detail in source['evidence_details']:
                    lines.append(f"    - {detail}")
        else:
            lines.append("  未发现明显风险来源")
        lines.append("")
        
        lines.append("三、批次风险等级")
        lines.append("-" * 40)
        
        for batch in result.batch_risks:
            risk_display = f"[{batch.risk_level}]"
            lines.append(f"\n批次: {batch.product_batch} - 风险等级 {risk_display} (评分: {batch.risk_score})")
            lines.append(f"  总记录数: {batch.total_records}, 缺陷数: {batch.defective_count}, 缺陷率: {batch.defect_rate}%")
            lines.append(f"  摘要: {batch.summary}")
            if batch.top_risk_sources:
                lines.append("  本批次可疑风险来源:")
                for src in batch.top_risk_sources:
                    lines.append(f"    - {src['type']} {src['id']}: {src['reason']}")
        lines.append("")
        
        lines.append("四、生产线汇总")
        lines.append("-" * 40)
        
        for line in result.line_summaries:
            lines.append(f"\n生产线: {line.production_line}")
            lines.append(f"  总记录数: {line.total_records}, 缺陷数: {line.defective_count}")
            lines.append(f"  缺陷率: {line.defect_rate}%, 平均严重程度: {line.avg_severity}")
            lines.append(f"  返工失败率: {line.rework_failure_rate}%")
            lines.append("  关键观察:")
            for obs in line.key_observations:
                lines.append(f"    - {obs}")
        lines.append("")
        
        lines.append("=" * 80)
        lines.append("报告结束")
        lines.append("=" * 80)
        
        return "\n".join(lines)

    @staticmethod
    def generate_json_report(result: AnalysisResult) -> Dict[str, Any]:
        return {
            "overall_summary": result.overall_summary,
            "suspicious_sources_ranked": result.suspicious_sources_ranked,
            "batch_risks": [
                {
                    "product_batch": batch.product_batch,
                    "risk_score": batch.risk_score,
                    "risk_level": batch.risk_level,
                    "total_records": batch.total_records,
                    "defective_count": batch.defective_count,
                    "defect_rate": batch.defect_rate,
                    "top_risk_sources": batch.top_risk_sources,
                    "summary": batch.summary
                }
                for batch in result.batch_risks
            ],
            "line_summaries": [
                {
                    "production_line": line.production_line,
                    "total_records": line.total_records,
                    "defective_count": line.defective_count,
                    "defect_rate": line.defect_rate,
                    "avg_severity": line.avg_severity,
                    "rework_failure_rate": line.rework_failure_rate,
                    "key_observations": line.key_observations
                }
                for line in result.line_summaries
            ]
        }

    @classmethod
    def save_text_report(cls, result: AnalysisResult, filepath: str):
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        report = cls.generate_text_report(result)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)

    @classmethod
    def save_json_report(cls, result: AnalysisResult, filepath: str):
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        report = cls.generate_json_report(result)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    @classmethod
    def print_report(cls, result: AnalysisResult):
        report = cls.generate_text_report(result)
        print(report)
