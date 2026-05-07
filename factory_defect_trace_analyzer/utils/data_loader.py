import csv
from typing import List, Any, Dict
from pathlib import Path
from models.inspection_record import InspectionRecord


class DataLoader:
    @classmethod
    def from_csv(cls, filepath: str, encoding: str = 'utf-8') -> List[InspectionRecord]:
        filepath = Path(filepath)
        if not filepath.exists():
            raise FileNotFoundError(f"文件不存在: {filepath}")

        records = []
        with open(filepath, 'r', encoding=encoding) as f:
            reader = csv.DictReader(f)
            for row in reader:
                record = cls._parse_row(row)
                records.append(record)

        return records

    @classmethod
    def from_json(cls, filepath: str) -> List[InspectionRecord]:
        import json
        filepath = Path(filepath)
        if not filepath.exists():
            raise FileNotFoundError(f"文件不存在: {filepath}")

        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

        records = []
        for item in data:
            record = InspectionRecord.from_dict(item)
            records.append(record)

        return records

    @classmethod
    def from_list(cls, data: List[Dict[str, Any]]) -> List[InspectionRecord]:
        records = []
        for item in data:
            record = InspectionRecord.from_dict(item)
            records.append(record)
        return records

    @classmethod
    def _parse_row(cls, row: Dict[str, str]) -> InspectionRecord:
        data = {
            'product_batch': row.get('产品批次', row.get('product_batch', '')),
            'production_line': row.get('生产线', row.get('production_line', '')),
            'equipment_id': row.get('设备编号', row.get('equipment_id', '')),
            'operator': row.get('操作员', row.get('operator', '')),
            'raw_material_batch': row.get('原料批次', row.get('raw_material_batch', '')),
            'inspection_time': row.get('检测时间', row.get('inspection_time', '')),
            'defect_type': row.get('缺陷类型', row.get('defect_type', '')) or None,
            'defect_severity': row.get('缺陷严重程度', row.get('defect_severity', '轻微')),
            'rework_success': cls._parse_bool(row.get('是否返工成功', row.get('rework_success'))),
            'production_quantity': int(row.get('产量', row.get('production_quantity', 1)))
        }
        
        if data['defect_type'] is None:
            data['rework_success'] = None

        return InspectionRecord.from_dict(data)

    @staticmethod
    def _parse_bool(value) -> bool:
        if value is None or value == '':
            return None
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            value_lower = value.lower().strip()
            if value_lower in ['是', 'true', '1', 'yes']:
                return True
            elif value_lower in ['否', 'false', '0', 'no']:
                return False
        try:
            return bool(int(value))
        except (ValueError, TypeError):
            return None

    @classmethod
    def to_csv(cls, records: List[InspectionRecord], filepath: str, encoding: str = 'utf-8'):
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = [
            '产品批次', '生产线', '设备编号', '操作员', '原料批次',
            '检测时间', '缺陷类型', '缺陷严重程度', '是否返工成功', '产量'
        ]

        with open(filepath, 'w', encoding=encoding, newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for record in records:
                row = {
                    '产品批次': record.product_batch,
                    '生产线': record.production_line,
                    '设备编号': record.equipment_id,
                    '操作员': record.operator,
                    '原料批次': record.raw_material_batch,
                    '检测时间': record.inspection_time.strftime("%Y-%m-%d %H:%M:%S"),
                    '缺陷类型': record.defect_type or '',
                    '缺陷严重程度': record.defect_severity.value,
                    '是否返工成功': cls._bool_to_str(record.rework_success),
                    '产量': record.production_quantity
                }
                writer.writerow(row)

    @staticmethod
    def _bool_to_str(value) -> str:
        if value is None:
            return ''
        return '是' if value else '否'
