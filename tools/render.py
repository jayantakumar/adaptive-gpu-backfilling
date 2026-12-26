# SPDX-License-Identifier: MIT
"""Build the two reading editions from this manuscript's LaTeX subset.

Run after pdfLaTeX. The .aux file supplies the PDF's numbering. Unsupported
structures should fail the build instead of disappearing from the paper.
"""
import base64
from datetime import datetime
import html
import json
from pathlib import Path
import re
import subprocess

source = Path("paper.tex").read_text()
aux = Path("build/paper.aux").read_text()
labels = dict(re.findall(r"^\\newlabel\{((?:eq|sec|tab):[^}]+)\}\{\{([^}]*)\}", aux, re.M))
cites = dict(re.findall(r"^\\bibcite\{(\w+)\}\{\{(\d+)\}", aux, re.M))
title = re.search(r"\\title(?:\[[^]]+\])?\{(.+)\}", source)[1]
author = re.search(r"\\author\{(.+)\}", source)[1]
revision = "26 December 2026 · Fourth revision"
site = "https://jayantakumar.github.io/adaptive-gpu-backfilling/"
repo = "https://github.com/jayantakumar/adaptive-gpu-backfilling"
license_url = "https://creativecommons.org/licenses/by/4.0/"
published = datetime.strptime(revision.split(" · ")[0], "%d %B %Y").date()
description = ("How much history does a scheduler need to learn when to stop backfilling "
               "while protecting a parallel job? Includes evidence from Helios and MIT Supercloud.")
body = source[source.index(r"\begin{abstract}"):source.index(r"\end{document}")]
body = re.sub(r"\\keywords\{.*\}", "", body).replace(r"\maketitle", "")
body = re.sub(r"\\hypersetup\{.*\}", "", body)
body = body.replace(r"\] ", "\\]\n").replace(r"\balance", "")
body = body.replace(r"\tracerows", "\n".join(Path("trace_rows.tex").read_text().splitlines()[1:-1]))
BT = chr(96)
equations = []
macros = {"E": r"\mathbb{E}", "EE": r"\widehat{\mathbb{E}}", "Prb": r"\mathbb{P}",
          "op": r"\mathrm{OPT}", "hatP": r"\widehat{P}", "Ind": r"\mathbf{1}",
          "tv": r"\operatorname{TV}", "var": r"\operatorname{Var}", "kl": r"\operatorname{kl}"}


def group(text, start):
    """Read one balanced argument, ignoring escaped braces."""
    if text[start] != "{":
        raise ValueError(text[start:])
    depth = 1
    for j in range(start+1, len(text)):
        if text[j-1] != "\\":
            depth += (text[j] == "{") - (text[j] == "}")
        if not depth:
            return text[start+1:j], j+1
    raise ValueError(text[start:])


def math_tex(tex):
    tex = re.sub(r"\\([A-Za-z]+)", lambda m: macros.get(m[1], m[0]), tex.strip())
    while match := re.search(r"\\prob\{", tex):
        arg, end = group(tex, match.end()-1)
        tex = tex[:match.start()] + r"\mathbb{P}\{" + arg + r"\}" + tex[end:]
    return tex.strip()


def prepare(text):
    """Expose the manuscript's multi-line theorem blocks before parsing paragraphs."""
    while match := re.search(r"\\claim\{", text):
        heading, i = group(text, match.end()-1)
        contents, end = group(text, i)
        replacement = r"\statement{" + heading + "}\n" + contents.strip() + "\n" + r"\endstatement"
        text = text[:match.start()] + replacement + text[end:]
    text = re.sub(r"\\microhead\{([^}]+)\}\s*", lambda m:r"\microhead{" + m[1] + "}\n", text)
    return text.replace(r"\hfill$\square$", "\n" + r"\qed")


body = re.sub(r"^\\Needspace\{\d+\\baselineskip\}$", "", body, flags=re.M)
body = prepare(body)


def anchor(key):
    if key.startswith("eq:"):
        return "equation-" + labels[key]
    if key.startswith("tab:"):
        return "table-" + labels[key]
    return key.lower().replace(":", "-")


def article_metadata():
    """Keep the citation, search result, and visible byline in sync."""
    article = {
        "@context": "https://schema.org",
        "@type": "ScholarlyArticle",
        "headline": title,
        "name": title,
        "description": description,
        "author": {"@type": "Person", "name": author},
        "datePublished": published.isoformat(),
        "inLanguage": "en",
        "url": site,
        "mainEntityOfPage": site,
        "isAccessibleForFree": True,
        "license": license_url,
        "creativeWorkStatus": "Working paper",
        "encoding": {"@type": "MediaObject", "encodingFormat": "application/pdf",
                     "contentUrl": site + "paper.pdf"},
    }
    return json.dumps(article, ensure_ascii=False, indent=2).replace("<", r"\u003c")


def render_math(page):
    # Pre-render to native MathML. No external files or runtime scripts needed.
    js = """
    const k = require('./build/reader/node_modules/katex');
    const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    console.log(JSON.stringify(input.map(([tex,displayMode]) => {
      try {
        return k.renderToString(tex,{output:'mathml',displayMode,strict:'ignore',throwOnError:true});
      } catch (error) { console.error(tex, error.message); process.exit(1); }
    })));
    """
    run = subprocess.run(["node", "-e", js], input=json.dumps(equations), text=True,
                         stdout=subprocess.PIPE, check=True)
    rendered = json.loads(run.stdout)
    return re.sub(r"@@math(\d+)@@", lambda m: rendered[int(m[1])], page)


token = re.compile(r"\$([^$]+)\$|\\(emph|textbf|texttt|reflink|eqref|ref|cite)(?:\[([^\]]+)\])?\{([^{}]+)\}"
                   r"(?:\{([^{}]+)\})?")


class Reader:
    def __init__(self, web):
        self.web = web
        self.out = []
        self.toc = []
        self.anchors = set()
        self.links = set()
        self.sec = self.sub = self.claim = self.item = 0
        self.list_type = None
        self.numbers = {'table':0, 'figure':0}

    def mark(self, key):
        name = anchor(key)
        if name in self.anchors:
            raise ValueError("Duplicate anchor " + name)
        self.anchors.add(name)
        if self.web:
            return f'<span class="target" id="{name}"></span>'
        return f'<a name="{name}"></a>\n\n'

    def link(self, key, text):
        name = anchor(key)
        self.links.add(name)
        if self.web:
            return f'<a href="#{name}">{text}</a>'
        return f'[{text}](#{name})'

    def math(self, tex, display=False, number=None):
        expanded = math_tex(tex)
        if self.web:
            equations.append((expanded, display))
            return f"@@math{len(equations)-1}@@"
        # GitHub escapes a trailing backslash at a line break even in math
        # fences. Keep alignment separators inside a line, and avoid HTML
        # entity handling for literal comparisons in inline code spans.
        expanded = expanded.replace("<", r"\lt ").replace(">", r"\gt ")
        if display:
            expanded = " ".join(expanded.splitlines())
            tag = r"\tag{" + number + "}" if number else ""
            return f"{BT*3}math\n{expanded}{tag}\n{BT*3}"
        return "$" + BT + expanded + BT + "$"

    def plain(self, text):
        text = text.replace(r"\_", "_").replace(r"\quad", " ").replace("~", " ")
        text = text.replace("--", "–").replace(BT*2, "“").replace("''", "”")
        text = text.replace(r"\%", "%").replace("\\ ", " ")
        if "\\" in text or "$" in text:
            raise ValueError("Unhandled TeX in prose: " + text)
        return html.escape(text, quote=False) if self.web else text

    def inline(self, text):
        parts, pos = [], 0
        for m in token.finditer(text):
            parts.append(self.plain(text[pos:m.start()]))
            expr, cmd, note, arg, extra = m.groups()
            if expr:
                value = self.math(expr)
            elif cmd == "emph":
                inner = self.inline(arg)
                if self.web:
                    value = f"<em>{inner}</em>"
                else:
                    # A closing emphasis marker immediately after inline math
                    # can make GitHub merge the next formula with this one.
                    value = inner if "$" in arg else f"*{inner}*"
            elif cmd == "texttt":
                inner = self.plain(arg)
                value = f"<code>{inner}</code>" if self.web else BT + inner + BT
            elif cmd == "textbf":
                value = f"<strong>{self.inline(arg)}</strong>" if self.web else f"**{self.inline(arg)}**"
            elif cmd == "reflink":
                if not arg.startswith("https://"):
                    raise ValueError(arg)
                label = self.plain(extra)
                value = (f'<a href="{html.escape(arg)}">{label}</a>' if self.web
                         else f"[{label}]({arg})")
            elif cmd == "cite":
                refs = [self.link("bib-"+k, cites[k]) for k in arg.split(",")]
                if note:
                    refs.append(self.plain(note))
                value = "&#91;" + ", ".join(refs) + "&#93;"
            else:
                label = labels[arg]
                value = self.link(arg, f"({label})" if cmd == "eqref" else label)
            parts.append(value)
            pos = m.end()
        parts.append(self.plain(text[pos:]))
        return "".join(parts)

    def heading(self, key, title, level=2):
        mark = self.mark(key)
        link = self.link(key, title)
        if self.web:
            self.toc.append(f'<li class="l{level}">{link}</li>')
            self.out.append(f"{mark}<h{level}>{title}</h{level}>")
        else:
            self.toc.append(("  " if level == 3 else "") + "- " + link)
            self.out.append(mark + "#"*level + " " + title)

    def paragraph(self, text):
        if text:
            value = self.inline(text)
            self.out.append(f"<p>{value}</p>" if self.web else value)

    def display(self, content, label):
        number = labels[label] if label else None
        mark = self.mark(label) if label else ""
        formula = self.math(content, True, number)
        if self.web:
            tag = f'<span class="num">({number})</span>' if number else ""
            formula = f'<div class="display"><div class="scroll">{formula}</div>{tag}</div>'
        self.out.append(mark + formula)

    def illustration(self, lines, kind):
        raw = "\n".join(lines)
        caption = mark = ""
        if kind != "center":
            self.numbers[kind] += 1
            number = self.numbers[kind]
            mark = self.mark(f"{kind}-{number}")
            desc = self.inline(re.search(r"\\caption\{(.+)\}", raw)[1])
            tag = f"{kind.title()} {number}."
            caption = (f"<figcaption><strong>{tag}</strong> {desc}</figcaption>"
                       if self.web else f"**{tag}** {desc}")
        if kind == "figure":
            alt = re.search(r"\\Description\{(.+)\}", raw)[1]
            name = re.search(r"figures-twocolumn/(\w+)\.pdf", raw)[1]
            path = f"figures/{name}.png"
            if self.web:
                data = base64.b64encode(Path("build",path).read_bytes()).decode()
                value = f'<img alt="{html.escape(alt)}" src="data:image/png;base64,{data}">'
            else:
                value = f"![{alt}]({path})"
        else:
            rows = []
            groups = []
            for line in lines:
                if not line.endswith(r"\\"):
                    continue
                fields = [x.strip() for x in line[:-2].split("&")]
                for i, cell in enumerate(fields):
                    if m := re.fullmatch(r"\\multicolumn\{(\d+)\}\{c\}\{(.+)\}", cell):
                        groups.extend([m[2]]*int(m[1]))
                    elif r"\multicolumn" in line:
                        groups.append("")
                if r"\multicolumn" not in line:
                    rows.append([self.inline(re.sub(r"^\\thd\{(.*)\}$",r"\1",x)) for x in fields])
            if len(rows)<2 or any(len(row) != len(rows[0]) for row in rows):
                raise ValueError(raw)
            if groups:
                if len(groups)!=len(rows[0]):
                    raise ValueError(raw)
                names = [self.inline(re.sub(r"^\\thd\{(.*)\}$",r"\1",x)) for x in groups]
                rows[0] = [(a+" · "+b) if a else b for a,b in zip(names,rows[0])]
            if self.web:
                value = '<div class="scroll"><table><thead><tr>'
                value += "".join('<th scope="col">'+x+'</th>' for x in rows[0])+"</tr></thead><tbody>"
                for row in rows[1:]:
                    value += "<tr>"+"".join(f"<td>{x}</td>" for x in row)+"</tr>"
                value += "</tbody></table></div>"
            else:
                rows.insert(1, ["---"]*len(rows[0]))
                value = "\n".join("| " + " | ".join(row) + " |" for row in rows)
        self.out.append(mark + (f"<figure>{value}{caption}</figure>" if self.web
                                else value + "\n\n" + caption))

    def build(self):
        lines = iter(s.strip() for s in body.splitlines())
        for line in lines:
            if line in ("",r"\end{abstract}",r"\end{thebibliography}"):
                continue
            if line == r"\begin{abstract}":
                self.heading("abstract","Abstract")
                continue
            if line.startswith(r"\begin{thebibliography}"):
                self.heading("references","References")
                continue
            if bib := re.fullmatch(r"\\bibitem\{(b\d+)\} (.*)",line):
                mark = self.mark("bib-" + bib[1])
                label = cites[bib[1]]
                entry = self.inline(bib[2])
                self.out.append(mark + (f'<p class="bib"><b>[{label}]</b> {entry}</p>'
                                        if self.web else f"**&#91;{label}&#93;** {entry}"))
                continue
            if m := re.fullmatch(r"\\section\*\{(.+)\}",line):
                self.heading(m[1].lower(),m[1])
                continue
            if m := re.fullmatch(r"\\(statement|microhead)\{(.+)\}",line):
                name = self.inline(m[2])
                if m[1]=="statement":
                    self.claim+=1
                    key = re.match(r"(\w+) (\d+)",name)
                    mark = self.mark(key[1].lower()+"-"+key[2])
                    self.out.append(mark+(f'<section class="claim"><h4>{name}</h4>' if self.web else "#### "+name))
                else:
                    key = re.match(r"(Lemma|Proposition|Algorithm) (\d+)",name)
                    mark = self.mark(key[1].lower()+"-"+key[2]) if key else ""
                    self.out.append(mark+(f'<h4>{name}</h4>' if self.web else "#### "+name))
                continue
            if line == r"\endstatement":
                if self.web:
                    self.out.append("</section>")
                continue
            if line == r"\qed":
                self.out.append('<div class="qed">□</div>' if self.web else "□")
                continue
            m = re.search(r"\\label\{([^}]+)\}$", line)
            label = m[1] if m else ""
            if m:
                line = line[:m.start()]
            if section := re.fullmatch(r"\\(section|subsection)\{(.+)\}", line):
                if section[1] == "section":
                    self.sec += 1
                    self.sub = 0
                else:
                    self.sub += 1
                number = str(self.sec) + (f".{self.sub}" if self.sub else "")
                if label and labels[label] != number:
                    raise ValueError(label)
                key = label or "section-" + number.replace(".", "-")
                self.heading(key, number + "  " + self.inline(section[2]), 3 if self.sub else 2)
            elif line in (r"\[", r"\begin{equation}", r"\begin{align*}"):
                end = r"\]" if line == r"\[" else line.replace("begin", "end")
                parts = []
                for part in lines:
                    if part == end:
                        break
                    if found := re.fullmatch(r"\\label\{([^}]+)\}",part):
                        label = found[1]
                    else:
                        parts.append(part)
                else:
                    raise ValueError("Unterminated display")
                if "align" in line:
                    parts = [r"\begin{aligned}", *parts, r"\end{aligned}"]
                self.display("\n".join(parts), label)
            elif figure := re.match(r"\\begin\{(table|figure|center)\}", line):
                block = []
                for part in lines:
                    if part == r"\end{" + figure[1] + "}":
                        break
                    block.append(part)
                self.illustration(block, figure[1])
            elif env := re.fullmatch(r"\\begin\{(\w+)\}(?:\[(.*)\])?", line):
                kind, note = env.groups()
                if kind in ("itemize", "enumerate"):
                    self.list_type = "ul" if kind == "itemize" else "ol"
                    self.item = 0
                    if self.web:
                        self.out.append(f"<{self.list_type}>")
                else:
                    raise ValueError(line)
            elif end := re.fullmatch(r"\\end\{(\w+)\}",line):
                if end[1] not in ("itemize","enumerate"):
                    raise ValueError(line)
                if self.web:
                    self.out.append(f"</li></{self.list_type}>")
                self.list_type = None
            elif item := re.fullmatch(r"\\item(?:\[(.+?)\])? (.+)", line):
                self.item += 1
                prefix = item[1]
                text = self.inline(item[2])
                if self.web:
                    style = ' style="list-style:none"' if prefix else ""
                    self.out.append(("</li>" if self.item>1 else "") + f"<li{style}>"
                                    + (f"<b>{prefix}</b> " if prefix else "") + text)
                else:
                    lead = f"{self.item}." if self.list_type == "ol" else "-"
                    self.out.append((f"**{prefix}**" if prefix else lead) + " " + text)
            else:
                if label:
                    raise ValueError("Unexpected label: " + label)
                self.paragraph(line)

        missing = self.links.union(map(anchor, labels)) - self.anchors
        if missing:
            raise ValueError(f"Missing anchors {missing}")
        contents = "\n".join(self.toc)
        article = "\n\n".join(self.out)
        if self.web:
            layout = Path("tools/reader.html").read_text()
            page = (layout.replace("@@TITLE@@", html.escape(title))
                    .replace("@@AUTHOR@@", html.escape(author))
                    .replace("@@SITE@@", site)
                    .replace("@@LICENSE@@",license_url)
                    .replace("@@REPO@@", repo)
                    .replace("@@DATE@@", published.strftime("%Y/%m/%d"))
                    .replace("@@DESCRIPTION@@", html.escape(description))
                    .replace("@@SCHEMA@@", article_metadata())
                    .replace("@@MIT@@", Path("LICENSES/MIT.txt").read_text().strip())
                    .replace("@@BYLINE@@", html.escape(author + " · " + revision))
                    .replace("@@CONTENTS@@", contents).replace("@@PAPER@@", article))
            page = render_math(page)
            # GitHub Pages passes the included HTML through Liquid.
            if "{{" in page or "{%" in page or "@@" in page:
                raise ValueError("Unresolved template marker or Liquid expression in the HTML")
            return page
        return (f"# {title}\n\n{author} · {revision} · [CC BY 4.0]({license_url})\n\n"
                f"[Read online]({site}) · [PDF](paper.pdf) · [HTML for download](paper.html) · [LaTeX](paper.tex)"
                " · [Reproducibility](checks/README.md) · [Trace studies](trace-validation/README.md)\n\n"
                f"## Contents\n\n{contents}\n\n{article}\n")


if __name__ == "__main__":
    markdown = Reader(False).build()
    reader = Reader(True)
    webpage = reader.build()
    Path("build/paper.md").write_text(markdown)
    Path("build/paper.html").write_text(webpage)
    print(f"{reader.claim} statements, {len(reader.anchors)} anchors, "
          f"{len(cites)} references, {len(equations)} math expressions.")
