# Volume proposals

*Governed by Design* began as a UK banking volume in three books:
*Governance & Risk*, *Architecture & Strategy* and *Implementation & Operations*. It will grow by
adding **volumes**: one per jurisdiction (EU, Singapore, India and so on), and later
volumes for other sectors (insurance, payments and e-money, asset management, capital
markets). This directory holds the proposal for each planned volume.

A proposal is not a draft of the book. It is the case for a volume and a plan for it. It
sets out the scope, maps the regulation that applies, sketches a chapter outline and lists
the practitioners the volume needs. A proposal lets contributors check the plan before
anyone writes chapters, and it is where a jurisdiction editor starts.

## Current proposals

| Volume | File | Status |
|---|---|---|
| EU Financial Services | [eu.md](eu.md) | proposed |
| Singapore | [sg.md](sg.md) | proposed |
| India | [in.md](in.md) | proposed |
| United States | [us.md](us.md) | proposed |
| Hong Kong | [hk.md](hk.md) | proposed |
| Australia | [au.md](au.md) | proposed |
| United Arab Emirates | [ae.md](ae.md) | proposed |
| South Korea | [kr.md](kr.md) | proposed |
| New Zealand | [nz.md](nz.md) | proposed |

Volume status is recorded in `series.yml` at the repository root. A volume moves through
these statuses: `proposed`, `outline`, `draft`, `in-review`, `verified`, `published`.

## What a proposal contains

Every proposal follows the same six sections, so that volumes can be compared side by side.

1. **Scope.** Which firms and sectors the volume covers, and why the jurisdiction matters
   for AI agents in finance.
2. **Regulatory map as at a stated date.** The primary instruments and guidance on AI,
   model risk, outsourcing and third parties, operational resilience, data protection,
   consumer protection and accountability. Each entry gives the issuing body, the official
   reference, the date and a URL to the primary source (the regulator, legislature or
   official gazette, not a law-firm summary). Anything not yet confirmed against the
   primary source is marked **unverified**.
3. **Proposed chapter outline.** This mirrors *Governance & Risk*. It keeps the
   jurisdiction-neutral chapters and replaces the UK-specific chapters (GOV-2, GOV-4 to GOV-8 and
   parts of GOV-3, GOV-13 and GOV-15) with local equivalents. It also lists the jurisdiction annexes
   that *Architecture & Strategy* and *Implementation & Operations* would need (chapter
   ids such as `ARC-EU-1` and `IMP-EU-1`).
4. **What carries over unchanged** from the UK volume, and what does not.
5. **Practitioners wanted.** The concrete roles the volume needs, and the profile of the
   jurisdiction editor.
6. **First good issues.** Small, well-scoped tasks that a newcomer can pick up.

## Ground rules for proposals

- **Primary sources only.** Every regulatory claim needs a URL to the issuing body's own
  site or the official legislation database. Secondary sources can help you find things,
  but cite the primary.
- **Never invent a reference.** If you cannot confirm a reference number, date, paragraph
  or current status, write **unverified** and say what is uncertain. An honest gap helps
  more than a confident error.
- **Date the map.** Each regulatory map states the date it is correct as at ("as at
  December 2026"). Regulation changes. Consultations become final, deadlines move and
  guidance is withdrawn.
- **No legal advice.** Proposals and volumes describe regulation so that practitioners
  can design governance. They are not legal advice to any firm.
- **Personal views.** Practitioners contribute in a personal capacity. Their views are
  their own, not their employer's.
- **Style.** British English, plain and precise, with no marketing tone.

## How a proposal becomes an outline

1. **Proposal (`status: proposed`).** A proposal file is merged here and the volume is
   listed in `series.yml`. A roadmap issue titled `Volume proposal: <jurisdiction>` tracks
   it.
2. **Map verified.** Practitioners work through the regulatory map entry by entry. They
   open each primary source, confirm the reference, date and status, and remove the
   **unverified** markers or correct the entry. Each verification is a small pull request.
3. **Jurisdiction editor appointed.** Someone with working knowledge of the jurisdiction's
   financial regulation volunteers to edit the volume. They are recorded in `series.yml`
   (`jurisdiction_editor`) and in `contributors.yml` with the `jurisdiction-editor` role.
   A volume does not move past `proposed` without an editor.
4. **Outline agreed (`status: outline`).** The editor turns section 3 of the proposal into
   a chapter-by-chapter outline. Each chapter gets a one-paragraph synopsis and a list of
   the primary sources it will rely on. The editor also creates one verification ledger
   per chapter under `verification/<volume>/` (for example `verification/sg/GOV-4.yml`),
   using the shape in [CONTRIBUTING.md](../CONTRIBUTING.md). The outline is reviewed in a pull
   request by at least two practitioners from the jurisdiction. Where possible, one of
   them works in risk or compliance and one is a lawyer.
5. **Drafting (`status: draft`).** Chapters are written in LaTeX under the volume's own
   directory. Jurisdiction-neutral chapters are adapted from the UK volume rather than
   rewritten.
6. **Review, verification and publication.** These follow the same process as the UK
   volume: practitioner review, a claim-by-claim check against the verification ledger,
   and then `verified` and `published`.

## How to propose a new volume

Anyone can propose a jurisdiction or sector volume. You do not need to be an expert to
start one. A good proposal shows a practitioner exactly what to check.

1. **Open an issue** titled `Volume proposal: <jurisdiction or sector>`. In two or three
   sentences, say why the volume is needed and who it is for. This lets others say they are
   interested, and stops two people writing the same proposal.
2. **Copy the structure** of an existing proposal (for example [sg.md](sg.md)) into
   `proposals/<id>.md`. For a jurisdiction, use the ISO 3166-1 alpha-2 code (`ca`, `jp`,
   `ch`, `za`, `br` and so on). For a sector volume, use a short slug (`insurance`,
   `payments`, `asset-management`, `capital-markets`).
3. **Fill in the regulatory map.** Fill it as far as you can, citing primary sources and
   marking the rest **unverified**. A partial map with honest markers is a good first pull
   request.
4. **Add the volume to `series.yml`** with `status: proposed` and `proposal:
   proposals/<id>.md`, in the same pull request or a follow-up one.
5. **Sign off your commits** (`git commit -s`). The DCO sign-off and the licence terms are
   explained in [CONTRIBUTING.md](../CONTRIBUTING.md).

### Sector volumes

A sector volume covers AI agents in a part of finance other than banking. It has its own
risks and rules, for example:

- **Insurance**: underwriting and claims automation, pricing fairness, and conduct rules
  such as the EU Insurance Distribution Directive or the IAIS application papers.
- **Payments and e-money**: payment initiation by agents, strong customer
  authentication, safeguarding, fraud liability and reimbursement rules.
- **Asset management**: portfolio construction and research agents, suitability, best
  execution and fund-governance oversight of delegated AI.
- **Capital markets**: algorithmic trading controls, market-abuse surveillance and
  research and disclosure obligations.

A sector proposal follows the same six sections. In section 2 it maps the sector's rules,
for one jurisdiction or for several, and it says which home jurisdiction is the baseline.
In section 3 it says which *Governance & Risk* chapters carry over and which sector chapters replace
them (for example, "Underwriting model governance" in place of GOV-4 for insurance).

## Credit

Everyone who contributes to a proposal is credited in `contributors.yml` and, when the
volume is published, in its acknowledgements. You can be credited by name, or by an
anonymous role descriptor such as "a model-risk lead at a Singapore bank".
