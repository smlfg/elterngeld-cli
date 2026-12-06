from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal


def auf_cent(wert: float) -> float:
    return float(Decimal(str(wert)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def auf_promille(wert: float) -> float:
    return float(Decimal(str(wert)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


def abrunden_auf_cent(wert: float) -> float:
    return math.floor(wert * 100) / 100
