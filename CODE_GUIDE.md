# How to read this project

A guide for reading every line of this repository, even if you have never
programmed before. Work through it top to bottom with the code open next to it.
It takes about two hours.

## 1. The whole project in one picture

```
 openFDA website
      |  fetch_data.py         asks 22 questions, saves the answers
      v
 raw_data_large/*.json     2.5 MB, local only (not on GitHub)
      |  reduce_data_size.py   keeps only the numbers we need
      v
 raw_data_small/*.csv      2 small tables, on GitHub
      |  functions.py          the maths: 2x2 table -> ROR -> signal
      v                        (checked by test_functions.py)
 main_file.qmd             the report: question, method, results
```

Each arrow is one file with one job. If a number looks wrong you can tell which
step to check. That is the main reason for the split.

## 2. Reading order

1. `raw_data_small/counts.csv`: open it first. It holds the 8 rows of data
   behind the whole analysis.
2. `functions.py`: the maths, the most important file.
3. `test_functions.py`: shows each function used on small numbers.
4. `reduce_data_size.py`: how the CSVs were made.
5. `fetch_data.py`: how the raw data were downloaded.
6. `main_file.qmd`: the report that uses all of the above.

Every file uses two comment labels:

- `# WHY:` gives the reason a line is written the way it is.
- `# ALTERNATIVE:` gives another way to write it, and why it was not chosen.

## 3. The Python you need (every example is from this project)

| Concept | Example | Meaning |
|---|---|---|
| comment | `# WHY: ...` | Python ignores everything after `#`. It is for humans. |
| variable | `RAW_DIR = Path("raw_data_large")` | Give a value a name. CAPITALS by convention mean "never changes". |
| string | `"SEMAGLUTIDE"` | Text, written in quotes. |
| f-string | `f"total_{name}.json"` | Text with a variable inserted: `total_semaglutide.json`. |
| list | `["PANCREATITIS", "PANCREATITIS ACUTE"]` | An ordered collection, in `[ ]`. |
| dictionary | `{"class": "GLP-1 RA", "names": [...]}` | Look up a value by a name (key), in `{ }`. |
| lookup | `DRUGS["SITAGLIPTIN"]["names"]` | Take the sitagliptin entry, then its names. |
| function | `def any_of(field, terms):` | A named, reusable recipe. The inputs go in brackets. |
| return | `return a, b, c, d` | The function's output. Several values come back together. |
| for loop | `for drug in DRUGS:` | Repeat the indented block once per drug. |
| if | `if path.exists(): return` | Run the block only when the condition is true. |
| indentation | 4 spaces | Shows which lines belong to a function, loop or `if`. |
| import | `from functions import two_by_two` | Use code written in another file or package. |
| try / except | in `save_api_answer` | Try something. If a specific error happens, handle it. |
| raise | `raise ValueError(...)` | Stop the program on purpose, with a message. |
| list comprehension | `[f'{field}:"{t}"' for t in terms]` | Build a list in one line. It is a short for loop. |
| `if __name__ == "__main__":` | end of each script | Run this part only when the file is started directly, not when it is imported. |

**pandas** (a package for tables):

| Code | Meaning |
|---|---|
| `pd.read_csv("raw_data_small/counts.csv")` | load a CSV into a table (a "DataFrame") |
| `table["reports"]` | one column |
| `counts[counts["drug"] != "all_faers"]` | keep the rows where the condition is true |
| `.iloc[0]` | the first row |
| `table["signal"] = ...` | create a new column |
| `days.groupby(["drug", "year"])["count"].sum()` | add up `count` within each drug and year |

**Vectorising** is the course's most important idea for data code. Write
`table["reports"] - table["pancreatitis"]` and pandas subtracts all seven rows
at once. You don't need a loop. That is why `two_by_two` and
`reporting_odds_ratio` work on one number (in the tests) and on whole columns
(in `add_ror_columns`) without any change.

## 4. The method in four lines

For one drug, every FAERS report falls into exactly one cell:

|                 | pancreatitis | other events |
|-----------------|:---:|:---:|
| this drug       | a | b |
| all other drugs | c | d |

- `ROR = (a/b) / (c/d)`
- `SE = sqrt(1/a + 1/b + 1/c + 1/d)`, the uncertainty, on the log scale
- `95% CI = exp(ln(ROR) ± 1.96 × SE)`
- **signal** if the lower bound is above 1

The test file does this by hand for a = 10, b = 90, c = 40, d = 860:
(10/90)/(40/860) = 2.39.

## 5. Choices and their alternatives

| Choice | Alternative | Why this one |
|---|---|---|
| Python standard library for download (`urllib`) | `requests` package | nothing to install; 22 requests don't need more |
| raw answers saved unchanged | save only the numbers | every number can be traced back to its exact query |
| skip files that exist | always download | safe to rerun; an interrupted run resumes |
| catch only error 404 | catch every error | a lost connection must not silently become "0 reports" |
| dict `{"class":..., "names":...}` | tuple `("GLP-1 RA", [...])` | `["names"]` reads better than `[1]` |
| import `DRUGS` from `fetch_data` | retype the list | DRY: one list can never disagree with itself |
| CSV in `raw_data_small/` | read JSON in the qmd | small, readable in Excel, on GitHub, quick to render |
| formula written out | `scipy.stats.contingency.odds_ratio` | shows the method; no extra package |
| vectorised columns | loop with `iterrows()` | shorter, faster, what the course asks for |
| plain `assert` tests | `pytest` / `unittest` | nothing to install; pytest still runs them |
| ROR | PRR, EBGM (Bayesian) | simple and transparent; used by EMA; EBGM matters for tiny counts, ours are ≥ 680 |

## 6. Try it yourself (best way to learn reading code)

Predict the answer first, then run it to check.

1. In `test_functions.py`, change `drug_event=10` to `20`. Which tests fail,
   and why? (Run `python test_functions.py`.)
2. In `functions.py`, change `1.96` to `2.58`. Does the ROR change? Does the
   interval? (2.58 gives a 99% interval.)
3. Call `reporting_odds_ratio(0, 90, 40, 860)` in Python. Which line stops it?
4. Delete one file from `raw_data_large/` and run `python fetch_data.py`. How
   many files are downloaded, and why only that many?
5. In `reduce_data_size.py`, what would `days["time"].str[:6]` give instead
   of `[:4]`?

## 7. Questions to expect, with short answers

<details><summary>Why is the work split into several files?</summary>
One job per file. Downloading needs the internet and is slow. The maths has to
be tested. The report only puts the pieces together. A mistake can be found
step by step.</details>

<details><summary>Where is the code vectorised, and where not?</summary>
Vectorised: <code>add_ror_columns</code> (all drugs in one go) and
<code>.str[:4]</code> for the years. Not vectorised: the download loop, because
each step is a web request that writes a file.</details>

<details><summary>Where is DRY used?</summary>
<code>any_of()</code> builds both the drug search and the event search.
<code>DRUGS</code> is defined once and imported elsewhere. The ROR formula
exists once and serves both the tests and the report.</details>

<details><summary>Where is the defensive code?</summary>
The 404-only catch in <code>save_api_answer</code>, and the zero-cell check in
<code>reporting_odds_ratio</code>. Both stop wrong numbers from passing
silently.</details>

<details><summary>How do you know the ROR function is right?</summary>
Tests compare it with values worked out by hand. One test checks that equal
proportions give exactly 1, one checks that zero is refused, and one checks
that the vectorised table equals the single calculation.</details>

<details><summary>The SGLT2 comparators also give ROR around 3. Does that break the analysis?</summary>
No, it is the reason to have a comparator. Patients with diabetes and obesity
get pancreatitis more often whatever drug they take (confounding by
indication). Against "all other drugs" every diabetes drug looks high. So the
fair question is whether GLP-1 drugs are higher <em>than SGLT2 inhibitors</em>.
Semaglutide (5.8) and liraglutide (15.9) clearly are. Tirzepatide (2.9) is not.</details>

<details><summary>Does a signal prove the drug causes pancreatitis?</summary>
No. FAERS has no denominator (how many people take the drug), and reports are
biased by media attention, duplicates and co-medication. A signal means "worth
studying", not "proven".</details>

<details><summary>What did the chatbot do?</summary>
Claude drafted the code and this guide. I chose the question and the design,
checked the decisions, and can explain every line. Its use is credited in the
README and in every file header.</details>
