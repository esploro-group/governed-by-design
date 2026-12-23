<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/esploro-group/.github/main/profile/assets/wordmark-dark.png">
    <img src="https://raw.githubusercontent.com/esploro-group/.github/main/profile/assets/wordmark-light.png" alt="Esploro Group" width="300">
  </picture>
</p>

<h1 align="center">Governed by Design</h1>

<p align="center"><b>How to build AI agents a regulated bank can actually run.</b><br>
An open book series from Esploro Group Press, written in the open and checked by practitioners.</p>

<p align="center">
  <a href="https://esploro-group.github.io/governed-by-design/"><b>Read online</b></a> ·
  <a href="https://github.com/esploro-group/governed-by-design/releases/tag/uk-draft-2026-12"><b>Download the PDFs</b></a> ·
  <a href="https://github.com/esploro-group/governed-by-design/issues?q=is%3Aopen+label%3Apractitioner-wanted">Verify a chapter</a> ·
  <a href="https://github.com/esploro-group/governed-by-design/discussions">Discussions</a>
</p>

<p align="center">
  <a href="https://github.com/esploro-group/governed-by-design/actions/workflows/site.yml"><img alt="Reading site" src="https://github.com/esploro-group/governed-by-design/actions/workflows/site.yml/badge.svg"></a>
  <a href="https://github.com/esploro-group/governed-by-design/actions/workflows/checks.yml"><img alt="Checks" src="https://github.com/esploro-group/governed-by-design/actions/workflows/checks.yml/badge.svg"></a>
  <a href="https://github.com/esploro-group/governed-by-design/actions/workflows/code.yml"><img alt="Code" src="https://github.com/esploro-group/governed-by-design/actions/workflows/code.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="Text: CC BY-NC-SA 4.0" src="https://img.shields.io/badge/text-CC%20BY--NC--SA%204.0-14324f"></a>
  <a href="LICENSE-CODE"><img alt="Code: Apache-2.0" src="https://img.shields.io/badge/code-Apache--2.0-b79b52"></a>
</p>

---

Banks want AI agents that act: they move money, open accounts and answer customers. Regulators already have rules that apply to them, on model risk, operational resilience, outsourcing, data protection, consumer outcomes and senior-manager accountability. *Governed by Design* shows how to meet those rules in the design itself, from the board paper to the policy engine to the Kubernetes manifest, so that governance is something the platform enforces rather than a document written afterwards.

## Read the books

The **UK Banking** volume is a draft, with law and guidance as at December 2026. It has three books, each readable on its own:

| | Book | For | Read |
|---|---|---|---|
| 📘 | **Governance & Risk**<br><sub>15 chapters</sub> | Boards, CROs, compliance and internal audit | [Online](https://esploro-group.github.io/governed-by-design/governance) · [PDF](https://esploro-group.github.io/governed-by-design/downloads/governed-by-design-governance-and-risk.pdf) |
| 📗 | **Architecture & Strategy**<br><sub>19 chapters</sub> | CTOs, CIOs and enterprise architects | [Online](https://esploro-group.github.io/governed-by-design/architecture) · [PDF](https://esploro-group.github.io/governed-by-design/downloads/governed-by-design-architecture-and-strategy.pdf) |
| 📙 | **Implementation & Operations**<br><sub>23 chapters, plus [runnable code](code/implementation)</sub> | Software, ML and platform engineers | [Online](https://esploro-group.github.io/governed-by-design/implementation) · [PDF](https://esploro-group.github.io/governed-by-design/downloads/governed-by-design-implementation-and-operations.pdf) |

- **[Governance & Risk](latex/governance/chapters).** How PRA SS1/23 (model risk), operational resilience, SS2/21 and the critical third parties regime, UK GDPR after the Data (Use and Access) Act 2025, the Consumer Duty and SM&CR apply to agents. It covers control frameworks, audit evidence, and case studies of a payment agent and a KYC agent.
- **[Architecture & Strategy](latex/architecture/chapters).** It states each requirement as a control objective, then maps it to the UK rule. It covers policy enforcement, privacy, kill switches, MCP and A2A, observability, deployment, scaling and cost.
- **[Implementation & Operations](latex/implementation/chapters).** It has worked code and configuration for that architecture. The [companion code](code/implementation) runs offline with no API keys: Python services, a Java/Spring platform, OPA policies, Kubernetes manifests and Prometheus rules, all tested in CI.

The [online reader](https://esploro-group.github.io/governed-by-design/) has search, a glossary, quizzes, and exercises at the end of every chapter. Every chapter shows its verification status and the primary sources it relies on. The online reader and the PDF links above always carry the latest draft; [tagged drafts](https://github.com/esploro-group/governed-by-design/releases) stay fixed for citing.

> **This is a draft.** No chapter has yet been independently verified. It may contain errors of law, fact or practice, and it is not legal or regulatory advice.

## Do the exercises

Every chapter ends with three to five exercises, 244 in all: scenarios, calculations, design reviews and reflections at foundation, practitioner and advanced level, each with a model answer or marking guide, and most with hints. The 27 labs in *Implementation & Operations* are hands-on changes to the companion code.

- **In the PDFs**, the exercises are at the end of each chapter, and the hints and answers are in an "Answers to Exercises" appendix at the back of each book, so you can try first.
- **In the [online reader](https://esploro-group.github.io/governed-by-design/)**, the exercises are at the end of each chapter page, with the hints and answer behind "Show hint" and "Show answer" buttons. Each book also has an exercises page listing the chapters, for example [Governance & Risk exercises](https://esploro-group.github.io/governed-by-design/governance/exercises).
- **The labs** link to the code they use and run offline, with no API keys. To run them without installing anything, open the repository in GitHub Codespaces:

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/esploro-group/governed-by-design?quickstart=1)

The codespace comes with Python, Java 21, Node, OPA and kubectl, and every lab works without API keys. To set up locally instead:

```bash
git clone https://github.com/esploro-group/governed-by-design && cd governed-by-design
cd code/implementation/python && pip install -r requirements-dev.txt && pytest -q   # the services
cd .. && opa test policies config/jurisdictions/uk.yaml -v                          # the policies
cd java && ./gradlew test                                                            # the platform
```

## Help verify it

The series is checked by the people who do this work. Every chapter has a **verification ledger** ([`verification/uk/`](verification/uk)) listing its primary sources and the specific claims to check. Every chapter also has an [open issue](https://github.com/esploro-group/governed-by-design/issues?q=is%3Aopen+label%3Averification) naming the practitioner it needs, for example "UK model-risk practitioner (SS1/23)", "MLRO or financial-crime practitioner" or "payments architect at a UK bank".

A chapter becomes **verified** after two independent checks, at least one by someone working in that jurisdiction ([GOVERNANCE.md](GOVERNANCE.md)).

| You are | Start here |
|---|---|
| In compliance, model risk, legal, risk or audit | [Verify a chapter](https://github.com/esploro-group/governed-by-design/issues?q=is%3Aopen+label%3Apractitioner-wanted). You don't need git: fill in the form, and a maintainer makes the edit with you credited |
| A bank engineer or architect | [Practitioner review](https://github.com/esploro-group/governed-by-design/issues/new?template=practitioner-review.yml): does this match how it works in a real bank? |
| A developer | [Good first issues](https://github.com/esploro-group/governed-by-design/issues?q=is%3Aopen+label%3A%22good+first+issue%22): code, LaTeX and the web reader |
| Someone who spotted a mistake | [Report an error](https://github.com/esploro-group/governed-by-design/issues/new?template=errata.yml), of any size |
| Able to lead a jurisdiction | [Volunteer as jurisdiction editor](https://github.com/esploro-group/governed-by-design/issues/new?template=jurisdiction-editor.yml) |

Read [CONTRIBUTING.md](CONTRIBUTING.md) before your first contribution, and the [welcome post](https://github.com/esploro-group/governed-by-design/discussions/129) for how to get the most out of taking part.

## More jurisdictions

The *Architecture & Strategy* and *Implementation & Operations* books are written to serve every jurisdiction. Each new volume adds its own *Governance & Risk* book, plus annexes where local rules change the design ([SERIES.md](SERIES.md)).

| Volume | Status | Anchor texts | |
|---|---|---|---|
| 🇬🇧 United Kingdom | **Draft** | SS1/23, PS21/3, SS2/21 and CTP, UK GDPR and DUAA 2025, Consumer Duty, SM&CR | [Needs an editor](https://github.com/esploro-group/governed-by-design/issues/90) |
| 🇪🇺 European Union | Proposed | AI Act as amended in 2026, DORA, EBA outsourcing, GDPR | [Proposal](proposals/eu.md) · [#1](https://github.com/esploro-group/governed-by-design/issues/1) |
| 🇸🇬 Singapore | Proposed | MAS Guidelines on AI Risk Management, FEAT, TRM | [Proposal](proposals/sg.md) · [#6](https://github.com/esploro-group/governed-by-design/issues/6) |
| 🇮🇳 India | Proposed | RBI Model Risk Management Guidance 2026, FREE-AI, DPDP | [Proposal](proposals/in.md) · [#11](https://github.com/esploro-group/governed-by-design/issues/11) |
| 🇺🇸 United States | Proposed | SR 26-2, the interagency third-party guidance, state AI laws | [Proposal](proposals/us.md) · [#16](https://github.com/esploro-group/governed-by-design/issues/16) |
| 🇭🇰 Hong Kong | Proposed | HKMA ART framework, SFC circulars, PDPO | [Proposal](proposals/hk.md) · [#21](https://github.com/esploro-group/governed-by-design/issues/21) |
| 🇦🇺 Australia | Proposed | APRA CPS 230 and CPS 234, the AI letter, Privacy Act ADM duty | [Proposal](proposals/au.md) · [#26](https://github.com/esploro-group/governed-by-design/issues/26) |
| 🇦🇪 UAE | Proposed | CBUAE, DFSA and DIFC Regulation 10, ADGM | [Proposal](proposals/ae.md) · [#31](https://github.com/esploro-group/governed-by-design/issues/31) |
| 🇰🇷 South Korea | Proposed | AI Basic Act, FSC AI Guidelines, PIPA automated-decision rights, responsibility map | [Proposal](proposals/kr.md) · [#206](https://github.com/esploro-group/governed-by-design/issues/206) |
| 🇳🇿 New Zealand | Proposed | Deposit Takers Act standards, BS11, CoFI, Privacy Act 2020 | [Proposal](proposals/nz.md) · [#207](https://github.com/esploro-group/governed-by-design/issues/207) |

The anchor texts are mapped in each proposal; some are still marked unverified there. Sector volumes on [insurance](https://github.com/esploro-group/governed-by-design/issues/36), [payments](https://github.com/esploro-group/governed-by-design/issues/37) and [capital markets](https://github.com/esploro-group/governed-by-design/issues/38) are proposed too. A volume moves forward when it has a jurisdiction editor and two practitioners to review its outline.

## Credits

Credit is printed in the book, not just kept in git history. Everyone whose contribution is accepted is named in the acknowledgements of every book and on the [credits page](https://esploro-group.github.io/governed-by-design/credits). That covers authors, editors, verifiers, reviewers and contributors of code, errata, illustrations and translations.

- **Verified chapters** list their verifiers by name under "Verified by".
- **Anonymous credit:** if your employer prefers it, you can be credited by role, for example "a model-risk lead at a UK bank". Contributors' views are their own.
- **How credits are recorded:** credits come from [`contributors.yml`](contributors.yml) and each ledger's `verified_by`. They are frozen into each edition when it is cut.

- **Get hired for it:** merged contributors can add themselves to [Esploro talent](https://github.com/esploro-group/talent), where organisations find people who have shipped esploro-group work.

## Licence

The book text is [CC BY-NC-SA 4.0](LICENSE) and the code is [Apache-2.0](LICENSE-CODE).

Contributors keep their copyright. By signing off a commit, they grant Esploro Group Press the right to publish their contribution in any edition of the series, including paid print and ebook editions, with credit (see [CONTRIBUTING.md](CONTRIBUTING.md#sign-off-and-publication-grant)).

## Build it yourself

`make all` builds the three PDFs into `build/`. It uses docker if TeX isn't installed. `make check` runs what CI checks. The web reader lives in [`web/`](web) (`npm ci && npm run build:content && npm run dev`). [BUILD.md](BUILD.md) has the details and the repository layout.

---

<sub>Published by <a href="https://www.esploro.group">Esploro Group Press</a>, the publishing imprint of Esploro Group. Questions go to <a href="https://github.com/esploro-group/governed-by-design/discussions">Discussions</a>. Anything you'd rather not raise in public, such as arranging anonymous credit, can go through <a href="https://www.esploro.group">www.esploro.group</a>.</sub>
