"""Pure metric calculations (no network, no I/O) so they are easy to unit test.

Peter Lynch rule of thumb: a fairly priced growth stock has a P/E roughly equal
to its earnings growth rate. He looked for companies whose growth rate is
HIGHER than their P/E, i.e. PEG (P/E / growth) < 1, or equivalently
growth / P/E > 1.
"""
from __future__ import annotations

import math
from typing import Optional


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def growth_rate(beginning: Optional[float], ending: Optional[float]) -> Optional[float]:
    """1-year growth rate in percent.

    Growth Rate = [(Ending Value - Beginning Value) / Beginning Value] * 100

    We divide by abs(beginning) so that going from a loss to a smaller loss
    (or to a profit) shows as positive growth instead of a flipped sign.
    Returns None when the inputs are missing or the beginning value is 0.
    """
    if not _is_number(beginning) or not _is_number(ending) or beginning == 0:
        return None
    return round((ending - beginning) / abs(beginning) * 100, 2)


def pe_ratio(price: Optional[float], eps: Optional[float]) -> Optional[float]:
    """Price / earnings per share. Returns None when EPS is missing, zero or negative."""
    if not _is_number(price) or not _is_number(eps) or eps <= 0:
        return None
    return round(price / eps, 2)


def peg_ratio(pe: Optional[float], growth: Optional[float]) -> Optional[float]:
    """PEG = P/E / growth rate. Lynch wants this BELOW 1."""
    if not _is_number(pe) or not _is_number(growth) or growth <= 0 or pe <= 0:
        return None
    return round(pe / growth, 2)


def growth_to_pe(pe: Optional[float], growth: Optional[float]) -> Optional[float]:
    """Growth / P/E (the inverse of PEG). Lynch wants this ABOVE 1."""
    if not _is_number(pe) or not _is_number(growth) or pe <= 0:
        return None
    return round(growth / pe, 2)


def passes_lynch(pe: Optional[float], growth: Optional[float]) -> Optional[bool]:
    """True when growth rate > P/E (the Lynch target). None if we can't tell."""
    if not _is_number(pe) or not _is_number(growth) or pe <= 0:
        return None
    return growth > pe


def build_metrics(pe: Optional[float], beginning_ni: Optional[float], ending_ni: Optional[float]) -> dict:
    """Bundle every metric the UI shows for one stock."""
    growth = growth_rate(beginning_ni, ending_ni)
    return {
        "pe_ratio": round(pe, 2) if _is_number(pe) else None,
        "growth_rate": growth,
        "peg_ratio": peg_ratio(pe, growth),
        "growth_to_pe": growth_to_pe(pe, growth),
        "lynch_pass": passes_lynch(pe, growth),
        "net_income_beginning": beginning_ni if _is_number(beginning_ni) else None,
        "net_income_ending": ending_ni if _is_number(ending_ni) else None,
    }
