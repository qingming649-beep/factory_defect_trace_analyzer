from typing import List, Dict, Any
from datetime import datetime, timedelta
import random

SEED_SCENARIO_1 = 42
SEED_SCENARIO_2 = 12345


class TestDataGenerator:
    DEFECT_TYPES = [
        "表面划痕", "尺寸偏差", "色泽不均", "装配不良", "焊接缺陷",
        "裂纹", "气泡", "变形", "杂质", "密封不严"
    ]
    
    SEVERITIES = ["轻微", "一般", "严重", "致命"]
    
    @classmethod
    def generate_scenario_1(cls) -> List[Dict[str, Any]]:
        random.seed(SEED_SCENARIO_1)
        records = []
        
        base_date = datetime(2026, 5, 1, 8, 0)
        
        equipment_5_higher_rate = True
        raw_material_M003_issue = True
        
        products = ["P001", "P002", "P003"]
        lines = ["L01", "L02", "L03"]
        equipments = ["E01", "E02", "E03", "E04", "E05", "E06"]
        operators = ["张三", "李四", "王五", "赵六", "钱七"]
        raw_materials = ["M001", "M002", "M003", "M004"]
        
        idx = 0
        for product_batch in products:
            for day in range(5):
                for hour in range(3):
                    for _ in range(3):
                        line = random.choice(lines)
                        
                        if line == "L01":
                            equip_choices = ["E01", "E02", "E05"]
                        elif line == "L02":
                            equip_choices = ["E03", "E04", "E05"]
                        else:
                            equip_choices = ["E05", "E06"]
                            
                        equipment = random.choice(equip_choices)
                        operator = random.choice(operators)
                        
                        if raw_material_M003_issue and random.random() < 0.25:
                            raw_material = "M003"
                        else:
                            raw_material = random.choice(raw_materials)
                        
                        inspection_time = base_date + timedelta(days=day, hours=hour)
                        
                        is_defective = False
                        defect_type = None
                        defect_severity = "轻微"
                        rework_success = None
                        
                        defect_probability = 0.08
                        
                        if equipment == "E05" and equipment_5_higher_rate:
                            defect_probability += 0.18
                            
                        if raw_material == "M003" and raw_material_M003_issue:
                            defect_probability += 0.12
                            
                        if equipment == "E05" and operator == "李四":
                            defect_probability += 0.10
                            
                        if random.random() < defect_probability:
                            is_defective = True
                            defect_type = random.choice(cls.DEFECT_TYPES)
                            
                            if equipment == "E05":
                                severity_weights = [0.3, 0.4, 0.2, 0.1]
                            else:
                                severity_weights = [0.5, 0.3, 0.15, 0.05]
                                
                            defect_severity = random.choices(
                                cls.SEVERITIES, 
                                weights=severity_weights,
                                k=1
                            )[0]
                            
                            if defect_type in ["焊接缺陷", "裂纹", "密封不严"]:
                                rework_success = random.random() < 0.6
                            else:
                                rework_success = random.random() < 0.85
                        
                        record = {
                            "product_batch": product_batch,
                            "production_line": line,
                            "equipment_id": equipment,
                            "operator": operator,
                            "raw_material_batch": raw_material,
                            "inspection_time": inspection_time.isoformat(),
                            "defect_type": defect_type,
                            "defect_severity": defect_severity,
                            "rework_success": rework_success,
                            "production_quantity": 1
                        }
                        
                        records.append(record)
                        idx += 1
        
        return records

    @classmethod
    def generate_scenario_2(cls) -> List[Dict[str, Any]]:
        random.seed(SEED_SCENARIO_2)
        records = []
        base_date = datetime(2026, 5, 3, 9, 0)
        
        products = ["BATCH_A", "BATCH_B", "BATCH_C"]
        lines = ["LINE_1", "LINE_2"]
        equipments = {
            "LINE_1": ["M1_01", "M1_02"],
            "LINE_2": ["M2_01", "M2_02"]
        }
        operators = {
            "LINE_1": ["王师傅", "李师傅"],
            "LINE_2": ["张师傅", "刘师傅"]
        }
        raw_materials = ["RM_001", "RM_002", "RM_003", "RM_BAD"]
        
        bad_material_records = 0
        for product_batch in products:
            for day in range(4):
                for hour in range(4):
                    for _ in range(2):
                        line = random.choice(lines)
                        equipment = random.choice(equipments[line])
                        operator = random.choice(operators[line])
                        
                        if bad_material_records < 30 and random.random() < 0.3:
                            raw_material = "RM_BAD"
                            bad_material_records += 1
                        else:
                            raw_material = random.choice(raw_materials[:3])
                        
                        inspection_time = base_date + timedelta(days=day, hours=hour)
                        
                        is_defective = False
                        defect_type = None
                        defect_severity = "轻微"
                        rework_success = None
                        
                        defect_prob = 0.05
                        
                        if raw_material == "RM_BAD":
                            defect_prob = 0.40
                        
                        if random.random() < defect_prob:
                            is_defective = True
                            defect_type = random.choice(cls.DEFECT_TYPES)
                            
                            if raw_material == "RM_BAD":
                                defect_severity = random.choice(["一般", "严重"])
                            else:
                                defect_severity = random.choice(cls.SEVERITIES[:2])
                            
                            if defect_type in ["焊接缺陷", "裂纹"]:
                                rework_success = random.random() < 0.5
                            else:
                                rework_success = random.random() < 0.9
                        
                        record = {
                            "product_batch": product_batch,
                            "production_line": line,
                            "equipment_id": equipment,
                            "operator": operator,
                            "raw_material_batch": raw_material,
                            "inspection_time": inspection_time.strftime("%Y-%m-%d %H:%M:%S"),
                            "defect_type": defect_type,
                            "defect_severity": defect_severity,
                            "rework_success": rework_success,
                            "production_quantity": 1
                        }
                        
                        records.append(record)
        
        return records
