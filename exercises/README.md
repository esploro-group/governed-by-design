# Exercises

Each chapter of *Governance & Risk*, *Architecture & Strategy* and *Implementation & Operations* has three to five exercises, at mixed levels. The files here are the single source: the web reader and the PDFs both render them. In each PDF the exercises are printed at the end of their chapter, with the hints and answers in an "Answers to Exercises" appendix; in the web reader they are at the end of each chapter page, with the hints and answer behind reveal buttons.

You can attempt any exercise from the exercise alone: the prompt contains the scenario and data you need. Answers are model answers or marking guides, not the only acceptable response. Where an exercise depends on a regulatory text, check the primary source as well as the chapter: the law is as at December 2026, and chapters are still being verified (see `verification/`).

## Layout

```
exercises/
├── schema.json                 # JSON Schema for one chapter file
├── governance/GOV-1.yml ... GOV-15.yml
├── architecture/ARC-1.yml ... ARC-19.yml
└── implementation/IMP-1.yml ... IMP-23.yml
```

Check the files and see coverage with:

```bash
pip install pyyaml jsonschema markdown-it-py
python3 scripts/exercises.py            # validate and print the coverage table
python3 scripts/exercises.py --strict   # also require 3-5 exercises in every chapter
make exercises                          # validate strictly and regenerate the PDF and web versions
```

`make exercises` writes `latex/<book>/exercises/<CHAPTER-ID>.tex` (the chapter's Exercises section), `latex/<book>/exercises/answers.tex` (the book's Answers appendix) and `web/data/exercises.json`. Do not edit those by hand. Commit them with your YAML change: `make check` and CI fail if they are stale.

Prompts, hints and answers are Markdown (CommonMark with tables). The generator renders paragraphs, lists, bold, italic, inline code, fenced code, block quotes, tables and links; it stops with an error on anything it cannot print in the PDF. Lines that start like an item (`a. `, `b. `, or one quoted statement per line) keep their line break.

## Format

One YAML file per chapter, named after the chapter id:

```yaml
chapter: GOV-4
book: governance                 # governance | architecture | implementation
exercises:
  - id: gov-4-ex1                # <chapter id in lower case>-ex<n>; unique across the series
    type: scenario               # see the table below
    title: "Is the payment agent a model?"
    level: foundation            # foundation | practitioner | advanced
    minutes: 20                  # honest time for a reader who has read the chapter
    prompt: |
      The task in Markdown, with every number, table and scenario detail
      the reader needs written out here.
    hints:
      - "Optional short hints."
    answer: |
      Model answer or marking guide in Markdown. Show working for
      calculations. For a reflection, list what a strong answer covers.
    references:
      - "GOV-4 §Principle 1: Model Identification and Classification"
      - "PRA SS1/23 Principle 1.1"
    credit: "A model-risk lead at a UK bank"   # optional
    lab:                         # only, and always, for type: lab
      path: code/implementation/policies/payment/limits.rego
      run: "cd code/implementation && docker run --rm -v \"$PWD\":/w -w /w openpolicyagent/opa:latest test policies config/jurisdictions/uk.yaml -v"
      goal: "Your new test passes and the existing 17 still pass."
      requires: [opa, docker]
```

| `type` | What it asks for |
|---|---|
| `scenario` | A situation at a firm; draft the response, decision or advice. |
| `checklist` | Build or apply a checklist against a described case. |
| `design` | Describe an architecture or control that meets an objective, or critique a flawed one. |
| `calculation` | Work out a number (impact tolerance, materiality, cost) from inputs given in the prompt. |
| `matching` | Match items to categories, for example controls to requirements. |
| `reflection` | Map the chapter to your own organisation. The answer lists what a strong answer covers. |
| `lab` | Hands-on work with the companion code in `code/implementation`. |

| `level` | Reader |
|---|---|
| `foundation` | Has read the chapter. |
| `practitioner` | Works in the field and can apply the chapter to a realistic case. |
| `advanced` | Can handle edge cases, trade-offs and conflicting requirements. |

`references` name chapter sections by their headings (`GOV-4 §...`) and primary sources the chapter cites. Do not cite a paragraph number, date or reference you have not checked in the source.

### Labs

- `run` is run from the repository root. It must work offline and without API keys.
- Python labs assume the virtual environment from `code/implementation/python/README.md` is active (`pip install -r requirements-dev.txt`).
- OPA labs run OPA in Docker, as in `code/implementation/policies/README.md`.
- `lab.path` must exist; the validator checks it.
- The repository's tests are green, so a lab asks the reader to make a change (write a test, add a rule, change a threshold) and says what they should see.

## Adding an exercise

1. Read the chapter, and its ledger in `verification/uk/<chapter>.yml`. Do not write an exercise whose answer depends on a claim still listed under `claims_to_check`.
2. Add the exercise to `exercises/<book>/<chapter>.yml`, with the next free id for that chapter.
3. Make the prompt stand alone: put every input in it. Write plain British English.
4. For a lab, run the command yourself from a clean checkout, make the change in the answer, and run it again. Say what passes and what fails.
5. Run `make exercises`, fix any errors, and commit the regenerated files with your change.
6. Open a pull request, signed off (`git commit -s`) as described in [CONTRIBUTING.md](../CONTRIBUTING.md). If you do not use git, open an issue with the exercise text and a maintainer will add it and credit you.

Exercise text is licensed under CC BY-NC-SA 4.0, like the book text. The validator in `scripts/` is Apache-2.0.

## Practitioners' scenarios are especially welcome

The most useful exercises come from what actually happens in firms: a board question that caught a team out, a model-validation finding, an incident that tested an impact tolerance, a design review that went wrong. If you work in compliance, model risk, legal, risk, audit or engineering, please turn one into an exercise.

- **Anonymise it.** Remove the firm, people, clients, systems and any figure that could identify them. Change details so that the case cannot be traced; keep the regulatory point. Do not share anything confidential or covered by a duty to your employer.
- **Say it is drawn from practice** in the prompt if you wish ("based on a composite of real cases").
- **You are credited** in the `credit` field and in the book's acknowledgements, by name or by a role descriptor such as "a model-risk lead at a UK bank". Your views are your own, not your employer's.

Issues labelled `good first issue` and `exercises` list chapters that would benefit from one.
