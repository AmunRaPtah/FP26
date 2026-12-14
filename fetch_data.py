"""Download adverse-event counts from the openFDA FAERS API.

Run once with `python fetch_data.py`. Each API answer is stored unchanged as
a JSON file in raw_data_large/ (local only, see .gitignore). Files that
already exist are not downloaded again, so the script can be rerun safely.

Data source: U.S. FDA Adverse Event Reporting System (FAERS) via openFDA,
https://open.fda.gov/apis/drug/event/
Code drafted with Claude Opus 5.5 (Anthropic), reviewed by AmunRaPtah.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API_URL = "https://api.fda.gov/drug/event.json"
RAW_DIR = Path("raw_data_large")

DRUG_FIELD = "patient.drug.activesubstance.activesubstancename.exact"
EVENT_FIELD = "patient.reaction.reactionmeddrapt.exact"

# Drug class of each active substance, and the names FAERS uses for it.
# Salt forms are included, fixed-dose combination products are not.
# GLP-1 receptor agonists (tirzepatide also acts on GIP receptors),
# SGLT2 inhibitors as active comparator, sitagliptin as positive control.
DRUGS = {
    "SEMAGLUTIDE": ("GLP-1 RA", ["SEMAGLUTIDE"]),
    "TIRZEPATIDE": ("GLP-1 RA", ["TIRZEPATIDE"]),
    "LIRAGLUTIDE": ("GLP-1 RA", ["LIRAGLUTIDE"]),
    "DULAGLUTIDE": ("GLP-1 RA", ["DULAGLUTIDE"]),
    "EMPAGLIFLOZIN": ("SGLT2 inhibitor", ["EMPAGLIFLOZIN"]),
    "DAPAGLIFLOZIN": ("SGLT2 inhibitor",
                      ["DAPAGLIFLOZIN", "DAPAGLIFLOZIN PROPANEDIOL"]),
    "SITAGLIPTIN": ("DPP-4 inhibitor",
                    ["SITAGLIPTIN", "SITAGLIPTIN PHOSPHATE"]),
}

# MedDRA preferred terms that count as the outcome "pancreatitis".
EVENT_TERMS = ["PANCREATITIS", "PANCREATITIS ACUTE"]


def any_of(field, terms):
    """Return a search string matching reports with any of `terms`."""
    joined = " OR ".join(f'{field}:"{term}"' for term in terms)
    return f"({joined})"


def drug_query(drug):
    """Return the search string for reports that list `drug`."""
    return any_of(DRUG_FIELD, DRUGS[drug][1])


def fetch_json(params, path):
    """Query the API with `params` and save the answer to `path`.

    Skips the download if `path` exists. A search without matches is
    stored as an empty result instead of raising an error.
    """
    if path.exists():
        return
    url = API_URL + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url) as response:
            answer = json.load(response)
    except urllib.error.HTTPError as error:
        if error.code != 404:  # openFDA answers 404 for "no matches"
            raise
        answer = {"meta": {"results": {"total": 0}}, "results": []}
    answer["query"] = params  # keep the question next to the answer
    path.write_text(json.dumps(answer, indent=1))
    time.sleep(0.3)  # stay well below the limit of 240 requests per minute


def fetch_all():
    """Download every count needed for the analysis."""
    RAW_DIR.mkdir(exist_ok=True)
    event = any_of(EVENT_FIELD, EVENT_TERMS)
    fetch_json({"limit": 1}, RAW_DIR / "total_all.json")
    fetch_json({"search": event, "limit": 1}, RAW_DIR / "total_event.json")
    for drug in DRUGS:
        name = drug.lower()
        fetch_json({"search": drug_query(drug), "limit": 1},
                   RAW_DIR / f"total_{name}.json")
        fetch_json({"search": f"{drug_query(drug)} AND {event}", "limit": 1},
                   RAW_DIR / f"event_{name}.json")
        fetch_json({"search": drug_query(drug), "count": "receivedate"},
                   RAW_DIR / f"dates_{name}.json")


if __name__ == "__main__":
    fetch_all()
