# Contributing to Governed by Design

This series is written for people who work in regulated financial services, and it gets better when those people check it. You do not need to be a developer. If you work in compliance, model risk, legal, risk, internal audit, operations or engineering at a bank, insurer, investment firm or regulator, your knowledge of how the rules work in practice is what the books need most.

Every accepted contribution is credited in the book. See [Credit](#credit).

**Contents**

- [Before you start](#before-you-start)
- [Ways to contribute](#ways-to-contribute)
  - [Verify a chapter against primary sources](#verify-a-chapter-against-primary-sources) (the main ask)
  - [Practitioner review](#practitioner-review)
  - [Errata](#errata)
  - [Code fixes](#code-fixes)
  - [New case studies](#new-case-studies)
  - [Become a jurisdiction editor](#become-a-jurisdiction-editor)
  - [Propose a new jurisdiction volume](#propose-a-new-jurisdiction-volume)
- [If you do not use git](#if-you-do-not-use-git)
- [If you do use git](#if-you-do-use-git)
- [Sign-off and publication grant](#sign-off-and-publication-grant)
- [Credit](#credit)
- [Style](#style)

## Before you start

- **Check your employer's policy.** Many firms have rules on outside activities, publications and speaking about regulatory matters. If you work at a regulated firm, a regulator or a law firm, check that policy before contributing, and do not share anything confidential to your employer or its clients. Contribute what you know from public sources and general professional experience.
- **Your views are your own.** Contributions are credited to you personally, not to your employer, and the book says so. You can ask to be credited by a role descriptor instead of your name (see [Credit](#credit)).
- **Primary sources win.** The books cite legislation, regulator rules, supervisory statements and official guidance. A correction is strongest when it points to the primary source, with a URL and the paragraph or section.
- **Law as at.** The current edition describes law and guidance as at December 2026. If something has changed since, that is a useful finding: say what changed and when.
- **Be kind.** Everyone follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to contribute

### Verify a chapter against primary sources

This is the main thing the series needs. A chapter counts as verified when two independent people have checked it, at least one of them a practitioner in that jurisdiction (see [GOVERNANCE.md](GOVERNANCE.md#how-a-chapter-becomes-verified)).

1. Pick a chapter. Run `make status` or look at the verification status in the repository, or choose an open issue labelled `verification`. Chapters with no verifiers yet are the most useful.
2. Open its ledger, `verification/<volume>/<chapter>.yml` (for example `verification/uk/GOV-4.yml`). It lists the primary **sources** the chapter relies on and the specific **claims to check**. The file format is explained in [verification/README.md](verification/README.md).
3. Read the chapter (PDF, web reader or `latex/<book>/chapters/`).
4. For each source: open the URL, confirm it is the current version, and confirm the chapter describes it accurately.
5. For each claim to check: say whether it is correct, wrong, out of date, or overstated, with the paragraph or section of the source that shows it.
6. Note anything the ledger misses: a claim that should be on the list, or a source the chapter should cite.
7. Report it with the **Chapter verification report** issue form. List every source you checked, even the ones that were fine: "checked, accurate" is a finding.

A maintainer then records you in the ledger's `verified_by` list and fixes or opens issues for what you found. If you use git you can do this yourself in a pull request.

You do not have to check a whole chapter. A report covering some of the sources is welcome; say which ones you covered.

### Practitioner review

The question here is: **does this match how it works in a real bank?** Verification checks the text against the law. Practitioner review checks it against practice: how a model risk function actually validates a model, what a board pack looks like, how an outsourcing register is kept, what an auditor asks for.

Use the **Practitioner review** issue form. Say which chapter and sections, what rings true, what does not, and what a reader in your role would need that is missing. Do not describe your employer's internal arrangements; describe common practice in general terms.

### Errata

Typos, broken links, wrong cross-references, out-of-date references, mistakes in a diagram or code listing: use the **Errata** issue form, or fix it directly in a pull request. Small fixes are welcome and are credited under the `errata` role.

### Code fixes

The code is in `code/` (templates for *Governance & Risk* and runnable examples for *Implementation & Operations*), `scripts/` (build, conversion, credits and verification) and `web/` (the companion reader). It is licensed under Apache-2.0 (see [LICENSE-CODE](LICENSE-CODE)).

- Keep changes focused, and say which chapter a change to `code/` relates to, because the book quotes the code.
- If you change code that a chapter listing quotes, update the listing in the same pull request or say in the PR that it needs updating.
- CI builds the PDFs and the web reader and runs basic checks on `code/implementation`. Run `make check` before you push.

Issues labelled `good first issue` are a good place to start.

### Add or fix an exercise

Every chapter ends with three to five exercises, and the *Implementation & Operations* chapters include labs that run against the companion code. They are kept in one YAML file per chapter, `exercises/<book>/<CHAPTER-ID>.yml` (for example `exercises/governance/GOV-4.yml`); the format is described in [exercises/README.md](exercises/README.md). The PDFs and the web reader are both generated from these files, so never edit the generated copies in `latex/<book>/exercises/` or `web/data/exercises.json`.

To fix a wrong answer, add a hint or write a new exercise:

1. Edit the chapter's YAML file. A new exercise takes the next free id for the chapter (`gov-4-ex6` after `gov-4-ex5`). Put every input the reader needs in the prompt, and check the answer against the current chapter text and the primary source.
2. For a lab, run its `run` command yourself from a clean checkout, before and after making the change the answer describes.
3. Run `make exercises`. It validates every file and regenerates the chapter Exercises sections, the Answers appendix of each book and the web reader's data. Commit the YAML and the regenerated files together; `make check` (and CI) fails if they are out of step. It needs `pip install pyyaml jsonschema markdown-it-py`.

If you do not use git, open an issue with the exercise text or the correction, and a maintainer will make the change and credit you. Practitioners' anonymised scenarios are especially welcome: see [exercises/README.md](exercises/README.md#practitioners-scenarios-are-especially-welcome). Issues labelled `exercises` list specific gaps.

### Suggest a tool

Each book names open-source tools that help implement its controls, in Tooling boxes in the chapters, in a "Tools and Open-Source Projects" appendix, and on the web reader's Tools page. All three are generated from or checked against [`tools.yml`](tools.yml). To suggest a tool, or correct an entry (a licence change, a project that has been archived, a status that has moved on), use the **Suggest a tool** issue form. Say whether you are affiliated with the tool: affiliation does not rule a suggestion out, but we need to know.

If you edit `tools.yml` in a pull request, run `make tools` to regenerate the appendices and `make check` to validate the file and the Tooling boxes. Esploro Group, which publishes the series, also publishes some of the tools listed; `scripts/tools.py` checks that they are marked and are never listed without an alternative.

### Control ids

The controls a chapter specifies (Chapter 9 of *Governance & Risk* so far) each carry a stable id, such as `GBD-GOV9-TXN-LIMITS`, set with `\controlid{<id>}{<objective>}` straight after the control's `\subsection` heading. The second argument is the control objective from `tools.yml`. [`controls/uk.yml`](controls/uk.yml) and the web reader's Controls page are generated from these markers: never edit them by hand. After changing a control section, run `make controls` and commit the result; `make check` fails if the catalogue and the book drift.

An id never changes once published. Rename or reword the section freely and keep its id. If a control is split, keep the id on the part that keeps its meaning and give the new part a new id. If a control is removed, `make controls` moves its id to `retired:`, and it cannot be reused.

### New case studies

Each book has worked case studies (a payment agent and a KYC agent in the UK volume). New ones are welcome where they show something the existing ones do not: a different product, a different failure, a different regulatory angle.

Open a **Case-study proposal** issue first, with a short outline: the scenario, the agent's job, the regulatory requirements that bite, what goes wrong or what the governance has to show, and which books it touches. Case studies must be composite or fictional. Do not base one on an identifiable firm, incident or client.

### Become a jurisdiction editor

Each volume has a jurisdiction editor: a practitioner in that jurisdiction who looks after the volume's accuracy, finds verifiers and signs off chapters as verified. The role is described in [GOVERNANCE.md](GOVERNANCE.md#roles). The UK volume and all proposed volumes are currently looking for one.

Use the **Volunteer as jurisdiction editor** issue form. Tell us which jurisdiction, your relevant experience, how much time you can give, and how you want to be credited.

### Propose a new jurisdiction volume

The series is designed to grow by jurisdiction: each jurisdiction gets its own governance book plus annexes to the architecture and implementation books where its rules affect design. See [SERIES.md](SERIES.md). Proposals for several jurisdictions are already in [`proposals/`](proposals/).

To propose a new one, or to take forward an existing proposal, use the **New jurisdiction volume proposal** issue form, then follow the process in [GOVERNANCE.md](GOVERNANCE.md#proposing-a-new-volume).

## If you do not use git

You do not need git, GitHub pull requests or LaTeX to contribute.

1. Open an issue with the matching form (verification report, practitioner review, errata, case-study proposal, volume proposal, or jurisdiction editor). The forms ask for the information a maintainer needs.
2. Tick the sign-off box in the form. It is the same certificate and grant as the git sign-off described [below](#sign-off-and-publication-grant).
3. Tell us how you want to be credited: your name, or a role descriptor.
4. A maintainer makes the edit. The commit references your issue and carries a `Co-authored-by:` trailer with your GitHub account, so the history credits you as co-author. You are added to `contributors.yml` and, for verification, to the chapter's `verified_by` list.

If you want anonymous credit, the maintainer uses your GitHub no-reply address in the trailer, so your email address is not published, and the book prints only your role descriptor.

## If you do use git

1. Fork the repository and create a branch.
2. Make your change. For book text, edit `latex/<book>/chapters/` (`governance`, `architecture` or `implementation`). To build a PDF, run `make governance` (or `make architecture`, `make implementation`); it uses docker if you have no local TeX installation. See [BUILD.md](BUILD.md).
3. Add yourself to `contributors.yml`, or to `verified_by` in the ledger, and run `make credits` to regenerate the acknowledgements. If you changed `exercises/`, run `make exercises`.
4. Run `make check`.
5. Sign off every commit: `git commit -s`. This adds `Signed-off-by: Your Name <you@example.com>`. The DCO check fails on any commit without it.
6. Open a pull request and complete the checklist in the template.

## Sign-off and publication grant

Every commit must carry a `Signed-off-by` line. Contributions made through an issue form are signed off by ticking the box in the form, and the maintainer who makes the edit signs off the commit and links your issue.

**In plain language:** you confirm the contribution is yours to give (or is properly licensed), you keep your copyright, the contribution is published under the repository's licences, and Esploro Group Press may also publish it in any edition of the series, including paid print and ebook editions, always with credit to you.

**The exact grant.** By signing off, you agree to the following:

> By adding a `Signed-off-by` line to my commit, or by ticking the sign-off box in an issue form, I certify the Developer Certificate of Origin 1.1 set out below for my contribution. I also grant Esploro Group Press a perpetual, worldwide, non-exclusive, royalty-free licence to publish, adapt and distribute the contribution in any edition of the series, including paid print and ebook editions, with credit. I keep my copyright in the contribution.

The contribution is also licensed under the repository's licences: CC BY-NC-SA 4.0 for book text and content, Apache-2.0 for code (see the [README](README.md#licensing)).

**Developer Certificate of Origin 1.1** (from [developercertificate.org](https://developercertificate.org/)):

```
Developer Certificate of Origin
Version 1.1

Copyright (C) 2004, 2006 The Linux Foundation and its contributors.

Everyone is permitted to copy and distribute verbatim copies of this
license document, but changing it is not allowed.


Developer's Certificate of Origin 1.1

By making a contribution to this project, I certify that:

(a) The contribution was created in whole or in part by me and I
    have the right to submit it under the open source license
    indicated in the file; or

(b) The contribution is based upon previous work that, to the best
    of my knowledge, is covered under an appropriate open source
    license and I have the right under that license to submit that
    work with modifications, whether created in whole or in part
    by me, under the same open source license (unless I am
    permitted to submit under a different license), as indicated
    in the file; or

(c) The contribution was provided directly to me by some other
    person who certified (a), (b) or (c) and I have not modified
    it.

(d) I understand and agree that this project and the contribution
    are public and that a record of the contribution (including all
    personal information I submit with it, including my sign-off) is
    maintained indefinitely and may be redistributed consistent with
    this project or the open source license(s) involved.
```

If your employer has rights in your work (many employment contracts give them rights in work done in your job), make sure you are allowed to contribute before you sign off.

## Credit

- **Where.** Every book has an Acknowledgements chapter, grouped by role, and the web reader has a contributors page. Verified chapters list their verifiers under "Verified by".
- **Roles.** `author`, `series-editor`, `jurisdiction-editor`, `practitioner-reviewer`, `technical-reviewer`, `verifier`, `code`, `errata`, `illustration`, `translation`.
- **Source of truth.** [`contributors.yml`](contributors.yml) and the `verified_by` entries in the ledgers. `make credits` regenerates the acknowledgements from them.
- **By name or by role.** You can be credited by your name, with your affiliation if you want it shown, or anonymously by a role descriptor, for example "A model-risk lead at a UK bank". Set `credit_as` in `contributors.yml`, or say so in the issue form. With `credit_as` set, the book and web reader print only the descriptor.
- **What anonymous credit does not hide.** Your GitHub account is visible on any issue or pull request you open, and in the git history if you commit. If your participation itself must stay private, contact Esploro Group through [www.esploro.group](https://www.esploro.group) instead. The series editor can submit your contribution on your behalf and record you only by descriptor, once you have agreed to the grant above in writing.
- **Employer views.** The book states that contributors' views are their own and not those of their employers, and that a credit does not mean the contributor or their employer endorses the book.
- **Editions.** Credits are frozen into each edition when it is cut. If you contribute after that, you are credited in the next edition.

## Credit, and getting hired

- Accepted contributions are credited in the books and on the credits page (see **Credit** above), and merged pull requests also put you on the [org contributor wall](https://github.com/esploro-group).
- An [`integration` issue](https://github.com/search?q=org%3Aesploro-group+is%3Aissue+is%3Aopen+label%3Aintegration&type=issues) credits you on the walls of both projects it connects, and a no-code [`listing` issue](https://github.com/search?q=org%3Aesploro-group+is%3Aissue+is%3Aopen+label%3Alisting&type=issues) credits you once the list merges your entry. See [ways to contribute](https://github.com/esploro-group/.github/blob/main/notes/contributing-paths.md).
- Once you have a merged contribution, a complete GitHub profile and your own profile picture, add yourself to **[Esploro talent](https://github.com/esploro-group/talent)**, the hub where organisations find people for the new era of financial work. Your page links your merged pull requests as proof of work.

Contributions stay volunteer. Esploro doesn't broker work or take fees; organisations contact you directly.

## Style

- British English, plain and precise. Short sentences. No marketing language.
- Cite a primary source, with a URL, for every regulatory claim. If you are not sure of the current status of something, say so in the text or add it to the ledger's `claims_to_check`. Never guess a reference number, date or paragraph.
- Do not claim more than the text supports. The examples and case studies are illustrations, not reports of real deployments.
- LaTeX: use the callout environments in `latex/common/preamble.tex` (`keypoint`, `warning`, `regulatoryref`, `actionitem`) and keep chapters building with `make <book>`.
