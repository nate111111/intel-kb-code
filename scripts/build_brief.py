"""Render docs/BRIEF.md (+ the main guides) into docs/BRIEF.html: one self-contained,
offline page (no external fonts, scripts or images) that also prints cleanly to PDF.

    python scripts/build_brief.py            # writes docs/BRIEF.html
    # PDF: open BRIEF.html in a browser and print, or:
    # chrome --headless --print-to-pdf=docs/BRIEF.pdf docs/BRIEF.html
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
GUIDES = [("install", "Install and run", ROOT / "INSTALL.md"), ("agents", "Agent guide", DOCS / "AGENTS.md"),
          ("review", "Reviewer guide", DOCS / "REVIEW_FLOW.md"), ("discovery", "Discovery task", ROOT / "DISCOVERY_TASK.md"),
          ("conventions", "Conventions", DOCS / "CONVENTIONS.md")]

ARROW = ('<defs><marker id="{id}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" '
         'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" class="ah"/></marker></defs>')


def box(x, y, w, h, name, body="", body2="", accent=False, cls=""):
    c = "box accent" if accent else f"box {cls}"
    cx = x + w / 2
    t = [f'<rect class="{c}" x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>']
    if body2:
        t.append(f'<text class="nm" x="{cx}" y="{y + 24}">{name}</text>')
        t.append(f'<text class="sb" x="{cx}" y="{y + 42}">{body}</text>')
        t.append(f'<text class="sb" x="{cx}" y="{y + 58}">{body2}</text>')
    elif body:
        t.append(f'<text class="nm" x="{cx}" y="{y + 24}">{name}</text>')
        t.append(f'<text class="sb" x="{cx}" y="{y + 42}">{body}</text>')
    else:
        t.append(f'<text class="nm" x="{cx}" y="{y + h / 2 + 5}">{name}</text>')
    return "".join(t)


def arch_svg() -> str:
    m = "url(#a1)"
    lines = [("M194 104V138",), ("M566 104V138",), ("M380 196V230",), ("M119 268V198",), ("M134 356V390",),
             ("M626 392V358",), ("M134 448V482",), ("M380 448V482",), ("M626 484V450",)]
    paths = "".join(f'<path d="{d[0]}" marker-end="{m}"/>' for d in lines)
    paths += f'<path d="M380 542V574" marker-start="{m}" marker-end="{m}"/>'
    return ('<svg viewBox="0 0 760 650" role="img" aria-label="Every answer traces back to a source snapshot">'
            + ARROW.format(id="a1")
            + f'<g class="ln">{paths}</g>'
            + box(24, 48, 340, 56, "Sources", "Word, PowerPoint, Confluence, PDF, Excel")
            + box(396, 48, 340, 56, "OCR and vision APIs", "Scanned pages and images only")
            + box(24, 140, 712, 56, "Ingestion pipeline", "Parse, snapshot + original, card and candidate facts by the LLM")
            + '<text class="lb" x="127" y="221">guides extraction</text>'
            + '<rect class="zone" x="24" y="232" width="712" height="124" rx="12"/>'
            + '<text class="zn" x="720" y="256" text-anchor="end">KB repo in Git: the master copy</text>'
            + box(40, 268, 158, 72, "Ontology", "OWL + SHACL", "human-approved")
            + box(214, 268, 158, 72, "Sources + cards", "snapshots, anchors", "document cards")
            + box(388, 268, 158, 72, "Candidate facts", "quotes checked", "claim-checked")
            + box(562, 268, 158, 72, "Approved facts", "one file per entity", "+ approved wiki", accent=True)
            + '<text class="lb" x="634" y="380">merges</text>'
            + box(24, 392, 220, 56, "Index (LanceDB)", "BM25 x2, names, BGE-M3")
            + box(270, 392, 220, 56, "Confluence RAG", "federated, unverified")
            + box(516, 392, 220, 56, "Review policy", "AI reviewer + people")
            + '<text class="lb" x="634" y="472">proposals</text>'
            + box(24, 484, 712, 56, "MCP server: one endpoint for all KBs",
                  "search · get_entity · explain_fact · cite · verify_answer · propose_change · propose_finding")
            + box(24, 576, 712, 56, "T3 research agents", "Answers cite fact IDs and verified quotes, with an evidence table")
            + "</svg>")


def review_svg() -> str:
    m = "url(#a2)"
    W = 176
    p = [f'<path d="M200 96H250" marker-end="{m}"/>', f'<path d="M428 96H534" marker-end="{m}"/>',
         f'<path d="M600 136V206" marker-end="{m}"/>', f'<path d="M600 136V172H360V206" marker-end="{m}"/>',
         f'<path d="M600 136V172H150V206" marker-end="{m}"/>', f'<path d="M72 208V126" marker-end="{m}"/>',
         f'<path d="M360 264V326" marker-end="{m}"/>', f'<path d="M600 264V326" marker-end="{m}"/>']
    return ('<svg viewBox="0 0 760 400" role="img" aria-label="Only checked proposals reach the verified layer">'
            + ARROW.format(id="a2") + f'<g class="ln">{"".join(p)}</g>'
            + box(24, 68, W, 56, "Agent proposes", "change on a Git branch")
            + box(252, 68, W, 56, "Checks + AI review", "quotes, meaning, dupes")
            + '<polygon class="box" points="536,96 600,56 664,96 600,136"/><text class="nm" x="600" y="101">Route</text>'
            + '<text class="lb" x="255" y="164" text-anchor="middle">fails checks</text>'
            + '<text class="lb" x="480" y="164" text-anchor="middle">needs a person</text>'
            + '<text class="lb" x="612" y="196">low risk</text>'
            + '<text class="lb" x="80" y="150">returned with reason</text>'
            + box(24, 208, W, 56, "Rejected", "no source, or duplicate")
            + box(272, 208, W, 56, "Human review", "all, in shadow mode")
            + box(512, 208, W, 56, "AI or rule approves", "kinds switched to ai")
            + '<text class="lb" x="370" y="300">approves</text>'
            + box(272, 328, 416, 56, "Merged and re-indexed", "status, evidence, approver and decision logged in Git", accent=True)
            + "</svg>")


def slug(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def render(md_text: str, prefix: str) -> tuple[str, list[tuple[int, str, str]]]:
    body = markdown.markdown(md_text, extensions=["tables", "fenced_code", "sane_lists"])
    body = body.replace("<p><!-- DIAGRAM:architecture --></p>", f'<figure>{arch_svg()}</figure>')
    body = body.replace("<!-- DIAGRAM:architecture -->", f'<figure>{arch_svg()}</figure>')
    body = body.replace("<p><!-- DIAGRAM:review --></p>", f'<figure>{review_svg()}</figure>')
    body = body.replace("<!-- DIAGRAM:review -->", f'<figure>{review_svg()}</figure>')
    body = body.replace("<li>[ ] ", '<li class="todo">').replace("<li>[x] ", '<li class="done">')
    toc = []

    def h(mo):
        lvl, txt = int(mo.group(1)), mo.group(2)
        plain = re.sub("<[^>]+>", "", txt)
        hid = f"{prefix}-{slug(plain)}"
        if lvl in (2, 3):
            toc.append((lvl, hid, plain))
        return f'<h{lvl} id="{hid}">{txt}</h{lvl}>'
    body = re.sub(r"<h([1-4])>(.*?)</h\1>", h, body)
    return body, toc


CSS = """
:root{--bg:#fbfaf7;--panel:#ffffff;--ink:#1d1d1b;--muted:#5f5e5a;--line:#e4e1d8;--accent:#3f5bd8;--accent-soft:#eef1fd;
--code:#f3f1ea;--good:#2f7d4f;--zone:#f4f2ec}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--panel:#1f1f1d;--ink:#ecebe6;--muted:#a9a79f;--line:#33322e;
--accent:#8fa2ff;--accent-soft:#232a4a;--code:#262624;--good:#6cc58f;--zone:#22221f}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 -apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
.layout{display:grid;grid-template-columns:270px minmax(0,1fr);max-width:1240px;margin:0 auto}
nav{position:sticky;top:0;height:100vh;overflow:auto;padding:32px 20px 40px 28px;border-right:1px solid var(--line);font-size:14px}
nav .brand{font-weight:700;font-size:15px;letter-spacing:.2px;margin-bottom:4px}
nav .meta{color:var(--muted);font-size:12.5px;margin-bottom:20px}
nav .grp{text-transform:uppercase;letter-spacing:.08em;font-size:11px;color:var(--muted);margin:22px 0 6px}
nav a{display:block;color:var(--ink);text-decoration:none;padding:4px 8px;border-radius:6px;opacity:.85}
nav a:hover{background:var(--accent-soft);opacity:1}nav a.l3{padding-left:22px;font-size:13px;color:var(--muted)}
main{padding:48px 56px 96px;min-width:0}
.hero{background:linear-gradient(135deg,var(--accent-soft),transparent 70%);border:1px solid var(--line);border-radius:18px;padding:34px 36px;margin-bottom:36px}
.hero h1{margin:0 0 6px;font-size:34px;line-height:1.2;letter-spacing:-.4px}
.hero p{margin:0;color:var(--muted)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}.chip{font-size:12.5px;border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:4px 12px}
section.part{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:8px 36px 28px;margin:0 0 28px}
h1{font-size:28px}h2{font-size:23px;margin:34px 0 10px;padding-top:6px;letter-spacing:-.2px}
h3{font-size:18px;margin:26px 0 8px}h2+p,h3+p{margin-top:4px}
section.part>h1:first-child,section.part>h2:first-child{margin-top:26px}
#brief-tl-dr+ul{background:var(--accent-soft);border-radius:12px;padding:16px 20px 16px 38px}
p,li{max-width:78ch}a{color:var(--accent)}
code{font:13.5px/1.5 ui-monospace,SFMono-Regular,Consolas,Menlo,monospace;background:var(--code);padding:1px 5px;border-radius:5px}
pre{background:var(--code);padding:16px 18px;border-radius:12px;overflow:auto;border:1px solid var(--line)}pre code{padding:0;background:none}
table{border-collapse:separate;border-spacing:0;width:100%;margin:14px 0 20px;font-size:14.5px;border:1px solid var(--line);border-radius:12px;overflow:hidden}
th{background:var(--zone);text-align:left;font-weight:600}th,td{padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}
tr:last-child td{border-bottom:none}em{color:var(--muted)}
li.todo,li.done{list-style:none;margin-left:-20px}li.todo::before{content:"☐ ";color:var(--muted)}li.done::before{content:"☑ ";color:var(--good)}
figure{margin:18px 0 8px;padding:18px;border:1px solid var(--line);border-radius:14px;background:var(--bg)}
figure svg{width:100%;height:auto;display:block}
svg .box{fill:var(--panel);stroke:var(--muted);stroke-width:1.1}svg .accent{fill:var(--accent-soft);stroke:var(--accent);stroke-width:2}
svg .zone{fill:var(--zone);stroke:var(--line)}svg .ln path{fill:none;stroke:var(--muted);stroke-width:1.2}svg .ah{fill:var(--muted)}
svg text{font-family:-apple-system,"Segoe UI",Roboto,Arial,sans-serif;text-anchor:middle;fill:var(--ink)}
svg .nm{font-size:13.5px;font-weight:600}svg .sb{font-size:11.5px;fill:var(--muted)}svg .lb{font-size:11.5px;fill:var(--muted);text-anchor:start}
svg .zn{font-size:13.5px;font-weight:600;text-anchor:end}
.guide-head{display:flex;align-items:baseline;gap:12px}.guide-head .tag{font-size:12px;color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:2px 10px}
footer{color:var(--muted);font-size:13px;margin-top:40px}
@media (max-width:900px){.layout{display:block}nav{position:static;height:auto;border-right:none;border-bottom:1px solid var(--line)}main{padding:24px 16px}section.part{padding:4px 18px 18px}}
@media print{@page{size:A4;margin:16mm 14mm}:root{--bg:#fff;--panel:#fff;--zone:#f3f2ee;--code:#f3f1ea}
body{font-size:11pt}nav{display:none}.layout{display:block}main{padding:0}.hero{border:none;padding:0 0 10px;background:none}
section.part{border:none;padding:0;margin:0;break-before:page}section.part:first-of-type{break-before:auto}
h2,h3{break-after:avoid}figure,table,pre{break-inside:avoid}pre{white-space:pre-wrap;word-break:break-word}a{color:inherit;text-decoration:none}}
"""


def main() -> Path:
    brief_md = (DOCS / "BRIEF.md").read_text(encoding="utf-8")
    title_line, rest = brief_md.split("\n", 1)
    brief_html, toc = render(rest, "brief")
    parts = [f'<section class="part" id="brief">{brief_html}</section>']
    nav = ['<div class="grp">Brief</div>'] + [f'<a class="l{l}" href="#{i}">{html.escape(t)}</a>' for l, i, t in toc if l == 2]
    nav.append('<div class="grp">Guides</div>')
    for key, name, path in GUIDES:
        md = path.read_text(encoding="utf-8")
        md = re.sub(r"^# .*\n", "", md, count=1)
        body, _ = render(md, key)
        parts.append(f'<section class="part" id="{key}"><div class="guide-head"><h1>{name}</h1>'
                     f'<span class="tag">{path.relative_to(ROOT).as_posix()}</span></div>{body}</section>')
        nav.append(f'<a href="#{key}">{name}</a>')
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Intel KB: Brief</title><style>{CSS}</style></head>
<body><div class="layout"><nav><div class="brand">Intel KB</div><div class="meta">Final brief · approved 2026-12-05</div>
{''.join(nav)}</nav><main>
<header class="hero"><h1>Intel KB: Brief</h1>
<p>A closed-network knowledge base that research agents search, cite and extend. AI builds it; people decide what counts as true, helped by an AI reviewer that starts in shadow mode.</p>
<div class="chips"><span class="chip">Windows PC · no GPU · no Docker</span><span class="chip">Approved facts + sourced wiki</span>
<span class="chip">Verbatim, checked quotes</span><span class="chip">Hebrew-first search, BGE-M3</span><span class="chip">Shadow-first AI review</span>
<span class="chip">Nightly self-update</span></div></header>
{''.join(parts)}
<footer>Generated from <code>docs/BRIEF.md</code> and the repo guides by <code>scripts/build_brief.py</code>. Self-contained: works offline.</footer>
</main></div></body></html>"""
    out = DOCS / "BRIEF.html"
    out.write_text(page, encoding="utf-8")
    return out


if __name__ == "__main__":
    print(main())
