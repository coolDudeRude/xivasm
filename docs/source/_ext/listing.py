import html
import re

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from sphinx.highlighting import lexer_classes

SYMBOL = re.compile(
    r"^// (?P<name>.+?)\[(?P<address>\d+)\]@(?P<file>.*):(?P<line>-?\d+):\d+$"
)


def _blocks(compiled):
    blocks = []
    pending = []
    for line in compiled.splitlines():
        match = SYMBOL.match(line)
        if match:
            pending.append(match)
            continue
        if pending or not blocks:
            blocks.append({"labels": pending, "code": []})
            pending = []
        blocks[-1]["code"].append(line)
    if pending:
        blocks.append({"labels": pending, "code": []})
    return blocks


def _local_line(block, filename):
    for label in block["labels"]:
        if label["file"].removeprefix("./") == filename:
            return int(label["line"])
    return None


def _ranges(blocks, filename, source):
    lines = source.splitlines()
    starts = sorted({n for b in blocks if (n := _local_line(b, filename))})
    ranges = {}
    for i, start in enumerate(starts):
        end = starts[i + 1] - 1 if i + 1 < len(starts) else len(lines)
        while end > start and (
            not lines[end - 1].strip() or lines[end - 1].lstrip().startswith((";", "//"))
        ):
            end -= 1
        ranges[start] = (start, end)
    return ranges


def _source(source, language):
    lexer_class = lexer_classes.get(language)
    lexer = (
        lexer_class(stripnl=False)
        if lexer_class
        else get_lexer_by_name(language, stripnl=False)
    )
    formatter = HtmlFormatter(linenos="inline", linespans="src", cssclass="highlight")
    return highlight(source, lexer, formatter)


def _block(block, filename, ranges):
    code = html.escape("\n".join(block["code"]))
    body = f'<div class="highlight"><pre>{code}\n</pre></div>'
    if not block["labels"]:
        return body
    names = ", ".join(label["name"] for label in block["labels"])
    first = block["labels"][0]
    span = ranges.get(_local_line(block, filename))
    data = f' data-start="{span[0]}" data-end="{span[1]}"' if span else ""
    where = f"{first['file']}:{first['line']}"
    return (
        f'<details class="block" open{data}><summary>'
        f"<b>{html.escape(names)}</b>"
        f"<span>@{first['address']} · {html.escape(where)}</span>"
        f"</summary>{body}</details>"
    )


def render(source, compiled, filename, language):
    blocks = _blocks(compiled)
    ranges = _ranges(blocks, filename, source)
    output = "".join(_block(b, filename, ranges) for b in blocks)
    text = (
        '<div class="listing source-only">'
        '<div class="listing-bar">'
        '<button type="button" data-action="output" aria-pressed="false">Show assembled program</button>'
        '<button type="button" data-action="fold" hidden>Fold all</button>'
        "</div>"
        '<div class="listing-panes">'
        f'<div class="listing-source">{_source(source, language)}</div>'
        f'<div class="listing-output">{output}</div>'
        "</div></div>"
    )
    return text.replace("\n\n", "\n \n")
