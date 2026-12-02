import math

import pytest

from app.services import metrics as m


class TestGrowthRate:
    def test_positive_growth(self):
        assert m.growth_rate(100, 125) == 25.0

    def test_decline(self):
        assert m.growth_rate(200, 150) == -25.0

    def test_loss_to_profit_is_positive(self):
        # (50 - -100) / |-100| = 150%
        assert m.growth_rate(-100, 50) == 150.0

    @pytest.mark.parametrize("begin,end", [(0, 10), (None, 10), (10, None), (math.nan, 5), ("10", 20)])
    def test_bad_inputs_return_none(self, begin, end):
        assert m.growth_rate(begin, end) is None


class TestPE:
    def test_basic(self):
        assert m.pe_ratio(100, 4) == 25.0

    @pytest.mark.parametrize("eps", [0, -2, None])
    def test_no_or_negative_earnings(self, eps):
        assert m.pe_ratio(100, eps) is None


class TestLynch:
    def test_peg_below_one_when_growth_beats_pe(self):
        assert m.peg_ratio(15, 30) == 0.5
        assert m.growth_to_pe(15, 30) == 2.0
        assert m.passes_lynch(15, 30) is True

    def test_fails_when_pe_beats_growth(self):
        assert m.peg_ratio(40, 20) == 2.0
        assert m.passes_lynch(40, 20) is False

    def test_negative_growth_has_no_peg(self):
        assert m.peg_ratio(20, -10) is None
        assert m.passes_lynch(20, -10) is False

    def test_missing_pe(self):
        assert m.passes_lynch(None, 20) is None
        assert m.growth_to_pe(None, 20) is None


def test_build_metrics_bundle():
    result = m.build_metrics(pe=20.0, beginning_ni=100.0, ending_ni=130.0)
    assert result == {
        "pe_ratio": 20.0,
        "growth_rate": 30.0,
        "peg_ratio": 0.67,
        "growth_to_pe": 1.5,
        "lynch_pass": True,
        "net_income_beginning": 100.0,
        "net_income_ending": 130.0,
    }
