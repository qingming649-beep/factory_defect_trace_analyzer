SEVERITY_WEIGHTS = {
    "轻微": 1.0,
    "一般": 2.0,
    "严重": 4.0,
    "致命": 8.0
}

RISK_LEVELS = {
    "低": {"min_score": 0, "max_score": 1.5, "color": "green"},
    "中": {"min_score": 1.5, "max_score": 3.0, "color": "yellow"},
    "高": {"min_score": 3.0, "max_score": 5.0, "color": "orange"},
    "极高": {"min_score": 5.0, "max_score": float("inf"), "color": "red"}
}

MINIMUM_SAMPLES_FOR_ANALYSIS = 3

REWORK_FAILURE_PENALTY = 2.5

CROSS_LINE_CONSISTENCY_BONUS = 0.3
