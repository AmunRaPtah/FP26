"""Step 2 of 3: shrink the 22 raw JSON files into two small CSV tables.

Run with:   python reduce_data_size.py

Input:   raw_data_large/*.json      (2.5 MB, local only, not on GitHub)
Output:  raw_data_small/counts.csv            (8 rows: the numbers we need)
         raw_data_small/reports_per_year.csv  (reports per drug per year)

WHY this step exists:
    The course layout keeps large raw data local and puts small, reduced
    data on GitHub. Anyone can then render main_file.qmd without
    downloading anything, and can read the CSVs in a text editor or Excel.

Code drafted with Claude Opus 5.5 (Anthropic), reviewed by AmunRaPtah.
"""

import json
from pathlib import Path

import pandas as pd   # WHY pandas: tables with named columns, like Excel

from fetch_data import DRUGS, RAW_DIR
# WHY import DRUGS instead of typing the list again (DRY):
#     if a drug is added in fetch_data.py, this script picks it up
#     automatically. Two copies of a list sooner or later disagree.

SMALL_DIR = Path("raw_data_small")


def read_total(path):
    """Return the number of matching reports stored in one API answer."""
    answer = json.loads(path.read_text())
    return answer["meta"]["results"]["total"]
    # WHY ["meta"]["results"]["total"]: that is where openFDA puts the count.
    # Open raw_data_large/total_all.json in an editor to see it.


def make_counts_table():
    """One row per drug plus one row for all of FAERS.

    Columns: drug, drug_class, reports, pancreatitis
      reports       = reports that list the drug
      pancreatitis  = of those, reports that also list pancreatitis
    """
    rows = []
    for drug in DRUGS:
        name = drug.lower()
        rows.append({
            "drug": name,
            "drug_class": DRUGS[drug]["class"],
            "reports": read_total(RAW_DIR / f"total_{name}.json"),
            "pancreatitis": read_total(RAW_DIR / f"event_{name}.json"),
        })
    rows.append({
        "drug": "all_faers",
        "drug_class": "all",
        "reports": read_total(RAW_DIR / "total_all.json"),
        "pancreatitis": read_total(RAW_DIR / "total_event.json"),
    })
    return pd.DataFrame(rows)
    # WHY a list of dictionaries, then one DataFrame at the end:
    #     each dictionary reads like one table row, and building the table
    #     once is simpler than growing it row by row.
    # ALTERNATIVE: df = pd.concat([df, new_row]) inside the loop.
    #     Not chosen: longer, slower, and harder to read.


def make_year_table():
    """Reports received per drug per calendar year."""
    tables = []
    for drug in DRUGS:
        name = drug.lower()
        answer = json.loads((RAW_DIR / f"dates_{name}.json").read_text())
        # The API gives one row per day: {"time": "20130123", "count": 1}
        days = pd.DataFrame(answer["results"])
        days["drug"] = name
        tables.append(days)
    days = pd.concat(tables)

    # Vectorised: .str[:4] takes the first 4 characters ("2013") of EVERY
    # date at once, with no loop.
    days["year"] = days["time"].str[:4].astype(int)
    # ALTERNATIVE (a loop, which the course asks us to avoid):
    #     years = []
    #     for t in days["time"]:
    #         years.append(int(t[:4]))
    #     days["year"] = years

    # Add up the daily counts within each drug and year.
    years = days.groupby(["drug", "year"], as_index=False)["count"].sum()
    return years.rename(columns={"count": "reports"})


if __name__ == "__main__":
    SMALL_DIR.mkdir(exist_ok=True)
    make_counts_table().to_csv(SMALL_DIR / "counts.csv", index=False)
    make_year_table().to_csv(SMALL_DIR / "reports_per_year.csv", index=False)
    # WHY index=False: otherwise pandas writes an extra unnamed column of
    #     row numbers (0, 1, 2, ...) that means nothing.
