#!/usr/bin/env python3
"""
LaTeX to Markdown converter for Governed by Design book series.
Converts LaTeX chapters to Nuxt Content-compatible Markdown files.
"""

import re
import os
import sys
from pathlib import Path
from dataclasses import dataclass
from typing import Optional


@dataclass
class ChapterInfo:
    """Metadata extracted from a chapter."""
    book: str
    chapter_num: int
    title: str
    description: Optional[str] = None


class LatexToMarkdownConverter:
    """Converts LaTeX content to Markdown with Nuxt Content components."""

    def __init__(self):
        # Callout environment mappings
        self.callout_types = {
            'keypoint': 'keypoint',
            'warning': 'warning',
            'regulatoryref': 'regulatory',
            'actionitem': 'action',
            'toolbox': 'tools',
        }

        # Code language mappings
        self.code_languages = {
            'java': 'java',
            'python': 'python',
            'yaml': 'yaml',
            'json': 'json',
            'bash': 'bash',
            'rego': 'rego',
            'kotlin': 'kotlin',
            'typescript': 'typescript',
            'javascript': 'javascript',
            'sql': 'sql',
            'xml': 'xml',
            'dockerfile': 'dockerfile',
        }

    def extract_chapter_info(self, content: str, book: str, filename: str) -> ChapterInfo:
        """Extract chapter metadata from LaTeX content."""
        # Extract chapter title
        title_match = re.search(r'\\chapter\{([^}]+)\}', content)
        title = title_match.group(1) if title_match else filename

        # Clean up title
        title = self._plain_text(self._clean_latex_text(title))

        # Extract chapter number from filename (e.g., GOV-1.tex -> 1)
        num_match = re.search(r'^(?:GOV|ARC|IMP)-(\d+)$', filename)
        chapter_num = int(num_match.group(1)) if num_match else 0

        # Try to extract description from first paragraph or executive summary
        description = None
        exec_summary = re.search(
            r'\\section\{Executive Summary\}.*?\\begin\{quote\}(.*?)\\end\{quote\}',
            content,
            re.DOTALL
        )
        if exec_summary:
            description = self._plain_text(self._clean_latex_text(exec_summary.group(1)))
            description = re.sub(r'^In (?:60|sixty) seconds:\s*', '', description, flags=re.IGNORECASE)
            description = description[:200] + '...' if len(description) > 200 else description

        return ChapterInfo(
            book=book,
            chapter_num=chapter_num,
            title=title,
            description=description
        )

    def convert(self, content: str, chapter_info: ChapterInfo) -> str:
        """Convert LaTeX content to Markdown."""
        # Remove the chapter command (we'll use frontmatter instead)
        content = re.sub(r'\\chapter\{[^}]+\}\\label\{[^}]+\}', '', content)
        content = re.sub(r'\\chapter\{[^}]+\}', '', content)

        # Convert sections
        content = self._convert_sections(content)

        # Control ids (\controlid{GBD-...}{objective}) become a ControlId component
        content = self._convert_control_ids(content)

        # Convert callout boxes
        content = self._convert_callouts(content)

        # Convert tables
        content = self._convert_tables(content)

        # Convert code blocks
        content = self._convert_code_blocks(content)

        # Convert lists
        content = self._convert_lists(content)

        # Convert inline formatting
        content = self._convert_inline_formatting(content)

        # Convert quotes
        content = self._convert_quotes(content)

        # Clean up remaining LaTeX commands
        content = self._cleanup_latex(content)

        # Generate frontmatter
        frontmatter = self._generate_frontmatter(chapter_info, content)

        return frontmatter + content.strip() + '\n'

    def _convert_sections(self, content: str) -> str:
        """Convert LaTeX section commands to Markdown headers."""
        # \section{Title} -> ## Title
        content = re.sub(
            r'\\section\*?\{([^}]+)\}(?:\\label\{[^}]+\})?',
            r'\n## \1\n',
            content
        )

        # \subsection{Title} -> ### Title
        content = re.sub(
            r'\\subsection\*?\{([^}]+)\}(?:\\label\{[^}]+\})?',
            r'\n### \1\n',
            content
        )

        # \subsubsection{Title} -> #### Title
        content = re.sub(
            r'\\subsubsection\*?\{([^}]+)\}(?:\\label\{[^}]+\})?',
            r'\n#### \1\n',
            content
        )

        return content

    def _convert_control_ids(self, content: str) -> str:
        """Turn \\controlid{ID}{objective} into a ::control-id component.

        The component prints the id under the heading and gives the page an
        anchor named after the id, so /governance/gov-9#GBD-GOV9-TXN-LIMITS
        works however the heading is worded (scripts/controls.py).
        """
        return re.sub(
            r'\\controlid\{([A-Z0-9-]+)\}\{([a-z0-9-]+)\}',
            r'\n::control-id{control="\1" objective="\2"}\n::\n',
            content,
        )

    def _convert_callouts(self, content: str) -> str:
        """Convert LaTeX callout environments to Markdown components."""
        for latex_env, callout_type in self.callout_types.items():
            pattern = rf'\\begin\{{{latex_env}\}}(.*?)\\end\{{{latex_env}\}}'

            def replace_callout(match):
                inner = match.group(1).strip()
                inner = self._clean_latex_text(inner)
                if callout_type == 'tools':
                    # The printed books point to their appendix; the web reader has a Tools page.
                    inner = inner.replace('The appendix Tools and Open-Source Projects', 'The [Tools page](/tools)')
                return f'\n::callout{{type="{callout_type}"}}\n{inner}\n::\n'

            content = re.sub(pattern, replace_callout, content, flags=re.DOTALL)

        return content

    def _convert_tables(self, content: str) -> str:
        """Convert LaTeX tables to Markdown tables."""
        # Find tabular environments
        pattern = r'\\begin\{tabular\}\{[^}]+\}(.*?)\\end\{tabular\}'

        def convert_table(match):
            table_content = match.group(1)

            # Split into rows
            rows = re.split(r'\\\\', table_content)
            markdown_rows = []

            for i, row in enumerate(rows):
                row = row.strip()
                if not row or row == '\\hline' or row == '\\toprule' or row == '\\midrule' or row == '\\bottomrule':
                    continue

                # Remove \hline, \toprule, etc.
                row = re.sub(r'\\(?:hline|toprule|midrule|bottomrule)', '', row)

                # Split by &
                cells = [self._clean_latex_text(cell.strip()) for cell in row.split('&')]
                markdown_row = '| ' + ' | '.join(cells) + ' |'
                markdown_rows.append(markdown_row)

                # Add header separator after first row
                if len(markdown_rows) == 1:
                    separator = '| ' + ' | '.join(['---'] * len(cells)) + ' |'
                    markdown_rows.append(separator)

            return '\n' + '\n'.join(markdown_rows) + '\n'

        content = re.sub(pattern, convert_table, content, flags=re.DOTALL)

        # Remove \vspace commands often after tables
        content = re.sub(r'\\vspace\{[^}]+\}', '', content)

        return content

    def _convert_code_blocks(self, content: str) -> str:
        """Convert verbatim environments to fenced code blocks."""
        # \begin{verbatim}...\end{verbatim}
        pattern = r'\\begin\{verbatim\}(.*?)\\end\{verbatim\}'

        def convert_code(match):
            # Drop blank lines at the start and end only. A plain strip()
            # would also remove the first line's indentation (issue #187).
            lines = match.group(1).split('\n')
            while lines and not lines[0].strip():
                lines.pop(0)
            while lines and not lines[-1].strip():
                lines.pop()
            code = '\n'.join(lines)
            # Try to detect language
            lang = self._detect_language(code)
            return f'\n```{lang}\n{code}\n```\n'

        content = re.sub(pattern, convert_code, content, flags=re.DOTALL)

        # Also handle lstlisting if present
        pattern = r'\\begin\{lstlisting\}(?:\[[^\]]*\])?(.*?)\\end\{lstlisting\}'
        content = re.sub(pattern, convert_code, content, flags=re.DOTALL)

        return content

    def _detect_language(self, code: str) -> str:
        """Attempt to detect the programming language of a code block."""
        code_lower = code.lower()

        if 'public class' in code or 'private ' in code or '@Override' in code:
            return 'java'
        elif 'def ' in code or 'import ' in code_lower and 'from ' in code_lower:
            return 'python'
        elif code.strip().startswith('{') or code.strip().startswith('['):
            return 'json'
        elif ':' in code and ('apiVersion' in code or 'kind:' in code):
            return 'yaml'
        elif 'package ' in code and 'import ' in code and 'rule ' in code:
            return 'rego'
        elif code.strip().startswith('$') or 'curl ' in code or 'docker ' in code:
            return 'bash'
        elif 'function' in code or 'const ' in code or '=>' in code:
            return 'typescript'

        return ''

    def _convert_lists(self, content: str) -> str:
        """Convert LaTeX lists to Markdown lists."""
        # itemize -> bullet list
        def convert_itemize(match):
            items = match.group(1)
            lines = []
            for item in re.findall(r'\\item\s*(.*?)(?=\\item|$)', items, re.DOTALL):
                item_text = self._clean_latex_text(item.strip())
                if item_text:
                    lines.append(f'- {item_text}')
            return '\n' + '\n'.join(lines) + '\n'

        content = re.sub(
            r'\\begin\{itemize\}(.*?)\\end\{itemize\}',
            convert_itemize,
            content,
            flags=re.DOTALL
        )

        # enumerate -> numbered list
        def convert_enumerate(match):
            items = match.group(1)
            lines = []
            num = 1
            for item in re.findall(r'\\item\s*(.*?)(?=\\item|$)', items, re.DOTALL):
                item_text = self._clean_latex_text(item.strip())
                if item_text:
                    lines.append(f'{num}. {item_text}')
                    num += 1
            return '\n' + '\n'.join(lines) + '\n'

        content = re.sub(
            r'\\begin\{enumerate\}(.*?)\\end\{enumerate\}',
            convert_enumerate,
            content,
            flags=re.DOTALL
        )

        return content

    def _convert_quotes(self, content: str) -> str:
        """Convert LaTeX quote environments to Markdown blockquotes."""
        pattern = r'\\begin\{quote\}(.*?)\\end\{quote\}'

        def convert_quote(match):
            quote_text = match.group(1).strip()
            quote_text = self._clean_latex_text(quote_text)
            lines = quote_text.split('\n')
            quoted_lines = ['> ' + line for line in lines]
            return '\n' + '\n'.join(quoted_lines) + '\n'

        content = re.sub(pattern, convert_quote, content, flags=re.DOTALL)
        return content

    def _convert_inline_formatting(self, content: str) -> str:
        """Convert inline LaTeX formatting to Markdown."""
        # \textbf{text} -> **text**
        content = re.sub(r'\\textbf\{([^}]+)\}', r'**\1**', content)

        # \textit{text} or \emph{text} -> *text*
        content = re.sub(r'\\(?:textit|emph)\{([^}]+)\}', r'*\1*', content)

        # \texttt{text} or \code{text} -> `text`
        content = re.sub(r'\\(?:texttt|code)\{([^}]+)\}', r'`\1`', content)

        # \term{text} -> *text*
        content = re.sub(r'\\term\{([^}]+)\}', r'*\1*', content)

        # \regulatory{text} -> **text**
        content = re.sub(r'\\regulatory\{([^}]+)\}', r'**\1**', content)

        # URLs
        content = re.sub(r'\\url\{([^}]+)\}', r'\1', content)
        content = re.sub(r'\\href\{([^}]+)\}\{([^}]+)\}', r'[\2](\1)', content)

        return content

    def _cleanup_latex(self, content: str) -> str:
        """Remove remaining LaTeX commands and clean up the prose.

        Fenced code blocks and inline code spans are set aside first and put
        back at the end, so none of the rules below (dashes, % comments,
        escapes, quotes, whitespace) can change code.
        """
        content, code = self._protect_code(content)

        # Remove label commands
        content = re.sub(r'\\label\{[^}]+\}', '', content)

        # Remove index commands
        content = re.sub(r'\\index\{[^}]+\}', '', content)

        # Remove glossary references (keep the text)
        content = re.sub(r'\\gls\{([^}]+)\}', r'\1', content)
        content = re.sub(r'\\Gls\{([^}]+)\}', r'\1', content)
        content = re.sub(r'\\acrshort\{([^}]+)\}', r'\1', content)
        content = re.sub(r'\\acrlong\{([^}]+)\}', r'\1', content)

        # Remove figure environments (for now)
        content = re.sub(r'\\begin\{figure\}.*?\\end\{figure\}', '', content, flags=re.DOTALL)

        # Remove tikzpicture environments
        content = re.sub(r'\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}', '', content, flags=re.DOTALL)
        content = re.sub(r'\\begin\{center\}.*?\\end\{center\}', '', content, flags=re.DOTALL)

        # Remove common commands
        content = re.sub(r'\\(?:noindent|clearpage|newpage|par|bigskip|medskip|smallskip)', '', content)
        content = re.sub(r'\\vspace\*?\{[^}]+\}', '', content)
        content = re.sub(r'\\hspace\*?\{[^}]+\}', '', content)

        # Remove comments (an escaped \\% is a percent sign, not a comment)
        content = re.sub(r'(?<!\\)%.*$', '', content, flags=re.MULTILINE)

        # Convert special characters
        content = self._unescape(content)
        content = content.replace('\\textcopyright', '©')
        content = content.replace('---', '—')
        content = content.replace('--', '–')
        content = self._latex_quotes(content)

        # Clean up multiple newlines
        content = re.sub(r'\n{3,}', '\n\n', content)

        # Clean up spaces
        content = re.sub(r' +', ' ', content)
        content = re.sub(r'^\s+$', '', content, flags=re.MULTILINE)

        return self._restore_code(content, code)

    # An inline code span: a single backtick, not part of a longer run, up to
    # the next single backtick on the same line. LaTeX's `` opening quote is
    # a run of two, so it never starts or ends a span.
    _INLINE_CODE = re.compile(r'(?<!`)`[^`\n]+`(?!`)')

    @staticmethod
    def _latex_quotes(text: str) -> str:
        """Turn LaTeX ``double quotes'' into straight double quotes."""
        return text.replace("``", '"').replace("''", '"')

    # Code set aside by _protect_code is replaced by NUL, its index, NUL.
    # The input has its NUL characters removed first, so a placeholder can
    # never collide with real text, and no cleanup rule matches NUL.
    _PLACEHOLDER = re.compile('\x00(\\d+)\x00')

    # LaTeX escapes for special characters, turned into the characters.
    _ESCAPES = (('\\&', '&'), ('\\%', '%'), ('\\$', '$'), ('\\#', '#'))

    @classmethod
    def _unescape(cls, text: str) -> str:
        for escaped, char in cls._ESCAPES:
            text = text.replace(escaped, char)
        return text

    @classmethod
    def _protect_code(cls, content: str):
        """Replace fenced code blocks and inline code spans with placeholders.

        Returns the text and the list of code pieces, for _restore_code.
        Fenced blocks (from verbatim and lstlisting) are kept exactly. Inline
        spans come from \\texttt and \\code, where \\& and friends are LaTeX
        escapes, so those are unescaped; nothing else in them changes.
        """
        content = content.replace('\x00', '')
        code = []

        def hold(text: str) -> str:
            code.append(text)
            return f'\x00{len(code) - 1}\x00'

        def inline(match) -> str:
            return hold(cls._unescape(match.group(0)))

        out = []
        prose = []
        fence = []

        for line in content.splitlines(keepends=True):
            if fence:
                fence.append(line)
                if line.lstrip().startswith('```'):
                    # Keep the newline after the closing fence in the prose,
                    # so blank-line rules around the block work as before.
                    block = ''.join(fence)
                    end = len(block.rstrip('\n'))
                    out.append(hold(block[:end]) + block[end:])
                    fence = []
            elif line.lstrip().startswith('```'):
                out.append(cls._INLINE_CODE.sub(inline, ''.join(prose)))
                prose = []
                fence = [line]
            else:
                prose.append(line)
        # An unclosed fence runs to the end, as Markdown renders it.
        if fence:
            out.append(hold(''.join(fence)))
        out.append(cls._INLINE_CODE.sub(inline, ''.join(prose)))
        return ''.join(out), code

    @classmethod
    def _restore_code(cls, content: str, code) -> str:
        """Put back the code that _protect_code set aside."""
        return cls._PLACEHOLDER.sub(lambda m: code[int(m.group(1))], content)

    def _clean_latex_text(self, text: str) -> str:
        """Clean LaTeX formatting from text."""
        # Remove column specifications like p{0.45\textwidth}
        text = re.sub(r'p\{[^}]+\}', '', text)

        # Keep links (Tooling boxes link each tool) as Markdown links
        text = re.sub(r'\\href\{([^}]+)\}\{([^}]+)\}', r'[\2](\1)', text)
        text = re.sub(r'\\path\{([^}]+)\}', r'`\1`', text)
        text = text.replace('~', ' ')

        text = re.sub(r'\\textbf\{([^}]+)\}', r'\1', text)
        text = re.sub(r'\\(?:textit|emph)\{([^}]+)\}', r'\1', text)
        text = re.sub(r'\\(?:texttt|code)\{([^}]+)\}', r'\1', text)
        text = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', text)
        text = text.replace('\\', '')
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    @staticmethod
    def _plain_text(text: str) -> str:
        """Turn LaTeX quote and dash ligatures into Unicode for front matter."""
        text = text.replace("``", "\u201c").replace("''", "\u201d")
        text = text.replace("`", "\u2018")
        text = text.replace("---", "\u2014").replace("--", "\u2013")
        text = text.replace("~", " ")
        return text

    def _generate_frontmatter(self, info: ChapterInfo, content: str) -> str:
        """Generate YAML frontmatter for Nuxt Content."""
        # Estimate reading time (average 200 words per minute)
        word_count = len(content.split())
        reading_time = max(1, round(word_count / 200))

        lines = [
            '---',
            f'title: "{info.title}"',
            f'book: "{info.book}"',
            f'chapter: {info.chapter_num}',
            f'readingTime: {reading_time}',
        ]

        if info.description:
            # Escape quotes in description
            desc = info.description.replace('"', '\\"')
            lines.append(f'description: "{desc}"')

        lines.append('---')
        lines.append('')

        return '\n'.join(lines)


def convert_book(latex_dir: Path, output_dir: Path, book: str):
    """Convert all chapters in a book."""
    converter = LatexToMarkdownConverter()
    chapters_dir = latex_dir / book / 'chapters'

    if not chapters_dir.exists():
        print(f"  Warning: {chapters_dir} does not exist")
        return

    output_book_dir = output_dir / book
    output_book_dir.mkdir(parents=True, exist_ok=True)

    # Get all .tex files
    tex_files = sorted(chapters_dir.glob('*.tex'))

    for tex_file in tex_files:
        if tex_file.name.startswith('00-'):
            # Introduction file - handle separately
            output_name = 'introduction.md'
            chapter_num = 0
        else:
            # Regular chapter
            output_name = tex_file.stem.lower() + '.md'
            chapter_num = int(re.search(r'\d+', tex_file.stem).group())

        print(f"  Converting {tex_file.name} -> {output_name}")

        try:
            content = tex_file.read_text(encoding='utf-8')

            # Extract chapter info
            info = converter.extract_chapter_info(content, book, tex_file.stem)
            if chapter_num == 0:
                info.chapter_num = 0
                info.title = 'Introduction'

            # Convert to markdown
            markdown = converter.convert(content, info)

            # Write output
            output_file = output_book_dir / output_name
            output_file.write_text(markdown, encoding='utf-8')

        except Exception as e:
            print(f"    Error: {e}")


def main():
    """Main entry point."""
    # Determine paths
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    latex_dir = project_root / 'latex'
    output_dir = project_root / 'web' / 'content'

    print("LaTeX to Markdown Converter")
    print("=" * 40)
    print(f"Source: {latex_dir}")
    print(f"Output: {output_dir}")
    print()

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Convert each book
    for book in ['governance', 'architecture', 'implementation']:
        print(f"Converting {book}...")
        convert_book(latex_dir, output_dir, book)
        print()

    print("Conversion complete!")


if __name__ == '__main__':
    main()
