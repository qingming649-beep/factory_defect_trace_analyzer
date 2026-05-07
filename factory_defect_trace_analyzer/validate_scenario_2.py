import sys
from pathlib import Path
from typing import List, Dict

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.test_data_generator import TestDataGenerator
from utils.data_loader import DataLoader
from engine.risk_engine import RiskAssessmentEngine


class ValidationResult:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.info = []
    
    def add_pass(self, message: str):
        self.passed.append(f"[PASS] {message}")
    
    def add_fail(self, message: str):
        self.failed.append(f"[FAIL] {message}")
    
    def add_info(self, message: str):
        self.info.append(f"[INFO] {message}")
    
    def print_summary(self):
        print("=" * 60)
        print("验证结果汇总")
        print("=" * 60)
        
        for msg in self.info:
            print(msg)
        
        if self.passed:
            print("\n通过的验证:")
            for msg in self.passed:
                print(f"  {msg}")
        
        if self.failed:
            print("\n失败的验证:")
            for msg in self.failed:
                print(f"  {msg}")
        
        print("-" * 60)
        print(f"总计: {len(self.passed)} 通过, {len(self.failed)} 失败")
        print("=" * 60)
        
        return len(self.failed) == 0


def validate_scenario_2_raw_material_priority():
    result = ValidationResult()
    
    result.add_info("正在加载场景2数据...")
    raw_data = TestDataGenerator.generate_scenario_2()
    records = DataLoader.from_list(raw_data)
    result.add_info(f"共加载 {len(records)} 条记录")
    
    rm_bad_records = [r for r in records if r.raw_material_batch == "RM_BAD"]
    lines_rm_bad = set(r.production_line for r in rm_bad_records)
    
    result.add_info(f"原料 RM_BAD 涉及 {len(lines_rm_bad)} 条生产线: {', '.join(sorted(lines_rm_bad))}")
    
    if len(lines_rm_bad) >= 2:
        result.add_pass("原料 RM_BAD 确实跨多条生产线使用")
    else:
        result.add_fail("原料 RM_BAD 未跨多条生产线，测试场景不符合预期")
    
    result.add_info("\n正在执行风险分析...")
    engine = RiskAssessmentEngine(records)
    analysis_result = engine.run_all_analyses()
    
    ranked = analysis_result.suspicious_sources_ranked
    result.add_info(f"\n共识别出 {len(ranked)} 个可疑风险来源")
    
    for idx, src in enumerate(ranked[:10], 1):
        result.add_info(f"  排名 {idx}: {src['source_type']} - {src['source_id']} (评分: {src['weighted_score']})")
    
    result.add_info("\n" + "-" * 50)
    result.add_info("验证核心逻辑: 当同一原料跨生产线出现缺陷时")
    result.add_info("  原料类型的风险应该优先于:")
    result.add_info("    - 设备 (Equipment)")
    result.add_info("    - 操作员 (Operator)")
    result.add_info("    - 设备-操作员组合 (Equipment-Operator)")
    result.add_info("  注意: 返工失败风险属于缺陷类型专项分析，优先级独立")
    result.add_info("-" * 50 + "\n")
    
    rm_bad_position = None
    first_equipment_position = None
    first_operator_position = None
    first_comb_position = None
    
    for idx, src in enumerate(ranked):
        if src['source_type'] == "原料批次" and src['source_id'] == "RM_BAD":
            rm_bad_position = idx
            result.add_info(f"目标原料 RM_BAD 位于排名 {idx + 1}")
            
            for evidence in src['evidence_details']:
                if "跨生产线" in evidence or "不同生产线均出现缺陷" in evidence:
                    result.add_info(f"  证据包含跨生产线标记: {evidence}")
                    break
        
        if src['source_type'] == "设备" and first_equipment_position is None:
            first_equipment_position = idx
            result.add_info(f"首个纯设备风险 {src['source_id']} 位于排名 {idx + 1}")
        
        if src['source_type'] == "操作员" and first_operator_position is None:
            first_operator_position = idx
            result.add_info(f"首个纯操作员风险 {src['source_id']} 位于排名 {idx + 1}")
        
        if src['source_type'] == "设备-操作员组合" and first_comb_position is None:
            first_comb_position = idx
            result.add_info(f"首个设备-操作员组合风险位于排名 {idx + 1}")
    
    print()
    
    if rm_bad_position is not None:
        if first_equipment_position is not None:
            if rm_bad_position < first_equipment_position:
                result.add_pass(f"原料 RM_BAD (排名 {rm_bad_position + 1}) 优先于纯设备风险 (排名 {first_equipment_position + 1})")
            else:
                result.add_fail(f"原料 RM_BAD (排名 {rm_bad_position + 1}) 没有优先于纯设备风险 (排名 {first_equipment_position + 1})")
        
        if first_operator_position is not None:
            if rm_bad_position < first_operator_position:
                result.add_pass(f"原料 RM_BAD (排名 {rm_bad_position + 1}) 优先于纯操作员风险 (排名 {first_operator_position + 1})")
            else:
                result.add_fail(f"原料 RM_BAD (排名 {rm_bad_position + 1}) 没有优先于纯操作员风险 (排名 {first_operator_position + 1})")
        
        if first_comb_position is not None:
            if rm_bad_position < first_comb_position:
                result.add_pass(f"原料 RM_BAD (排名 {rm_bad_position + 1}) 优先于设备-操作员组合风险 (排名 {first_comb_position + 1})")
            else:
                result.add_fail(f"原料 RM_BAD (排名 {rm_bad_position + 1}) 没有优先于设备-操作员组合风险 (排名 {first_comb_position + 1})")
    else:
        result.add_fail("未在风险排名中找到目标原料 RM_BAD")
    
    result.add_info("\n" + "=" * 60)
    result.add_info("权重配置说明 (越高越优先):")
    result.add_info("  原料批次: 1.8x (最高，因为跨生产线问题系统性风险最大)")
    result.add_info("  设备-操作员组合: 1.5x")
    result.add_info("  返工失败风险: 1.4x")
    result.add_info("  设备: 1.3x")
    result.add_info("  生产线: 1.1x")
    result.add_info("  操作员: 1.0x")
    
    return result.print_summary()


if __name__ == "__main__":
    success = validate_scenario_2_raw_material_priority()
    sys.exit(0 if success else 1)
