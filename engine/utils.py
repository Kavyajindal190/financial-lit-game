from __future__ import annotations
from typing import Dict

def clamp(v: int, lo: int = 0, hi: int = 100) -> int:
    return max(lo, min(hi, v))

def apply_deltas(scores: Dict[str, int], deltas: Dict[str, int]) -> Dict[str, int]:
    out = {}
    for k in ["wealth", "risk", "literacy"]:
        out[k] = clamp(scores.get(k, 50) + deltas.get(k, 0))
    return out
