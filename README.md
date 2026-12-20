# FP26: Pancreatitis reports with GLP-1 receptor agonists

Course project for *Fundamentals of Programming for Digital Health*
(HPI, WS 2026/27). A disproportionality analysis of the FDA Adverse Event
Reporting System (FAERS): is pancreatitis reported more often with
semaglutide, tirzepatide and other GLP-1 receptor agonists than with other
drugs?

## Contents

| Path                    | Purpose                                              |
|-------------------------|------------------------------------------------------|
| `CODE_GUIDE.md`         | **start here**: how to read every file, step by step  |
| `main_file.qmd`         | the Quarto document (question, method, results)      |
| `fetch_data.py`         | step 1: downloads report counts from the openFDA API |
| `reduce_data_size.py`   | step 2: shrinks the raw answers into two small CSVs  |
| `functions.py`          | step 3: the maths (2x2 table, ROR, confidence interval) |
| `test_functions.py`     | checks `functions.py` against hand-worked numbers    |
| `raw_data_large/`       | raw API answers (local only, listed in `.gitignore`) |
| `raw_data_small/`       | the reduced data the report uses                     |

## Reproduce

```bash
python fetch_data.py        # one-off download into raw_data_large/
python reduce_data_size.py  # raw_data_large/ -> raw_data_small/
python test_functions.py    # should print "all tests passed"
quarto render               # rebuild main_file.html
```

Requires Python 3 with pandas and numpy, and [Quarto](https://quarto.org). The rendered
`main_file.html` is committed, so it can be read without installing anything.

## Sources and attribution

- Data: U.S. FDA, FAERS via [openFDA](https://open.fda.gov/apis/drug/event/)
  ([terms](https://open.fda.gov/terms/)). openFDA data are not validated
  and must not be used for medical decisions.
- Code drafted with Claude Opus 5.5 (Anthropic) and reviewed by the author,
  as the course asks for chatbot use to be referenced.

Author: AmunRaPtah · Course page: <https://brry.github.io/course/>
