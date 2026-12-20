"""Step 3 of 3: the calculation. Turns counts into reporting odds ratios.

Nothing here downloads or reads files. The functions only do maths, which
is why they can be tested on small made-up numbers (test_functions.py)
and then used in main_file.qmd on the real numbers.

Code drafted with Claude Opus 5.5 (Anthropic), reviewed by AmunRaPtah.
"""

import numpy as np   # WHY numpy: np.sqrt, np.log, np.exp work on a single
                     # number AND on a whole column at once (vectorised)


def two_by_two(drug_reports, drug_event, all_reports, all_event):
    """Split all FAERS reports into the four cells of a 2x2 table.

                      pancreatitis    other events
        this drug          a               b
        all other drugs    c               d

    Inputs are the four numbers in raw_data_small/counts.csv.
    """
    a = drug_event                        # drug, with pancreatitis
    b = drug_reports - drug_event         # drug, without pancreatitis
    c = all_event - drug_event            # other drugs, with pancreatitis
    d = (all_reports - drug_reports) - c  # other drugs, without
    return a, b, c, d
    # WHY subtract the drug from "all": the comparison group is "every
    #     OTHER report". Leaving the drug in would compare it partly with
    #     itself and push the ratio towards 1.


def reporting_odds_ratio(a, b, c, d):
    """Return the ROR and its 95% confidence interval (lower, upper).

    ROR = (a / b) / (c / d)
        = odds that a report about this drug mentions pancreatitis,
          divided by the same odds for all other reports.
    ROR 1  -> reported as often as for other drugs
    ROR 3  -> reported 3 times as often (in odds)

    Works on single numbers and on whole pandas columns alike.
    """
    # Defensive code: a zero cell means division by zero (or log of zero).
    # Stop with a clear message instead of returning "inf" or "nan".
    if np.any(np.array([a, b, c, d]) <= 0):
        raise ValueError("All four cells must be above zero, "
                         f"got a={a}, b={b}, c={c}, d={d}")
    # ALTERNATIVE: add 0.5 to every cell when one is zero
    #     (the "Haldane correction"). Not needed: our smallest cell is 680.

    ror = (a / b) / (c / d)

    # Confidence interval: the ROR itself is skewed, but its logarithm is
    # roughly normally distributed. So: go to the log scale, step 1.96
    # standard errors either way (= 95%), and come back with exp().
    se = np.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    lower = np.exp(np.log(ror) - 1.96 * se)
    upper = np.exp(np.log(ror) + 1.96 * se)
    # ALTERNATIVE: from scipy.stats.contingency import odds_ratio
    #     Gives the same number but hides the formula, and adds a package
    #     to install. Writing 4 lines shows we understand the method.
    return ror, lower, upper


def is_signal(lower):
    """A signal is declared when the lower 95% bound is above 1."""
    return lower > 1
    # WHY lower bound and not the ROR itself: the ROR could be above 1
    #     just by chance. If even the lowest plausible value is above 1,
    #     chance is an unlikely explanation.


def add_ror_columns(counts):
    """Add a, b, c, d, ror, lower, upper and signal columns to the counts table.

    `counts` is raw_data_small/counts.csv read with pandas. Its last row
    (drug == "all_faers") holds the totals for all of FAERS.
    """
    total = counts[counts["drug"] == "all_faers"].iloc[0]
    table = counts[counts["drug"] != "all_faers"].copy()
    # WHY .copy(): we add columns to `table` next. Without .copy() pandas
    #     is unsure whether we also mean to change `counts`, and warns.

    # Vectorised: each line below handles all seven drugs at once.
    a, b, c, d = two_by_two(table["reports"], table["pancreatitis"],
                            total["reports"], total["pancreatitis"])
    table["a"], table["b"], table["c"], table["d"] = a, b, c, d
    table["ror"], table["lower"], table["upper"] = reporting_odds_ratio(
        a, b, c, d)
    table["signal"] = is_signal(table["lower"])
    # ALTERNATIVE (a loop over rows, which the course asks us to avoid):
    #     for i, row in table.iterrows():
    #         a, b, c, d = two_by_two(row["reports"], ...)
    #         table.loc[i, "ror"] = ...
    #     Same result, three times longer, and slower on big tables.
    return table
