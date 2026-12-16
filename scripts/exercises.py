#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate the chapter exercises, print a coverage table, and generate
the PDF and web versions.

Every file at exercises/<book>/<CHAPTER-ID>.yml is checked against
exercises/schema.json and against these rules:

- the file name, `chapter` and `book` agree, and the chapter exists as
  latex/<book>/chapters/<CHAPTER-ID>.tex;
- every exercise id is unique across the series and starts with the
  chapter id in lower case (gov-4-ex1 belongs to GOV-4);
- every `lab.path` exists in the repository.

Generated files (with --write or --check):

    latex/<book>/exercises/<CHAPTER-ID>.tex  "Exercises" section printed at
                                             the end of each chapter
    latex/<book>/exercises/answers.tex       "Answers to Exercises" appendix
    web/data/exercises.json                  read by the web reader

Do not edit the generated files by hand: edit exercises/<book>/<ID>.yml
and run `make exercises`.

Usage:
    python3 scripts/exercises.py --write      # validate (strict), regenerate
    python3 scripts/exercises.py --check      # validate (strict), fail if a
                                              # generated file is stale
    python3 scripts/exercises.py              # validate, print a text table
    python3 scripts/exercises.py --markdown   # validate, print a Markdown table
    python3 scripts/exercises.py --quiet      # validate only
    python3 scripts/exercises.py --strict     # also fail if a chapter has
                                              # no file, or fewer than 3 or
                                              # more than 5 exercises

Exit status is 1 if any file is invalid (or, with --strict, if coverage
is incomplete).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter

import gbd_data as d

EXERCISES_DIR = d.ROOT / "exercises"
SCHEMA_FILE = EXERCISES_DIR / "schema.json"
BOOKS = list(d.BOOK_PREFIXES)  # governance, architecture, implementation
LEVELS = ["foundation", "practitioner", "advanced"]
MIN_PER_CHAPTER, MAX_PER_CHAPTER = 3, 5


def chapter_ids(book: str) -> list[str]:
    """Chapter ids that have a LaTeX file, in numeric order."""
    chapters = d.ROOT / "latex" / book / "chapters"
    ids = [p.stem for p in chapters.glob("*.tex") if d.CHAPTER_ID.match(p.stem)]
    return sorted(ids, key=lambda c: (len(c.split("-")), int(c.rsplit("-", 1)[1]), c))


def validate(schema: dict) -> tuple[dict[str, list], list[str]]:
    """Return ({chapter_id: [exercise, ...]}, [error, ...])."""
    errors: list[str] = []
    by_chapter: dict[str, list] = {}
    seen_ids: dict[str, str] = {}

    if not EXERCISES_DIR.is_dir():
        return by_chapter, [f"{d.rel(EXERCISES_DIR)}: directory missing"]

    for path in sorted(EXERCISES_DIR.rglob("*.y*ml")):
        where = d.rel(path)
        book = path.parent.name
        if path.parent.parent != EXERCISES_DIR or book not in BOOKS:
            errors.append(f"{where}: must be at exercises/<{'|'.join(BOOKS)}>/<CHAPTER-ID>.yml")
            continue
        try:
            data = d.load_yaml(path)
        except Exception as exc:  # yaml.YAMLError and friends
            errors.append(f"{where}: YAML error: {exc}")
            continue

        problems = d.schema_errors(data, schema)
        errors.extend(f"{where}: {p}" for p in problems)
        if not isinstance(data, dict):
            continue

        chapter = data.get("chapter")
        if chapter != path.stem:
            errors.append(f"{where}: chapter '{chapter}' does not match the file name '{path.stem}'")
        if data.get("book") != book:
            errors.append(f"{where}: book '{data.get('book')}' does not match the directory '{book}'")
        m = d.CHAPTER_ID.match(str(chapter or ""))
        if m and d.BOOK_PREFIXES.get(book) != m.group("book"):
            errors.append(f"{where}: chapter '{chapter}' does not belong to book '{book}'")
        tex = d.ROOT / "latex" / book / "chapters" / f"{chapter}.tex"
        if chapter and not tex.is_file():
            errors.append(f"{where}: no chapter file {d.rel(tex)}")

        exercises = data.get("exercises") or []
        by_chapter[str(chapter)] = exercises
        prefix = f"{str(chapter).lower()}-ex"
        for i, ex in enumerate(exercises):
            if not isinstance(ex, dict):
                continue
            ex_id = ex.get("id", f"#{i}")
            if ex_id in seen_ids:
                errors.append(f"{where}: duplicate exercise id '{ex_id}' (also in {seen_ids[ex_id]})")
            else:
                seen_ids[ex_id] = where
            if isinstance(ex_id, str) and not re.fullmatch(re.escape(prefix) + r"[0-9]+", ex_id):
                errors.append(f"{where}: exercise id '{ex_id}' should look like '{prefix}<n>'")
            lab = ex.get("lab")
            if isinstance(lab, dict) and isinstance(lab.get("path"), str):
                target = d.ROOT / lab["path"]
                if not target.exists():
                    errors.append(f"{where}: {ex_id}: lab.path '{lab['path']}' does not exist")
    return by_chapter, errors


def coverage_rows(by_chapter: dict[str, list]):
    for book in BOOKS:
        for ch in chapter_ids(book):
            exs = [e for e in by_chapter.get(ch, []) if isinstance(e, dict)]
            levels = Counter(e.get("level") for e in exs)
            types = Counter(e.get("type") for e in exs)
            minutes = sum(e.get("minutes", 0) for e in exs if isinstance(e.get("minutes"), int))
            yield {
                "book": book,
                "chapter": ch,
                "count": len(exs),
                "levels": "/".join(str(levels.get(lv, 0)) for lv in LEVELS),
                "labs": types.get("lab", 0),
                "minutes": minutes,
                "types": ", ".join(f"{t}" + (f" x{n}" if n > 1 else "") for t, n in sorted(types.items())),
            }


def coverage_errors(rows) -> list[str]:
    out = []
    for r in rows:
        if r["count"] == 0:
            out.append(f"{r['chapter']}: no exercises")
        elif not MIN_PER_CHAPTER <= r["count"] <= MAX_PER_CHAPTER:
            out.append(f"{r['chapter']}: {r['count']} exercises (want {MIN_PER_CHAPTER}-{MAX_PER_CHAPTER})")
    return out


def print_text(rows) -> None:
    head = f"{'Chapter':<9} {'Ex':>3} {'F/P/A':>7} {'Labs':>4} {'Min':>5}  Types"
    print(head)
    print("-" * len(head))
    for r in rows:
        print(f"{r['chapter']:<9} {r['count']:>3} {r['levels']:>7} {r['labs']:>4} {r['minutes']:>5}  {r['types']}")


def print_markdown(rows) -> None:
    print("| Chapter | Exercises | Foundation / Practitioner / Advanced | Labs | Minutes | Types |")
    print("|---|---:|:-:|---:|---:|---|")
    for r in rows:
        print(f"| {r['chapter']} | {r['count']} | {r['levels']} | {r['labs']} | {r['minutes']} | {r['types']} |")


# ---------------------------------------------------------------------------
# Generated output: LaTeX for the PDFs, JSON for the web reader
# ---------------------------------------------------------------------------

JSON_OUT = d.ROOT / "web" / "data" / "exercises.json"
REPO_URL = "https://github.com/esploro-group/governed-by-design"
CODESPACES_URL = "https://codespaces.new/esploro-group/governed-by-design?quickstart=1"
BOOK_TITLES = {
    "governance": "Governance & Risk",
    "architecture": "Architecture & Strategy",
    "implementation": "Implementation & Operations",
}
TYPE_LABELS = {
    "scenario": "Scenario", "checklist": "Checklist", "design": "Design", "lab": "Lab",
    "reflection": "Reflection", "calculation": "Calculation", "matching": "Matching",
}
TEX_HEADER = (
    "% Generated by scripts/exercises.py from {src}. Do not edit by hand:\n"
    "% edit the YAML and run `make exercises`.\n"
)


def gen_dir(book: str):
    return d.ROOT / "latex" / book / "exercises"


def chapter_title(book: str, chapter: str) -> str:
    tex = (d.ROOT / "latex" / book / "chapters" / f"{chapter}.tex").read_text(encoding="utf-8")
    m = re.search(r"\\chapter\{([^}]*)\}", tex)
    return m.group(1).replace("\\&", "&") if m else chapter


def chapter_number(chapter: str) -> int:
    return int(chapter.rsplit("-", 1)[1])


def ex_number(ex: dict) -> int:
    return int(ex["id"].rsplit("ex", 1)[1])


def ex_label(chapter: str, ex: dict) -> str:
    """'1.2' for gov-1-ex2."""
    return f"{chapter_number(chapter)}.{ex_number(ex)}"


def meta_parts(ex: dict) -> list[str]:
    return [ex["level"].capitalize(), f"about {ex['minutes']} minutes", TYPE_LABELS[ex["type"]].lower()]


def lab_url(path: str) -> str:
    kind = "tree" if (d.ROOT / path).is_dir() else "blob"
    return f"{REPO_URL}/{kind}/main/{path.rstrip('/')}"


def render_chapter_tex(book: str, chapter: str, exercises: list) -> str:
    from md_render import tex_escape, tex_text, tex_code_inline, to_latex, _code_block

    n = chapter_number(chapter)
    labs = [e for e in exercises if e["type"] == "lab"]
    out = [TEX_HEADER.format(src=f"exercises/{book}/{chapter}.yml")]
    out.append(f"\\section*{{Exercises}}\\label{{exercises:{chapter}}}")
    out.append("\\addcontentsline{toc}{section}{Exercises}")
    out.append("\\markright{Exercises}")
    out.append("")
    intro = (
        f"Try these before you look at the hints and model answers, which are in "
        f"\\hyperref[app:answers]{{Answers to Exercises}} at the back of the book "
        f"(page~\\pageref{{answers:{chapter}}}). Each prompt gives every input you need."
    )
    if labs:
        intro += (
            " The labs use the companion code in the book's repository. They run offline,"
            " with no API keys: open the repository in GitHub Codespaces"
            f" (\\url{{{CODESPACES_URL}}}), or locally in the dev container in"
            " \\texttt{.devcontainer/}."
        )
    out.append(intro)
    out.append("")
    for ex in exercises:
        label = ex_label(chapter, ex)
        is_lab = ex["type"] == "lab"
        env = "labbox" if is_lab else "exercisebox"
        kind = "Lab" if is_lab else "Exercise"
        out.append(f"\\begin{{{env}}}{{{kind} {label}\\quad {tex_text(ex['title'])}}}")
        out.append(f"\\phantomsection\\label{{ex:{ex['id']}}}%")
        sep = " \\textperiodcentered{} "
        meta = sep.join(tex_escape(p) for p in meta_parts(ex))
        out.append(f"\\exercisemeta{{{meta}}}")
        out.append(to_latex(ex["prompt"]).rstrip())
        if is_lab:
            lab = ex["lab"]
            out.append("")
            out.append("\\exercisefield{Companion code} "
                       f"\\href{{{lab_url(lab['path'])}}}{{{tex_code_inline(lab['path'])}}}\\par")
            out.append("\\exercisefield{Run from the repository root}\\par")
            out.append(_code_block(lab["run"]).rstrip())
            out.append(f"\\exercisefield{{Goal}} {to_latex(lab['goal']).strip()}\\par")
            if lab.get("requires"):
                out.append("\\exercisefield{Needs} " + ", ".join(tex_escape(r) for r in lab["requires"]) + "\\par")
            out.append("\\exercisefield{No local set-up} open the repository in GitHub Codespaces, "
                       f"\\url{{{CODESPACES_URL}}}\\par")
        refs = "; ".join(tex_escape(r) for r in ex["references"])
        foot = f"\\exercisefoot{{{refs}}}{{ans:{ex['id']}}}"
        if ex.get("credit"):
            foot += f"\\exercisecredit{{{tex_escape(ex['credit'])}}}"
        out.append("")
        out.append(foot)
        out.append(f"\\end{{{env}}}")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def render_answers_tex(book: str, by_chapter: dict[str, list]) -> str:
    from md_render import tex_escape, tex_text, to_latex

    out = [TEX_HEADER.format(src=f"exercises/{book}/*.yml")]
    out.append("\\chapter{Answers to Exercises}\\label{app:answers}")
    out.append("")
    out.append(
        "This appendix gives the hints and model answers for the exercises at the end of each chapter. "
        "Try an exercise first, then the hints, then the answer. "
        "For scenario, design and reflection exercises the answer is a marking guide: "
        "it lists what a strong answer covers, and it is not the only acceptable response. "
        "Where an answer depends on a regulatory text, check the primary source as well: "
        "the law is as at December 2026, and the chapters are still being verified."
    )
    out.append("")
    out.append(
        "The exercises are kept in \\texttt{exercises/} in the source repository. "
        "To report a wrong answer or suggest a better one, open an issue or a pull request "
        "(see \\texttt{CONTRIBUTING.md})."
    )
    out.append("")
    out.append("\\begin{exerciseanswers}")
    for chapter in chapter_ids(book):
        exs = [e for e in by_chapter.get(chapter, []) if isinstance(e, dict)]
        if not exs:
            continue
        n = chapter_number(chapter)
        title = tex_escape(chapter_title(book, chapter))
        out.append(f"\\section*{{Chapter {n}: {title}}}\\label{{answers:{chapter}}}")
        out.append(f"\\addcontentsline{{toc}}{{section}}{{Chapter {n}: {title}}}")
        out.append(f"\\markright{{Answers: Chapter {n}}}")
        out.append("")
        for ex in exs:
            kind = "Lab" if ex["type"] == "lab" else "Exercise"
            out.append(f"\\exanswerhead{{{kind} {ex_label(chapter, ex)}\\quad {tex_text(ex['title'])}}}"
                       f"{{ans:{ex['id']}}}{{ex:{ex['id']}}}")
            if ex.get("hints"):
                out.append("\\exanswerpart{Hints}")
                out.append("\\begin{itemize}")
                for h in ex["hints"]:
                    out.append("\\item " + to_latex(h).strip())
                out.append("\\end{itemize}")
            out.append("\\exanswerpart{Answer}")
            out.append(to_latex(ex["answer"]).rstrip())
            out.append("")
    out.append("\\end{exerciseanswers}")
    return "\n".join(out).rstrip() + "\n"


def render_json(by_chapter: dict[str, list]) -> str:
    from md_render import to_html, to_html_inline

    chapters = {}
    for book in BOOKS:
        for chapter in chapter_ids(book):
            exs = [e for e in by_chapter.get(chapter, []) if isinstance(e, dict)]
            if not exs:
                continue
            items = []
            for ex in exs:
                item = {
                    "id": ex["id"],
                    "label": ex_label(chapter, ex),
                    "type": ex["type"],
                    "title": ex["title"],
                    "level": ex["level"],
                    "minutes": ex["minutes"],
                    "prompt": to_html(ex["prompt"]),
                    "hints": [to_html_inline(h) for h in ex.get("hints") or []],
                    "answer": to_html(ex["answer"]),
                    "references": ex["references"],
                }
                if ex.get("credit"):
                    item["credit"] = ex["credit"]
                if ex.get("lab"):
                    lab = ex["lab"]
                    item["lab"] = {
                        "path": lab["path"],
                        "url": lab_url(lab["path"]),
                        "run": lab["run"],
                        "goal": to_html_inline(lab["goal"]),
                        "requires": lab.get("requires", []),
                    }
                items.append(item)
            chapters[chapter] = {
                "book": book,
                "number": chapter_number(chapter),
                "title": chapter_title(book, chapter),
                "path": f"/{book}/{chapter.lower()}",
                "minutes": sum(e["minutes"] for e in exs),
                "labs": sum(1 for e in exs if e["type"] == "lab"),
                "exercises": items,
            }
    data = {
        "_generated": "by scripts/exercises.py from exercises/; do not edit by hand, run `make exercises`",
        "codespaces": CODESPACES_URL,
        "books": {b: {"title": BOOK_TITLES[b], "chapters": [c for c in chapter_ids(b) if c in chapters]} for b in BOOKS},
        "chapters": chapters,
    }
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def generated_files(by_chapter: dict[str, list]) -> dict:
    """{path: content} for every generated file."""
    files = {}
    for book in BOOKS:
        for chapter in chapter_ids(book):
            exs = [e for e in by_chapter.get(chapter, []) if isinstance(e, dict)]
            if exs:
                try:
                    files[gen_dir(book) / f"{chapter}.tex"] = render_chapter_tex(book, chapter, exs)
                except ValueError as exc:
                    raise type(exc)(f"exercises/{book}/{chapter}.yml: {exc}") from exc
        files[gen_dir(book) / "answers.tex"] = render_answers_tex(book, by_chapter)
    files[JSON_OUT] = render_json(by_chapter)
    return files


def include_errors(by_chapter: dict[str, list]) -> list[str]:
    """Each book's main.tex must input every chapter's exercises and the answers."""
    errors = []
    for book in BOOKS:
        main_tex = (d.ROOT / "latex" / book / "main.tex").read_text(encoding="utf-8")
        wanted = [f"exercises/{c}" for c in chapter_ids(book) if by_chapter.get(c)] + ["exercises/answers"]
        for w in wanted:
            if not re.search(r"^\s*\\input\{" + re.escape(w) + r"\}", main_tex, re.M):
                errors.append(f"latex/{book}/main.tex: missing \\input{{{w}}}")
    return errors


def write_or_check(by_chapter: dict[str, list], check: bool) -> list[str]:
    files = generated_files(by_chapter)
    errors = []
    for path, content in files.items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        if check:
            errors.append(f"{d.rel(path)} is stale; run `make exercises` and commit the result")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print(f"wrote {d.rel(path)}")
    for book in BOOKS:
        for extra in sorted(gen_dir(book).glob("*.tex")):
            if extra not in files:
                if check:
                    errors.append(f"{d.rel(extra)} has no exercises file; run `make exercises`")
                else:
                    extra.unlink()
                    print(f"removed {d.rel(extra)}")
    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--markdown", action="store_true", help="print the coverage table as Markdown")
    ap.add_argument("--quiet", action="store_true", help="validate only")
    ap.add_argument("--strict", action="store_true", help="require 3-5 exercises for every chapter")
    ap.add_argument("--write", action="store_true", help="validate (strict) and regenerate the LaTeX and JSON")
    ap.add_argument("--check", action="store_true", help="validate (strict); fail if a generated file is stale")
    args = ap.parse_args(argv)
    if args.write or args.check:
        args.strict = True

    schema = d.load_schema(SCHEMA_FILE)
    by_chapter, errors = validate(schema)
    rows = list(coverage_rows(by_chapter))
    if args.strict:
        errors.extend(coverage_errors(rows))
    if (args.write or args.check) and not errors:
        from md_render import MarkdownError
        try:
            errors.extend(include_errors(by_chapter))
            errors.extend(write_or_check(by_chapter, check=args.check))
        except MarkdownError as exc:
            errors.append(f"cannot render exercises: {exc}")

    if not args.quiet:
        (print_markdown if args.markdown else print_text)(rows)
        total = sum(r["count"] for r in rows)
        covered = sum(1 for r in rows if r["count"])
        labs = sum(r["labs"] for r in rows)
        print(f"\n{total} exercises ({labs} labs) across {covered}/{len(rows)} chapters.")

    for e in errors:
        print(f"ERROR {e}", file=sys.stderr)
    if (args.write or args.check) and not errors:
        total = sum(r["count"] for r in rows)
        print(f"OK: {total} exercises; chapter Exercises sections, Answers appendices and web/data/exercises.json up to date.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
