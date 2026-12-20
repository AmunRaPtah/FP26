"""Step 1 of 3: download adverse-event counts from the openFDA FAERS API.

Run once with:   python fetch_data.py

What it does, in plain words:
    It asks the FDA website 22 small questions such as
    "how many reports list semaglutide AND pancreatitis?"
    and saves each answer, unchanged, as a JSON file in raw_data_large/.

Why it is a separate script:
    Downloading is slow and needs internet. Everything after this step
    (reduce_data_size.py, functions.py, main_file.qmd) works offline
    from the saved files.

Comment labels used in every file of this project:
    # WHY:          the reason the line is written this way
    # ALTERNATIVE:  another way to write it, and why it was not chosen

Data source: U.S. FDA Adverse Event Reporting System (FAERS) via openFDA,
https://open.fda.gov/apis/drug/event/
Code drafted with Claude Opus 5.5 (Anthropic), reviewed by AmunRaPtah.
"""

# --- Imports ---------------------------------------------------------------
# WHY: all four come with Python itself, so nothing has to be installed
#      to download the data.
import json             # read and write JSON text (the API's answer format)
import time             # time.sleep() to pause between requests
import urllib.error     # HTTPError, the error raised for a failed request
import urllib.parse     # urlencode() to build a safe web address
import urllib.request   # urlopen() to send the request
from pathlib import Path   # file paths that work on Windows, Mac and Linux

# ALTERNATIVE: the popular "requests" package is shorter to write:
#     import requests
#     answer = requests.get(API_URL, params=params).json()
# Not chosen: it must be installed first (pip install requests),
# and the standard library is enough for 22 requests.


# --- Settings (CAPITAL names = constants, set once, never changed) ---------
API_URL = "https://api.fda.gov/drug/event.json"
RAW_DIR = Path("raw_data_large")   # WHY: relative path, works on any computer

# Where in a FAERS report the drug name and the side effect are stored.
# WHY ".exact": match the whole name, so "SEMAGLUTIDE" does not also match
#      words that merely contain it.
DRUG_FIELD = "patient.drug.activesubstance.activesubstancename.exact"
EVENT_FIELD = "patient.reaction.reactionmeddrapt.exact"

# The seven drugs: their class, and every name FAERS uses for them.
# WHY several names: sitagliptin is mostly reported as "SITAGLIPTIN
#      PHOSPHATE"; without it we would lose 45,000 of its 57,000 reports.
# WHY no combination products (e.g. metformin + sitagliptin): those would
#      mix two drug classes in one group.
DRUGS = {
    "SEMAGLUTIDE":   {"class": "GLP-1 RA", "names": ["SEMAGLUTIDE"]},
    "TIRZEPATIDE":   {"class": "GLP-1 RA", "names": ["TIRZEPATIDE"]},
    "LIRAGLUTIDE":   {"class": "GLP-1 RA", "names": ["LIRAGLUTIDE"]},
    "DULAGLUTIDE":   {"class": "GLP-1 RA", "names": ["DULAGLUTIDE"]},
    "EMPAGLIFLOZIN": {"class": "SGLT2 inhibitor", "names": ["EMPAGLIFLOZIN"]},
    "DAPAGLIFLOZIN": {"class": "SGLT2 inhibitor",
                      "names": ["DAPAGLIFLOZIN", "DAPAGLIFLOZIN PROPANEDIOL"]},
    "SITAGLIPTIN":   {"class": "DPP-4 inhibitor",
                      "names": ["SITAGLIPTIN", "SITAGLIPTIN PHOSPHATE"]},
}
# ALTERNATIVE: a tuple per drug, ("GLP-1 RA", ["SEMAGLUTIDE"]).
# Not chosen: later code would read DRUGS[drug][1], and nobody can tell
# what [1] means. DRUGS[drug]["names"] says it in words.

# The side-effect terms (MedDRA "preferred terms") that count as pancreatitis.
EVENT_TERMS = ["PANCREATITIS", "PANCREATITIS ACUTE"]


# --- Functions -------------------------------------------------------------
def any_of(field, terms):
    """Build a search that matches reports containing ANY of `terms`.

    Example:
        any_of("x", ["A", "B"])  ->  '(x:"A" OR x:"B")'
    """
    parts = [f'{field}:"{term}"' for term in terms]
    return "(" + " OR ".join(parts) + ")"
    # WHY one function for drugs and events (DRY = Don't Repeat Yourself):
    #     drug names and pancreatitis terms need the same kind of search,
    #     so the logic is written once and used twice.
    # WHY OR inside one search: a report that says both "PANCREATITIS"
    #     and "PANCREATITIS ACUTE" is counted once, not twice.


def save_api_answer(params, path):
    """Ask the API one question (`params`) and save the answer in `path`."""

    # WHY: if the file is already there, do nothing. The script can then be
    #      rerun safely, and an interrupted download continues where it
    #      stopped instead of starting over.
    if path.exists():
        return

    # WHY urlencode: the search contains spaces, quotes and brackets, which
    #      are not allowed in a web address. urlencode escapes them correctly.
    # ALTERNATIVE: url = API_URL + "?search=" + search
    #      Not chosen: breaks as soon as the search contains a space.
    url = API_URL + "?" + urllib.parse.urlencode(params)

    # Defensive code: openFDA answers "404 Not Found" when a search has no
    # matches. That is a real result (zero reports), so we store it as zero.
    # Any other error (no internet, server down, too many requests) must
    # stop the script, so we re-raise it with `raise`.
    try:
        with urllib.request.urlopen(url) as response:
            answer = json.load(response)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        answer = {"meta": {"results": {"total": 0}}, "results": []}
    # ALTERNATIVE: `except Exception: answer = zero`
    #      Not chosen: a broken internet connection would then silently
    #      become "0 reports" and give a wrong result without any warning.

    # WHY: keep the question inside the file, next to the answer, so every
    #      number in the report can be traced back to the exact search.
    answer["query"] = params
    path.write_text(json.dumps(answer, indent=1))

    # WHY: openFDA allows 240 requests per minute without an API key.
    #      Waiting 0.3 s keeps us at about 200 per minute.
    time.sleep(0.3)


def fetch_all():
    """Download every count the analysis needs (22 files)."""
    RAW_DIR.mkdir(exist_ok=True)   # WHY exist_ok: no error if it exists
    event = any_of(EVENT_FIELD, EVENT_TERMS)

    # Two numbers for all of FAERS: every report, and reports with
    # pancreatitis. limit=1 because we only need the total, not the reports.
    save_api_answer({"limit": 1}, RAW_DIR / "total_all.json")
    save_api_answer({"search": event, "limit": 1},
                    RAW_DIR / "total_event.json")

    # Three questions per drug.
    # WHY a for loop here, although good practice says "vectorise":
    #     vectorising is for calculations on data. Each step here is a web
    #     request that writes a file, which cannot be vectorised.
    for drug in DRUGS:
        drug_search = any_of(DRUG_FIELD, DRUGS[drug]["names"])
        name = drug.lower()   # file names in lower case: total_semaglutide

        # 1) how many reports list the drug at all
        save_api_answer({"search": drug_search, "limit": 1},
                        RAW_DIR / f"total_{name}.json")
        # 2) how many of those also list pancreatitis
        save_api_answer({"search": f"{drug_search} AND {event}", "limit": 1},
                        RAW_DIR / f"event_{name}.json")
        # 3) reports per day received (for the reports-per-year plot)
        save_api_answer({"search": drug_search, "count": "receivedate"},
                        RAW_DIR / f"dates_{name}.json")


# WHY: this line runs fetch_all() only when you type `python fetch_data.py`.
#      When another file imports this one (to reuse DRUGS), nothing is
#      downloaded.
if __name__ == "__main__":
    fetch_all()
