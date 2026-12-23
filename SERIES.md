# Series architecture

How *Governed by Design* is organised so that it can grow to more jurisdictions and more books without rewriting what already exists. The machine-readable version is [`series.yml`](series.yml).

## Volumes and books

A **volume** is one jurisdiction's edition of the series. The first volume is **UK Banking**. A volume contains up to three books, matching the three audiences:

| Book | Audience | How much depends on the jurisdiction |
|---|---|---|
| ***Governance & Risk*** | Boards, CROs, compliance, audit | Almost all of it. Which regulators, which rules, who is accountable, what evidence a supervisor expects. Each jurisdiction gets its own governance book. |
| ***Architecture & Strategy*** | CTOs, architects | Little of it. Policy enforcement, kill switches, observability, privacy architecture and deployment are largely the same engineering problem everywhere. |
| ***Implementation & Operations*** | Engineers | Less still. Code, pipelines and runbooks are mostly jurisdiction-neutral. |

So the series is built as:

- **The core books.** One jurisdiction-neutral *Architecture & Strategy* and one jurisdiction-neutral *Implementation & Operations*, shared by every volume.
- **Per jurisdiction:**
  - a **governance book**, that jurisdiction's own *Governance & Risk*, written from its own primary sources;
  - a **jurisdiction annex to *Architecture & Strategy*** and a **jurisdiction annex to *Implementation & Operations***, covering only the places where that jurisdiction's rules change the architecture or the implementation. Examples are data residency and cross-border transfer rules, outsourcing and third-party registers, record-keeping and retention periods, explanation and notice duties for automated decisions, incident reporting deadlines, and resilience testing requirements.

An annex is short by design. If an annex grows past a few chapters, that is a sign the core book is missing a general pattern, and the pattern should move into the core.

## Where the UK volume stands

The UK volume was written before this structure existed, so its *Architecture & Strategy* and *Implementation & Operations* still mix UK-specific material into the general text. The plan is to move that material, over time, into a UK annex for each book. Those two books would then become the shared core. Until that is done, `latex/architecture` and `latex/implementation` serve as both the core and the UK annex. New volumes should not copy UK-specific passages from them. Cite the core chapter and put the jurisdiction's differences in the annex.

## Planned volumes

Each planned volume has a proposal in [`proposals/`](proposals/) and an entry in `series.yml` with `status: proposed`. None has a jurisdiction editor yet.

| id | Volume | Jurisdiction | Status | Proposal |
|---|---|---|---|---|
| `uk` | UK Banking | United Kingdom | draft | (current volume) |
| `eu` | EU Financial Services | European Union | proposed | [proposals/eu.md](proposals/eu.md) |
| `sg` | Singapore Financial Services | Singapore | proposed | [proposals/sg.md](proposals/sg.md) |
| `in` | India Banking and Financial Services | India | proposed | [proposals/in.md](proposals/in.md) |
| `us` | US Banking | United States | proposed | [proposals/us.md](proposals/us.md) |
| `hk` | Hong Kong Banking | Hong Kong SAR | proposed | [proposals/hk.md](proposals/hk.md) |
| `au` | Australian Financial Services | Australia | proposed | [proposals/au.md](proposals/au.md) |
| `ae` | UAE Financial Services (ADGM, DIFC, CBUAE) | United Arab Emirates | proposed | [proposals/ae.md](proposals/ae.md) |
| `kr` | Korean Financial Services | South Korea | proposed | [proposals/kr.md](proposals/kr.md) |
| `nz` | New Zealand Financial Services | New Zealand | proposed | [proposals/nz.md](proposals/nz.md) |

The UAE volume covers three regimes: the Central Bank of the UAE onshore, and the two financial free zones, ADGM (regulated by the FSRA) and DIFC (regulated by the DFSA).

Other jurisdictions can be proposed at any time; see [GOVERNANCE.md](GOVERNANCE.md#proposing-a-new-volume). A volume does not have to start with all three books. A governance book on its own, with annexes to follow, is a valid first step.

## Status values

Volumes and chapters move through these states. Chapter states are defined in [GOVERNANCE.md](GOVERNANCE.md#how-a-chapter-becomes-verified).

| Volume status | Meaning |
|---|---|
| `proposed` | A proposal exists. No jurisdiction editor yet. |
| `outline` | Accepted, with a jurisdiction editor. Chapter outline and ledgers being written. |
| `draft` | Every chapter has text. Verification has not finished. |
| `in-review` | Chapters are being verified. |
| `verified` | Every chapter is verified. |
| `published` | At least one edition has been cut. |

## Layout for a new volume

The UK volume keeps its current paths (`latex/governance`, `latex/architecture`, `latex/implementation`). New volumes use:

```
latex/vol-<id>/governance/            Governance & Risk        (copy of latex/_template/governance)
latex/vol-<id>/architecture-annex/    Architecture & Strategy annex       (copy of latex/_template/annex)
latex/vol-<id>/implementation-annex/  Implementation & Operations annex   (copy of latex/_template/annex)
verification/<id>/GOV-1.yml ...       ledgers for the governance book
verification/<id>/ARC-EU-1.yml ...    ledgers for the Architecture & Strategy annex (chapters ARC-EU-1, ARC-EU-2, ...)
verification/<id>/IMP-EU-1.yml ...    ledgers for the Implementation & Operations annex
proposals/<id>.md                     the proposal
```

### Chapter ids

Every chapter has an id made of its book's prefix and its number:

| Book | Book id | Prefix | Example |
|---|---|---|---|
| *Governance & Risk* | `governance` | `GOV` | `GOV-4` |
| *Architecture & Strategy* | `architecture` | `ARC` | `ARC-9` |
| *Implementation & Operations* | `implementation` | `IMP` | `IMP-10` |

A jurisdiction annex uses its parent book's prefix plus the volume id in capitals: chapter 7 of the EU annex to *Architecture & Strategy* is `ARC-EU-7`. A jurisdiction's own governance book uses `GOV`; its ledgers sit under `verification/<id>/`, so `verification/eu/GOV-4.yml` and `verification/uk/GOV-4.yml` do not clash. Introductions are not numbered and have no id.

In `series.yml`, an accepted volume lists its books like this:

```yaml
  - id: eu
    title: "EU Financial Services"
    jurisdiction: European Union
    status: outline
    jurisdiction_editor: some-login
    proposal: proposals/eu.md
    books:
      - { id: governance, slug: governance, prefix: GOV, title: "Governance & Risk", latex: latex/vol-eu/governance, chapters: 12 }
      - { id: architecture, slug: architecture-annex, prefix: ARC-EU, title: "Architecture & Strategy: EU annex", latex: latex/vol-eu/architecture-annex, chapters: 3 }
      - { id: implementation, slug: implementation-annex, prefix: IMP-EU, title: "Implementation & Operations: EU annex", latex: latex/vol-eu/implementation-annex, chapters: 2 }
```

`prefix` sets the chapter ids that `scripts/verification.py` expects: `<prefix>-1` to `<prefix>-<chapters>`. See [`latex/_template/README.md`](latex/_template/README.md) for how to start a volume from the skeleton.

## Shared material

- `latex/common/` holds the preamble, the glossary, the shared front matter (title, copyright and licence pages) and the generated acknowledgements. Every volume uses it.
- The glossary is shared. Add jurisdiction-specific acronyms to it rather than redefining terms per volume.
- Tools are series-wide. [`tools.yml`](tools.yml) lists the open-source tools that help implement each control objective, with the chapters they belong to; `scripts/tools.py` generates each book's tools appendix from it. A new volume adds its chapter ids to the entries that apply, and may add tools specific to its jurisdiction.
- Credits are series-wide. `contributors.yml` records which volumes each person worked on, and the "Verified by" section of the acknowledgements is grouped by volume.

## Future books

The three-audience structure is not fixed. A future book, for example one on insurance or on payments, follows the same pattern: a jurisdiction-neutral core where the subject allows it, with jurisdiction-specific material in its volume. Propose it in an issue first.
