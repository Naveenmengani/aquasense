from dataclasses import dataclass, asdict
import math

@dataclass(frozen=True)
class Feature:
    key: str
    label: str
    unit: str
    low: float
    high: float
    default: float

# Input bounds are application validation limits, not safety standards.
FEATURES = [
    Feature("ph", "pH", "", 0, 14, 7),
    Feature("Hardness", "Hardness", "mg/L", 0, 1000, 200),
    Feature("Solids", "Total dissolved solids", "mg/L", 0, 100000, 20000),
    Feature("Chloramines", "Chloramines", "mg/L", 0, 30, 7),
    Feature("Sulfate", "Sulfate", "mg/L", 0, 1000, 330),
    Feature("Conductivity", "Conductivity", "µS/cm", 0, 2000, 425),
    Feature("Organic_carbon", "Organic carbon", "mg/L", 0, 100, 14),
    Feature("Trihalomethanes", "Trihalomethanes", "µg/L", 0, 500, 66),
    Feature("Turbidity", "Turbidity", "NTU", 0, 100, 4),
]
KEYS = [f.key for f in FEATURES]

def validate_sample(values):
    if not isinstance(values, dict) or set(values) != set(KEYS):
        raise ValueError("Provide exactly the nine named measurements.")
    result = {}
    for f in FEATURES:
        try:
            value = float(values[f.key])
        except (ValueError, TypeError):
            raise ValueError(f"{f.label} must be numeric.") from None
        if not math.isfinite(value) or not f.low <= value <= f.high:
            raise ValueError(f"{f.label} must be between {f.low} and {f.high}.")
        result[f.key] = value
    return result

def feature_metadata():
    return [asdict(f) for f in FEATURES]
