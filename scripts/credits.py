#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate the credits for Governed by Design.

Reads contributors.yml, series.yml and verification/**/*.yml and writes:

    latex/common/acknowledgements.tex   printed in the front matter of every book
    web/data/contributors.json          read by the web reader

Usage:
    python3 scripts/credits.py           # validate and regenerate both files
    python3 scripts/credits.py --check   # validate; fail if either file is stale

Do not edit the generated files by hand: edit contributors.yml (or a
ledger's verified_by) and run `make credits`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import gbd_data as d

TEX_OUT = d.ROOT / "latex" / "common" / "acknowledgements.tex"
JSON_OUT = d.ROOT / "web" / "data" / "contributors.json"

# Order and headings for the role groups.
ROLES = [
    ("author", "Author", "Authors"),
    ("series-editor", "Series editor", "Series editors"),
    ("jurisdiction-editor", "Jurisdiction editor", "Jurisdiction editors"),
    ("practitioner-reviewer", "Practitioner reviewer", "Practitioner reviewers"),
    ("technical-reviewer", "Technical reviewer", "Technical reviewers"),
    ("verifier", "Verifier", "Verifiers"),
    ("code", "Code", "Code"),
    ("errata", "Errata", "Errata"),
    ("illustration", "Illustration", "Illustration"),
    ("translation", "Translation", "Translation"),
]
ROLE_LABEL = {r: one for r, one, _ in ROLES}

TEX_SPECIALS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def _is_hangul(ch: str) -> bool:
    o = ord(ch)
    return 0xAC00 <= o <= 0xD7A3 or 0x1100 <= o <= 0x11FF or 0x3130 <= o <= 0x318F


def tex(text) -> str:
    """Escape text for pdflatex. Runs of Hangul are set with CJKutf8 (see \\hangul in preamble.tex)."""
    out, run = [], []
    for ch in str(text):
        if _is_hangul(ch):
            run.append(ch)
            continue
        if run:
            out.append(r"\hangul{" + "".join(run) + "}")
            run = []
        out.append(TEX_SPECIALS.get(ch, ch))
    if run:
        out.append(r"\hangul{" + "".join(run) + "}")
    return "".join(out)


def person_tex(p: dict) -> str:
    out = tex(d.display_name(p))
    if p.get("affiliation") and not p.get("credit_as"):
        out += f" ({tex(p['affiliation'])})"
    return out


def contributor_line(c: dict) -> str:
    line = person_tex(c)
    scope = []
    if c.get("chapters"):
        scope.append(", ".join(tex(ch) for ch in sorted(c["chapters"], key=d.chapter_sort_key)))
    if scope:
        line += " --- " + "; ".join(scope)
    return line


def verified_entries(ledgers):
    """Per volume: chapters with at least one entry in verified_by."""
    out: dict[str, list[dict]] = {}
    for _, led in ledgers:
        if not led["verified_by"]:
            continue
        out.setdefault(led["volume"], []).append(
            {
                "chapter": led["chapter"],
                "book": led["book"],
                "title": led["title"],
                "status": led["status"],
                "law_as_at": led["law_as_at"],
                "verified_by": [
                    {
                        "display": d.display_name(v),
                        "github": None if v.get("credit_as") else v.get("github"),
                        "role": v["role"],
                        "date": v["date"],
                    }
                    for v in sorted(led["verified_by"], key=lambda v: (v["date"], d.verifier_key(v)))
                ],
            }
        )
    return out


def render_tex(series: dict, contributors: list, verified: dict) -> str:
    L = [
        "% GENERATED FILE: do not edit by hand.",
        "% Source: contributors.yml and verification/**/*.yml",
        "% Regenerate with: make credits",
        "\\chapter*{Acknowledgements}",
        "\\addcontentsline{toc}{chapter}{Acknowledgements}",
        "",
        "\\textit{" + tex(series["series"]) + "} is written in the open. "
        "Practitioners and engineers check its chapters against primary sources, "
        "review them against how regulated firms actually work, and fix what is wrong. "
        "The people below are credited for that work, by name or, where they asked for it, "
        "by a role descriptor. "
        "Contributors' views are their own and not those of their employers, and inclusion "
        "here does not mean that a contributor or their employer endorses this book.",
        "",
    ]
    for role, one, many in ROLES:
        people = [c for c in contributors if role in c["roles"]]
        if not people:
            continue
        people.sort(key=lambda c: d.display_name(c).lower())
        L.append(f"\\section*{{{many if len(people) > 1 else one}}}")
        L.append("\\begin{itemize}")
        for c in people:
            L.append(f"  \\item {contributor_line(c)}")
        L.append("\\end{itemize}")
        L.append("")
    L.append("\\section*{Verified by}")
    if not verified:
        L.append(
            "No chapter of this edition has yet been verified against its primary sources. "
            "Each chapter's verification ledger, sources and open questions are in the "
            "\\texttt{verification/} directory of the source repository. "
            "To help, see \\texttt{CONTRIBUTING.md}."
        )
    else:
        L.append(
            "The following chapters have been checked against the primary sources listed in "
            "their verification ledgers. The status shown is the chapter's status at the time "
            "this edition was produced."
        )
        for vol in series["volumes"]:
            entries = verified.get(vol["id"])
            if not entries:
                continue
            L.append(f"\\subsection*{{{tex(vol['title'])}}}")
            L.append("\\begin{description}")
            for e in entries:
                names = "; ".join(
                    f"{tex(v['display'])} ({tex(ROLE_LABEL.get(v['role'], v['role']).lower())}, {tex(v['date'])})"
                    for v in e["verified_by"]
                )
                L.append(
                    f"  \\item[{tex(e['chapter'])}] {tex(e['title'])} [{tex(e['status'])}]: {names}"
                )
            L.append("\\end{description}")
    L.append("")
    return "\n".join(L)


def render_json(series: dict, contributors: list, verified: dict) -> str:
    people = []
    for c in contributors:
        anon = bool(c.get("credit_as"))
        people.append(
            {
                "display": d.display_name(c),
                "anonymous": anon,
                "github": None if anon else c.get("github"),
                "name": None if anon else c.get("name"),
                "affiliation": None if anon else c.get("affiliation"),
                "roles": c["roles"],
                "volumes": c.get("volumes") or [],
                "chapters": sorted(c.get("chapters") or [], key=d.chapter_sort_key),
            }
        )
    people.sort(key=lambda p: ([r for r, _, _ in ROLES].index(p["roles"][0]), p["display"].lower()))
    doc = {
        "_generated": "GENERATED by scripts/credits.py from contributors.yml and verification/**/*.yml. Do not edit.",
        "series": series["series"],
        "publisher": series["publisher"],
        "roles": [{"id": r, "label": one, "plural": many} for r, one, many in ROLES],
        "contributors": people,
        "verified": verified,
    }
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="fail if the generated files are out of date")
    args = ap.parse_args()

    series, errors = d.load_series()
    volume_ids = {v["id"] for v in series["volumes"]} if not errors else set()
    contributors, c_errors = d.load_contributors(volume_ids)
    ledgers, l_errors = d.load_ledgers(volume_ids)
    errors += c_errors + l_errors
    if errors:
        print("Validation failed:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1

    verified = verified_entries(ledgers)
    outputs = {
        TEX_OUT: render_tex(series, contributors, verified),
        JSON_OUT: render_json(series, contributors, verified),
    }

    stale = []
    for path, content in outputs.items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        if args.check:
            stale.append(d.rel(path))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print(f"wrote {d.rel(path)}")

    if stale:
        print("Out of date: " + ", ".join(stale), file=sys.stderr)
        print("Run `make credits` and commit the result.", file=sys.stderr)
        return 1
    if args.check:
        print(f"OK: credits up to date ({len(contributors)} contributor(s), {len(ledgers)} ledger file(s)).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
