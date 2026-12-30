import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from loss import DAMAGE_CURVE, insured_payout  # noqa: E402


def test_build_guide_example():
    gross = pd.Series([100_000 * 0.10])
    assert insured_payout(gross, 2_000, 6_000).iloc[0] == 6_000


def test_below_deductible_pays_nothing():
    assert insured_payout(pd.Series([1_500.0]), 2_000, 6_000).iloc[0] == 0


def test_higher_deductible_never_pays_more():
    gross = pd.Series([0.0, 5_000, 50_000, 500_000])
    low = insured_payout(gross, 1_000, 400_000)
    high = insured_payout(gross, 10_000, 400_000)
    assert (high <= low).all()


def test_damage_fractions_valid():
    fractions = DAMAGE_CURVE["damage_fraction"]
    assert fractions.between(0, 1).all()
    assert fractions.is_monotonic_increasing
