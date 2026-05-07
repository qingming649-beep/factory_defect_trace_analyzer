import sys
import os
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent))

from utils.data_loader import DataLoader
from engine.risk_engine import RiskAssessmentEngine
from utils.report_generator import ReportGenerator
from tests.test_data_generator import TestDataGenerator


def run_analysis_from_csv(csv_path: str, output_dir: Optional[str] = None):
    print(f"正在从 CSV 文件加载数据: {csv_path}")
    records = DataLoader.from_csv(csv_path)
    
    print(f"共加载 {len(records)} 条质检记录")
    
    print("\n正在执行风险分析...")
    engine = RiskAssessmentEngine(records)
    result = engine.run_all_analyses()
    
    print("\n" + "=" * 60)
    print("分析结果:")
    print("=" * 60)
    
    ReportGenerator.print_report(result)
    
    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        text_report_path = output_path / "analysis_report.txt"
        json_report_path = output_path / "analysis_report.json"
        
        ReportGenerator.save_text_report(result, str(text_report_path))
        ReportGenerator.save_json_report(result, str(json_report_path))
        
        print(f"\n报告已保存到:")
        print(f"  - 文本报告: {text_report_path}")
        print(f"  - JSON报告: {json_report_path}")
    
    return result


def run_test_scenario(scenario_num: int = 1, output_dir: Optional[str] = None):
    print(f"正在生成测试场景 {scenario_num} 数据...")
    
    if scenario_num == 1:
        raw_data = TestDataGenerator.generate_scenario_1()
        scenario_desc = "场景1: 设备 E05 和操作员李四组合问题, 同时原料 M003 存在跨生产线缺陷"
    elif scenario_num == 2:
        raw_data = TestDataGenerator.generate_scenario_2()
        scenario_desc = "场景2: 原料 RM_BAD 跨两条生产线出现高缺陷率问题"
    else:
        raise ValueError(f"不支持的场景编号: {scenario_num}")
    
    print(scenario_desc)
    print(f"生成 {len(raw_data)} 条测试记录")
    
    records = DataLoader.from_list(raw_data)
    
    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        csv_path = output_path / f"test_data_scenario_{scenario_num}.csv"
        DataLoader.to_csv(records, str(csv_path))
        print(f"测试数据已保存到: {csv_path}")
    
    print("\n正在执行风险分析...")
    engine = RiskAssessmentEngine(records)
    result = engine.run_all_analyses()
    
    print("\n" + "=" * 60)
    print(f"测试场景 {scenario_num} 分析结果")
    print(scenario_desc)
    print("=" * 60)
    
    ReportGenerator.print_report(result)
    
    if output_dir:
        text_report_path = output_path / f"report_scenario_{scenario_num}.txt"
        json_report_path = output_path / f"report_scenario_{scenario_num}.json"
        
        ReportGenerator.save_text_report(result, str(text_report_path))
        ReportGenerator.save_json_report(result, str(json_report_path))
        
        print(f"\n报告已保存到:")
        print(f"  - 文本报告: {text_report_path}")
        print(f"  - JSON报告: {json_report_path}")
    
    return result


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="工厂产品缺陷追溯分析工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python main.py --csv data/records.csv --output reports/
  python main.py --test 1 --output test_output/
  python main.py --test 2
        """
    )
    
    parser.add_argument(
        "--csv", "-c",
        type=str,
        help="CSV 数据文件路径"
    )
    
    parser.add_argument(
        "--test", "-t",
        type=int,
        choices=[1, 2],
        help="运行测试场景 (1 或 2)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="输出目录路径 (可选)"
    )
    
    args = parser.parse_args()
    
    if args.test:
        run_test_scenario(args.test, args.output)
    elif args.csv:
        run_analysis_from_csv(args.csv, args.output)
    else:
        print("=" * 60)
        print("工厂产品缺陷追溯分析工具")
        print("=" * 60)
        print("\n未指定输入模式，将运行测试场景 1 作为演示...")
        print("\n使用 --help 查看完整帮助信息")
        print("=" * 60 + "\n")
        
        run_test_scenario(1, args.output)


if __name__ == "__main__":
    main()
