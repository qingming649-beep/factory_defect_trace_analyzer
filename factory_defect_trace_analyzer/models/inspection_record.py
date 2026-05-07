from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum


class DefectSeverity(Enum):
    MINOR = "轻微"
    MODERATE = "一般"
    SEVERE = "严重"
    CRITICAL = "致命"


@dataclass
class InspectionRecord:
    product_batch: str
    production_line: str
    equipment_id: str
    operator: str
    raw_material_batch: str
    inspection_time: datetime
    defect_type: Optional[str]
    defect_severity: DefectSeverity
    rework_success: Optional[bool]
    production_quantity: int

    @property
    def is_defective(self) -> bool:
        return self.defect_type is not None

    @property
    def severity_score(self) -> float:
        if not self.is_defective:
            return 0.0
        from config.risk_weights import SEVERITY_WEIGHTS
        return SEVERITY_WEIGHTS.get(self.defect_severity.value, 1.0)

    @classmethod
    def from_dict(cls, data: dict) -> 'InspectionRecord':
        if isinstance(data['inspection_time'], str):
            try:
                inspection_time = datetime.fromisoformat(data['inspection_time'])
            except ValueError:
                inspection_time = datetime.strptime(data['inspection_time'], "%Y-%m-%d %H:%M:%S")
        else:
            inspection_time = data['inspection_time']

        defect_severity = DefectSeverity(data.get('defect_severity', "轻微"))
        defect_type = data.get('defect_type')
        rework_success = data.get('rework_success')

        return cls(
            product_batch=data['product_batch'],
            production_line=data['production_line'],
            equipment_id=data['equipment_id'],
            operator=data['operator'],
            raw_material_batch=data['raw_material_batch'],
            inspection_time=inspection_time,
            defect_type=defect_type,
            defect_severity=defect_severity,
            rework_success=rework_success if defect_type is not None else None,
            production_quantity=data.get('production_quantity', 1)
        )

    def to_dict(self) -> dict:
        return {
            'product_batch': self.product_batch,
            'production_line': self.production_line,
            'equipment_id': self.equipment_id,
            'operator': self.operator,
            'raw_material_batch': self.raw_material_batch,
            'inspection_time': self.inspection_time.isoformat(),
            'defect_type': self.defect_type,
            'defect_severity': self.defect_severity.value,
            'rework_success': self.rework_success,
            'production_quantity': self.production_quantity
        }
