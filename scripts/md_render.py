# SPDX-License-Identifier: Apache-2.0
"""Render the Markdown used in exercises/ to LaTeX (for the PDFs) and HTML
(for the web reader).

Both renderers parse with markdown-it-py (CommonMark plus GFM tables, raw
HTML off), so the PDF and the web reader see the same structure. The LaTeX
renderer covers what the exercise files use: paragraphs, headings, bullet
and numbered lists (nested), bold, italic, inline code, fenced code, block
quotes, tables, links and line breaks. Anything else is an error, so a new
construct is noticed rather than silently dropped.

Used by scripts/exercises.py. Needs `pip install markdown-it-py`.
"""

from __future__ import annotations

import re
import sys

try:
    from markdown_it import MarkdownIt
except ImportError:  # pragma: no cover
    sys.exit("markdown-it-py is required: pip install markdown-it-py")

REPO_URL = "https://github.com/esploro-group/governed-by-design"

_md = MarkdownIt("commonmark", {"html": False, "typographer": False}).enable("table")

# Characters that need escaping in ordinary LaTeX text.
_TEX_SPECIALS = {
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
    "<": r"\textless{}",
    ">": r"\textgreater{}",
    "|": r"\textbar{}",
}

# Non-ASCII characters inputenc does not set up by default, and what to print.
_UNICODE_TEXT = {
    "\u00d7": r"\texttimes{}",
    "\u2212": r"\textminus{}",
    "\u2192": r"\textrightarrow{}",
    "\u00b1": r"\textpm{}",
    "\u2013": "--",
    "\u2014": "---",
    "\u2018": "`",
    "\u2019": "'",
    "\u201c": "``",
    "\u201d": "''",
    "\u2026": r"\ldots{}",
    "\u00a0": "~",
}
# In verbatim code only ASCII and Latin-1 are safe.
_UNICODE_CODE = {"\u2212": "-", "\u2192": "->", "\u2013": "-", "\u2014": "--",
                 "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2026": "..."}
_LATIN1_OK = set(range(0xA0, 0x100))


class MarkdownError(ValueError):
    pass


# Several exercises write one item per line inside a paragraph ("a. ...",
# "b. ...", or one quoted statement per line). CommonMark joins such lines,
# so keep the line break where the next line starts like an item.
_LINE_ITEM = re.compile(r'^(?:[a-z]\. |[0-9]{1,2}\. [A-Z]|[0-9]{1,2} - [A-Z]|[A-Z][a-z]+: ")')


def _parse(md: str):
    tokens = _md.parse(md)
    for t in tokens:
        kids = t.children or []
        for i, c in enumerate(kids):
            if c.type != "softbreak" or i == 0 or i + 1 >= len(kids):
                continue
            prev, nxt = kids[i - 1], kids[i + 1]
            if nxt.type == "text" and (
                _LINE_ITEM.match(nxt.content)
                or (prev.type == "text" and prev.content.endswith('"') and nxt.content.startswith('"'))
            ):
                c.type = "hardbreak"
                c.tag = "br"
    return tokens


def _check_char(ch: str) -> None:
    if ord(ch) > 127 and ord(ch) not in _LATIN1_OK and ch not in _UNICODE_TEXT:
        raise MarkdownError(f"character {ch!r} (U+{ord(ch):04X}) has no LaTeX mapping; add one to scripts/md_render.py")


def tex_escape(text: str) -> str:
    """Escape plain text for LaTeX (no smart quotes)."""
    out = []
    for ch in text:
        _check_char(ch)
        out.append(_TEX_SPECIALS.get(ch) or _UNICODE_TEXT.get(ch) or ch)
    return "".join(out).replace("--", "-{}-")


def tex_text(text: str) -> str:
    """Escape plain text for LaTeX, with typographic quotes."""
    return _TexInline().text(text)


def tex_code_inline(text: str) -> str:
    """Inline code: typewriter, escaped, breakable after punctuation."""
    out = []
    for ch in text:
        ch = _UNICODE_CODE.get(ch, ch)
        if len(ch) == 1:
            _check_char(ch)
        if ch == " ":
            out.append(r"\ ")  # keep runs of spaces
            continue
        esc = _TEX_SPECIALS.get(ch, ch)
        if ch == "-":
            esc = "-{}"
        elif ch in "'`\"":
            esc = {"'": r"\textquotesingle{}", "`": r"\textasciigrave{}", '"': r"\textquotedbl{}"}[ch]
        out.append(esc)
        if ch in "/._-=,:":
            out.append(r"\allowbreak{}")
    return r"\texttt{" + "".join(out) + "}"


def _code_block(text: str) -> str:
    for a, b in _UNICODE_CODE.items():
        text = text.replace(a, b)
    for ch in text:
        _check_char(ch)
    if r"\end{Verbatim}" in text:
        raise MarkdownError("code block contains \\end{Verbatim}")
    body = text if text.endswith("\n") else text + "\n"
    return ("\\begin{Verbatim}[fontsize=\\small,breaklines=true,breakanywhere=true,"
            "frame=single,rulecolor=\\color{codeframe},framesep=2mm]\n" + body + "\\end{Verbatim}\n")


def repo_link(href: str) -> str:
    """Make a repository-relative link absolute."""
    if re.match(r"^[a-z][a-z0-9+.-]*:", href) or href.startswith("#"):
        return href
    return f"{REPO_URL}/blob/main/{href.lstrip('./')}"


class _TexInline:
    """Render one inline token stream, with smart quotes."""

    def __init__(self) -> None:
        self.last = " "  # last printed character of running text

    def quote(self, ch: str) -> str:
        opening = self.last in " \t\n([{/-\u2013\u2014" or self.last == ""
        if ch == '"':
            return "``" if opening else "''"
        return "`" if opening else "'"

    def text(self, s: str) -> str:
        out = []
        for ch in s:
            if ch in "\"'":
                out.append(self.quote(ch))
            else:
                out.append(tex_escape(ch))
            self.last = ch
        return "".join(out).replace("--", "-{}-")

    def render(self, tokens) -> str:
        out = []
        for t in tokens:
            if t.type == "text":
                out.append(self.text(t.content))
            elif t.type == "softbreak":
                out.append("\n")
                self.last = " "
            elif t.type == "hardbreak":
                out.append("\\newline\n")
                self.last = " "
            elif t.type == "strong_open":
                out.append(r"\textbf{")
            elif t.type == "em_open":
                out.append(r"\emph{")
            elif t.type in ("strong_close", "em_close", "link_close"):
                out.append("}")
            elif t.type == "code_inline":
                out.append(tex_code_inline(t.content))
                self.last = "x"
            elif t.type == "link_open":
                href = repo_link(t.attrs.get("href", ""))
                out.append(r"\href{" + href.replace("\\", "/").replace("%", r"\%").replace("#", r"\#") + "}{")
            else:
                raise MarkdownError(f"unsupported inline Markdown: {t.type}")
        return "".join(out)


def _inline(token) -> str:
    return _TexInline().render(token.children or [])


def to_latex(md: str) -> str:
    """Render Markdown to a LaTeX fragment."""
    tokens = _parse(md)
    out: list[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        typ = t.type
        if typ == "paragraph_open" or typ == "paragraph_close":
            if typ == "paragraph_close" and not t.hidden:
                out.append("\n\n")
        elif typ == "inline":
            out.append(_inline(t))
        elif typ == "heading_open":
            out.append("\\par\\smallskip\\noindent\\textbf{")
        elif typ == "heading_close":
            out.append("}\\par\\nopagebreak\\smallskip\n\n")
        elif typ == "bullet_list_open":
            out.append("\\begin{itemize}\n")
        elif typ == "bullet_list_close":
            out.append("\\end{itemize}\n")
        elif typ == "ordered_list_open":
            start = int(t.attrs.get("start", 1) or 1)
            out.append("\\begin{enumerate}" + (f"[start={start}]" if start != 1 else "") + "\n")
        elif typ == "ordered_list_close":
            out.append("\\end{enumerate}\n")
        elif typ == "list_item_open":
            out.append("\\item ")
        elif typ == "list_item_close":
            out.append("\n")
        elif typ == "blockquote_open":
            out.append("\\begin{quote}\n")
        elif typ == "blockquote_close":
            out.append("\\end{quote}\n")
        elif typ in ("fence", "code_block"):
            out.append(_code_block(t.content))
        elif typ == "hr":
            out.append("\\par\\noindent\\rule{\\linewidth}{0.4pt}\\par\n")
        elif typ == "table_open":
            j = i
            while tokens[j].type != "table_close":
                j += 1
            out.append(_table(tokens[i:j + 1]))
            i = j
        else:
            raise MarkdownError(f"unsupported Markdown block: {typ}")
        i += 1
    text = "".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Lists directly after a paragraph need no blank line; tidy the ends.
    return text.strip() + "\n"


def _table(tokens) -> str:
    rows: list[tuple[bool, list[str]]] = []
    aligns: list[str] = []
    row: list[str] = []
    header = False
    for t in tokens:
        if t.type == "tr_open":
            row = []
        elif t.type == "thead_open":
            header = True
        elif t.type == "thead_close":
            header = False
        elif t.type in ("th_open", "td_open") and header:
            style = t.attrs.get("style", "") or ""
            aligns.append("r" if "right" in style else "c" if "center" in style else "l")
        elif t.type == "inline":
            row.append(_inline(t))
        elif t.type == "tr_close":
            rows.append((header, row))
    ncols = max(len(r) for _, r in rows)
    aligns += ["l"] * (ncols - len(aligns))
    col = {"l": r">{\raggedright\arraybackslash}X", "c": r">{\centering\arraybackslash}X",
           "r": r">{\raggedleft\arraybackslash}X"}
    spec = "".join(col[a] for a in aligns[:ncols])
    lines = ["\\par\\smallskip{\\small\\noindent",
             "\\begin{tabularx}{\\linewidth}{@{}" + spec + "@{}}", "\\toprule"]
    for k, (is_head, cells) in enumerate(rows):
        cells = cells + [""] * (ncols - len(cells))
        if is_head:
            cells = [r"\textbf{" + c + "}" if c else c for c in cells]
        lines.append(" & ".join(cells) + " \\\\")
        if is_head and (k + 1 < len(rows) and not rows[k + 1][0]):
            lines.append("\\midrule")
    lines += ["\\bottomrule", "\\end{tabularx}}\\par\\smallskip", ""]
    return "\n".join(lines) + "\n"


def to_html(md: str) -> str:
    """Render Markdown to an HTML fragment (raw HTML in the source is escaped)."""
    tokens = _parse(md)
    for t in tokens:
        for c in t.children or []:
            if c.type == "link_open":
                href = repo_link(c.attrs.get("href", ""))
                c.attrs["href"] = href
                if href.startswith("http"):
                    c.attrs["target"] = "_blank"
                    c.attrs["rel"] = "noopener"
    return _md.renderer.render(tokens, _md.options, {}).strip()


def to_html_inline(md: str) -> str:
    """Render a one-line Markdown string to inline HTML (no <p>)."""
    return _md.renderInline(md).strip()
