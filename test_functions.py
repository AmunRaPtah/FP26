"""Tests for functions.py. Each test compares a result with a number
worked out by hand, so a mistake in a formula shows up immediately.

Run with:   python test_functions.py      (prints "all tests passed")
       or:  pytest test_functions.py      (if pytest is installed)

WHY plain `assert` and no test package: nothing to install, and pytest
also understands these functions because their names start with "test_".

Code drafted with Claude Opus 5.5 (Anthropic), reviewed by AmunRaPtah.
"""

import math

import pandas as pd

from functions import add_ror_columns, reporting_odds_ratio, two_by_two


def test_two_by_two():
    # 1,000 reports in total, 50 with pancreatitis.
    # The drug has 100 reports, 10 of them with pancreatitis.
    a, b, c, d = two_by_two(drug_reports=100, drug_event=10,
                            all_reports=1000, all_event=50)
    assert (a, b, c, d) == (10, 90, 40, 860)
    # The four cells must add up to every report.
    assert a + b + c + d == 1000


def test_ror_by_hand():
    # By hand: (10/90) / (40/860) = 0.1111 / 0.04651 = 2.3889
    ror, lower, upper = reporting_odds_ratio(10, 90, 40, 860)
    assert math.isclose(ror, 2.3889, rel_tol=1e-4)
    # The interval must contain the ROR.
    assert lower < ror < upper


def test_no_difference_gives_one():
    # Same proportion (10%) with the drug and without: ROR must be exactly 1.
    ror, lower, upper = reporting_odds_ratio(10, 90, 100, 900)
    assert math.isclose(ror, 1)


def test_zero_cell_is_refused():
    # Defensive code check: a zero count must raise an error.
    try:
        reporting_odds_ratio(0, 90, 40, 860)
    except ValueError:
        return               # the error we expect: test passed
    raise AssertionError("a zero cell should raise ValueError")


def test_table_matches_single_calculation():
    # The vectorised table must give the same ROR as one call by hand.
    counts = pd.DataFrame({
        "drug": ["x", "all_faers"],
        "drug_class": ["test", "all"],
        "reports": [100, 1000],
        "pancreatitis": [10, 50],
    })
    table = add_ror_columns(counts)
    assert math.isclose(table["ror"].iloc[0], 2.3889, rel_tol=1e-4)
    assert len(table) == 1   # the all_faers row is not a drug


if __name__ == "__main__":
    test_two_by_two()
    test_ror_by_hand()
    test_no_difference_gives_one()
    test_zero_cell_is_refused()
    test_table_matches_single_calculation()
    print("all tests passed")
