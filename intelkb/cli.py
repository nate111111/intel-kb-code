"""intelkb command line. Run `intelkb -h` or `intelkb <command> -h`."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import config


def _kbs(args, settings):
    from .kb import KB, Shared

    shared = Shared(settings)
    names = settings.kb_names() if getattr(args, "all", False) else [args.kb or settings.kb_names()[0]]
    return shared, [KB(n, shared).ensure() for n in names]


def _commit_leftovers(kb, message: str) -> None:
    """Commit what a manual run leaves on main (log.md, review/decisions.jsonl), as nightly does,
    and push it; no dirty main is left behind."""
    g = kb.git
    try:
        if g.current() == g.main and g.dirty() and g.commit_all(message):
            g.push_main()
    except Exception as e:                       # noqa: BLE001 - reported, never fatal
        print(f"intelkb: could not commit the run's log updates: {e}", file=sys.stderr)


def _print(obj):
    print(json.dumps(obj, indent=1, ensure_ascii=False, default=str))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="intelkb", description="Offline, human-verified knowledge base for agents")
    ap.add_argument("--settings", help="path to settings.toml (default: config/settings.toml or $INTELKB_SETTINGS)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def cmd(name, help_, multi=False):
        p = sub.add_parser(name, help=help_)
        p.add_argument("--kb", help="knowledge base name (default: first)")
        if multi:
            p.add_argument("--all", action="store_true", help="all knowledge bases")
        p.set_defaults(_multi=multi)
        return p

    cmd("init", "create/clone the KB repos from kb-template", multi=True)
    p = cmd("ingest", "ingest files or folders now (outside the nightly run)")
    p.add_argument("paths", nargs="+")
    p.add_argument("--no-push", action="store_true")
    p = cmd("nightly", "run the nightly cycle (ingest, propose, wiki, digest, index)", multi=True)
    p.add_argument("--ignore-window", action="store_true", help="run now, ignoring [schedule] window")
    p.add_argument("--budget", type=int, help="LLM call budget for this run")
    cmd("poll", "pull merged changes, stamp approvals, re-index (run every few minutes)", multi=True)
    cmd("propose", "turn pending candidate facts into proposals / merge requests")
    cmd("wiki", "regenerate stale topic, concept and comparison pages (merge request)")
    p = cmd("index", "update the search index from the KB repo", multi=True)
    p.add_argument("--rebuild", action="store_true", help="build a new generation from the KB repo, then switch")
    p.add_argument("--rollback", action="store_true", help="switch back to the previous index generation")
    p.add_argument("--status", action="store_true", help="show the index generations and their sizes")
    p = cmd("search", "search like an agent would")
    p.add_argument("query")
    p.add_argument("-k", type=int, default=10)
    p.add_argument("--no-external", action="store_true")
    p.add_argument("--deep", action="store_true", help="re-rank the top results ([search] rerank must allow it)")
    p.add_argument("--explain", action="store_true",
                   help="also show lanes run, weights, counts per stage, timings and query rewrites")
    p = cmd("cite", "verify a quote and get its citation key")
    p.add_argument("quote")
    p.add_argument("--source", help="source id or citation key")
    p = cmd("verify-answer", "check citations in an answer file")
    p.add_argument("file")
    p = cmd("check", "validate the verified layer (quotes, ontology, references) + wider health checks")
    p.add_argument("--shacl", action="store_true")
    p.add_argument("--core-only", action="store_true", help="skip the wider checks (orphans, gaps in coverage, ...)")
    p = cmd("gaps", "searches that found no approved answer, grouped (what to ingest or review next)")
    p.add_argument("--days", type=float, default=7)
    p = cmd("discover", "study sample sources and propose ontology, topics and settings")
    p.add_argument("--sample", type=int, default=40)
    p.add_argument("--rag-query", action="append", default=[], help="Confluence RAG queries to include")
    # --- ontology method (research C1-C5; docs/ONTOLOGY_GUIDE.md) ---
    p = cmd("questions-draft", "AI drafts competency questions from sample sources (merge request; merging approves)")
    p.add_argument("--sample", type=int, default=30)
    p.add_argument("--seed", action="append", default=[], help="a question you want included (repeatable)")
    p.add_argument("--no-branch", action="store_true", help="only print the drafts, make no branch")
    p.add_argument("--hints", help="extra input: an outline file, e.g. the questions_hints.md seed of `import-kb`")
    # --- import knowledge bases built earlier by AI (importkb.py, docs/IMPORT_KB.md) ---
    p = cmd("import-kb", "import an AI-built KB folder as UNVERIFIED material (report; branch + merge request)")
    p.add_argument("folder", nargs="?", help="the folder (default: the [[import_kb.folders]] entry named --name)")
    p.add_argument("--name", required=True, help="label of this imported KB, e.g. old-wiki (part of every source key)")
    p.add_argument("--dry-run", action="store_true", help="scan and write the report only (always so on a label's first run)")
    p.add_argument("--seeds", help="comma list: aliases,topics,questions,eval or all (default [import_kb] seeds)")
    p.add_argument("--budget", type=int, help="LLM call budget for fact extraction ([import_kb] extract_facts)")
    p.add_argument("--merge-local", action="store_true", help="KB without a remote only: fast-forward local main")
    cmd("ontology-test", "ontology checks: structure, versions, vocabularies, competency questions as yes/no tests")
    p = cmd("ontology-stats", "one-value rules from the data: which properties have one value per subject")
    p.add_argument("--json", action="store_true", help="print JSON instead of writing discovery/cardinality.md")
    p = cmd("ontology-migrate", "re-map facts from deprecated ontology terms to their replacements (merge request)")
    p.add_argument("--dry-run", action="store_true")
    # --- eval / measurement (pilot) ---
    p = cmd("agent-eval", "grade research agents' answers and runs (citations, coverage, refusals, calls, pass^k)")
    p.add_argument("questions", help="questions file (intelkb eval format + required / outdated)")
    p.add_argument("runs", help="runs JSONL: one line per question and trial (docs/AGENT_EVAL.md)")
    p.add_argument("--label", default="")
    p.add_argument("--out", help="output folder (default [agent_eval] results_dir/<date>-<label>)")
    p = cmd("eval", "pilot evaluation: each search configuration against a questions file")
    p.add_argument("questions")
    p.add_argument("-k", type=int, default=None, help="top k (default [eval] k)")
    p.add_argument("--label", default="", help="name for this run, e.g. baseline or strict-review")
    p.add_argument("--configs", help="comma list, e.g. verified,wiki,document,fused (default [eval] configs)")
    p.add_argument("--answers", action="store_true", help="also write and grade answers per configuration (LLM)")
    p.add_argument("--compare", help="results folder or results.json of an earlier run to diff against")
    p.add_argument("--out", help="output folder (default [eval] results_dir/<date>-<label>)")
    p = cmd("review-audit", "how often the AI reviewer agrees with people, per kind of change")
    p.add_argument("--file", help="decisions file (default <kb repo>/review/decisions.jsonl)")
    p.add_argument("--md", action="store_true", help="print a markdown table instead of JSON")
    p = cmd("stats", "pipeline and review metrics: throughput, quotes, backlog, usage, gaps")
    p.add_argument("--days", type=int, default=30)
    # --- revert (revert.py): undo one reviewer's approvals in a period, as a merge request ---
    p = cmd("revert", "undo what one reviewer approved in a period (new branch + merge request, never main)")
    p.add_argument("--by", required=True, help="ai | auto | human | ai:<model> | human:<name>")
    p.add_argument("--since", help="YYYY-MM-DD (inclusive)")
    p.add_argument("--until", help="YYYY-MM-DD (inclusive)")
    p.add_argument("--kind", help="comma list, e.g. new_fact,new_entity,wiki_page (default: all)")
    p.add_argument("--dry-run", action="store_true", help="only list what would be reverted")
    p = cmd("export", "export the verified layer as Turtle (RDF) with provenance")
    p.add_argument("out")
    cmd("reset-proposed", "forget which candidates were already proposed (re-propose next run)")
    cmd("doctor", "check settings, repos, endpoints and models", multi=True)
    # --- migrate (migrations/): bring a KB's data format up to this code, as a merge request ---
    p = cmd("migrate", "upgrade a KB's data format (new branch + merge request, never main)", multi=True)
    p.add_argument("--dry-run", action="store_true", help="only show the steps and how many files each changes")
    p.add_argument("--merge-local", action="store_true",
                   help="KB without a remote only: fast-forward local main to the migration branch")
    p = cmd("findings", "list saved findings (verified agent answers); --stale: only those whose facts changed")
    p.add_argument("--stale", action="store_true")
    # --- reprocess (prompt or model changed; reprocess.py) ---
    p = cmd("reprocess", "re-run cards/facts/wiki/working/review for items made by an older prompt or model")
    p.add_argument("--job", default="all", choices=["cards", "facts", "wiki", "working", "review", "all"])
    p.add_argument("--prompt-version-below", type=int, dest="below", help="only items whose job prompt number is below N")
    p.add_argument("--model", help="only items made by this model")
    p.add_argument("--source", help="only this source id (doc-...)")
    p.add_argument("--since", help="only items made on or after YYYY-MM-DD")
    p.add_argument("--budget", type=int, help="most LLM calls to spend")
    p.add_argument("--limit", type=int, help="most items per job")
    p.add_argument("--dry-run", action="store_true", help="only list what would be re-run")
    # --- claim checker threshold (nli.py) ---
    p = sub.add_parser("calibrate-meaning", help="pick the claim-checker threshold from your own labelled pairs")
    p.add_argument("file", help="CSV with columns premise, hypothesis, label (1 supported / 0 not), optional score")
    # --- citations and Word export (notes.py, sourceinfo.py, docx_export.py) ---
    p = cmd("export-docx", "write a page or an answer file as Word with real footnotes or endnotes")
    p.add_argument("what", help="page id (wiki/payments, concepts/x, findings/x, working/overview) or a .md file")
    p.add_argument("-o", "--out", required=True, help="output .docx")
    p.add_argument("--style", choices=["footnote", "endnote"], help="default: [citations] style")
    p.add_argument("--reference-docx", help="organisation template .docx (styles, page setup)")
    p.add_argument("--title", help="title on top (default: the page title)")
    p = cmd("classify-sources", "re-run item type detection (item / synthesis, item ids, mentions) for every source")
    p.add_argument("--force", action="store_true", help="also sources marked source_info_manual: true")
    # --- names across scripts (names.py, docs/NAMES.md) ---
    p = cmd("names", "names across scripts: keys, test a pair, measure, duplicates, merge / undo / split / never-merge")
    p.add_argument("action", choices=["key", "match", "eval", "duplicates", "merges", "merge", "unmerge", "split",
                                      "never-merge", "pending", "decide", "shadow"])
    p.add_argument("args", nargs="*", help="key NAME | match NAME_A NAME_B | eval [PAIRS.csv] | merge KEEP_ID DROP_ID "
                                          "| unmerge MERGE_ID | split ENTITY_ID NEW_NAME FACT_ID... "
                                          "| never-merge A B | pending | decide ITEM merge|apart|unsure | shadow")
    p.add_argument("--ai", action="store_true", help="eval PAIRS.csv: the AI decides each pair (merge/apart/unsure)")
    p.add_argument("--show-ai", action="store_true", help="pending: also show the AI's call (default: hidden, E5)")
    p.add_argument("--limit", type=int, default=None, help="shadow: most pairs the AI decides now")
    p.add_argument("--type", help="entity type (Person, Organization, System, ...)")
    p.add_argument("--why", default="", help="reason, recorded with the change")
    p.add_argument("--by", default="", help="who decided (default: your user name)")
    p.add_argument("--alias", action="append", default=[], help="split: alias that moves to the new entity")
    p.add_argument("--corroborated", action="store_true",
                   help="match/eval: score as if a second signal (shared source, neighbour or id) were present")
    p.add_argument("--direct", action="store_true",
                   help="apply on main now instead of a branch + merge request (KBs without review by merge request)")
    # --- tradecraft (tradecraft.py, ach.py; docs/TRADECRAFT.md) ---
    p = cmd("ach", "Analysis of Competing Hypotheses from KB facts: ranked table, diagnostic and weak evidence")
    p.add_argument("file", help="YAML or JSON with question, hypotheses, evidence (fact ids), ratings")
    p.add_argument("--as-of", help="judge facts as true on this date (world time)")
    p.add_argument("--known-at", help="only what the KB held on this date (KB time)")
    p.add_argument("--ai", action="store_true", help="let the AI draft empty cells (needs [tradecraft] ach_ai = true)")
    p.add_argument("--json", action="store_true", help="print JSON instead of markdown")
    p.add_argument("-o", "--out", help="write the markdown table to this file")
    p = cmd("grade-sources", "AI proposes grades for ungraded sources now (branch + merge request; merging confirms)")
    p.add_argument("--limit", type=int, help="most sources (default: grading.yaml ai.max_per_night)")
    p = cmd("lint-language", "check a text for vague hedges and mixed likelihood / confidence (probability.yaml)")
    p.add_argument("file", help="markdown or text file")
    sub.add_parser("serve", help="start the MCP server for all KBs")
    # --- backup / restore (intelkb/backup.py) ---
    p = cmd("backup", "zip each KB's local state (index, originals, queues) with a checksum manifest", multi=True)
    p.add_argument("--dest", default=None, help="folder for the zips (default: <repo>/backups)")
    p.add_argument("--no-originals", action="store_true", help="leave originals out (backup.ps1 copies them separately)")
    p.add_argument("--repo", choices=["auto", "yes", "no"], default="auto",
                   help="include the KB repo: auto = only KBs without git_remote")
    p = sub.add_parser("restore", help="unpack a backup zip into a folder and verify it")
    p.add_argument("archive")
    p.add_argument("--target", required=True, help="folder to restore into (<target>/<kb>/...)")
    p = cmd("review-session", "review a short batch: evidence first, the AI's verdict after your call (E5)")
    p.add_argument("--reviewer", required=True, help="your name (logged as human:<name>)")
    p.add_argument("--batch", type=int, help="items in this session ([review_screen] batch_size)")
    p.add_argument("--minutes", type=float, help="hard stop ([review_screen] minutes)")
    p = cmd("review-calibrate", "set the AI reviewer's score threshold per kind from shadow data (E2)")
    p.add_argument("--file", help="decisions.jsonl (default: the KB's review/decisions.jsonl)")
    cmd("models", "show model tiers, endpoints and which model or agent does each AI job")
    p = cmd("jobs", "agent work queue: jobs waiting for, claimed by, or done by agents")
    p.add_argument("--cleanup", action="store_true", help="delete done/failed jobs older than keep_done_days")
    p = cmd("restore-test", "restore drill: backup -> restore into a scratch folder -> verify -> clean up", multi=True)
    p.add_argument("--keep", action="store_true", help="keep the scratch folder for inspection")

    # --- governance, security and operations (docs/GOVERNANCE.md; research I1-I7) ---
    p = sub.add_parser("agent-token", help="per-agent MCP tokens: add (shown once), list, revoke")
    p.add_argument("action", choices=["add", "list", "revoke"])
    p.add_argument("agent", nargs="?", help="agent id (add) or token id / agent id (revoke)")
    p.add_argument("--scopes", help="comma list of read,propose (default [agents] default_scopes)")
    p.add_argument("--days", type=int, help="expiry in days, 0 = never (default [agents] default_days)")
    p.add_argument("--rate", type=float, help="calls per minute, 0 = no limit")
    p.add_argument("--clearance", default="", help="highest [access] level this agent may see (used when enforce = true)")
    p.add_argument("--compartments", default="", help="comma list of need-to-know tags")
    p.add_argument("--note", default="")
    p = sub.add_parser("audit", help="audit log of MCP tool calls: verify the hash chain, report, anchor in Git")
    p.add_argument("action", choices=["verify", "report", "anchor", "prune"])
    p.add_argument("--days", type=float, default=1)
    p = sub.add_parser("secret", help="secrets in Windows Credential Manager ([secrets] store); values never shown")
    p.add_argument("action", choices=["set", "check", "delete"])
    p.add_argument("name", help="the name the settings use, e.g. INTELKB_LLM_KEY")
    p = sub.add_parser("service-xml", help="write the WinSW service configuration (scripts\\service.ps1 uses it)")
    p.add_argument("--out", required=True)
    p.add_argument("--root", help="install folder the service runs from (default: this one)")
    p = cmd("label", "permission labels on a source or fact: show or set (classification, compartments, owner)")
    p.add_argument("action", choices=["show", "set"])
    p.add_argument("item", help="doc-... or f-...")
    p.add_argument("--classification")
    p.add_argument("--compartments", help="comma list; '' clears")
    p.add_argument("--owner")
    p.add_argument("--retention-class", dest="retention_class", help="retention class of a source")
    p = cmd("hold", "legal holds: sources that are never purged or expired")
    p.add_argument("action", choices=["add", "remove", "list"])
    p.add_argument("id", nargs="?", help="hold id (remove)")
    p.add_argument("--source", action="append", default=[], help="doc-... (repeat)")
    p.add_argument("--path-glob", default="", help="origin path pattern, e.g. '*/case-17/*'")
    p.add_argument("--reason", default="")
    p.add_argument("--by", default="")
    p = cmd("retract", "Tier A deletion: retract sources or facts, history kept (branch + merge request)")
    p.add_argument("items", nargs="+", help="doc-... and/or f-...")
    p.add_argument("--reason", required=True)
    p.add_argument("--by", required=True, help="who asks for it")
    p.add_argument("--dry-run", action="store_true")
    p = cmd("purge", "Tier B legal erasure of a retracted source (plan only unless --execute)")
    p.add_argument("source", help="doc-...")
    p.add_argument("--reason", default="")
    p.add_argument("--by", default="")
    p.add_argument("--execute", action="store_true", help="delete local copies and files on main, write the register")
    p = cmd("retention", "sources past their retention period; --propose opens a retraction merge request")
    p.add_argument("--propose", action="store_true")
    p = cmd("reports", "wrong-fact reports from agents and people: list, add, close")
    p.add_argument("action", choices=["list", "add", "close"])
    p.add_argument("id", nargs="?", help="fact id (add) or report id (close)")
    p.add_argument("--problem", default="")
    p.add_argument("--note", default="")
    p.add_argument("--by", default="")
    p.add_argument("--status", default="open", help="list: open | closed | all")
    p = cmd("watchdog", "check last successes, disk, server, test questions, auth failures; exit 1 on FAIL", multi=True)
    p.add_argument("--canary", action="store_true", help="run the test questions now")

    # --- maintenance inside (docs/MAINTAINING.md, docs/UPDATING.md) ---
    p = sub.add_parser("report-out", help="status report safe to take outside: versions, settings, errors, counts; "
                                          "no document text, names, hosts or paths")
    p.add_argument("--kb", help="only this KB (default: all)")
    p.add_argument("--since", help="errors and runs since: 7d, 48h or YYYY-MM-DD (default 7d)")
    p.add_argument("--out", default=".", help="folder for report-out-<date>.md and .json (default: this folder)")
    p.add_argument("--no-doctor", action="store_true", help="skip the doctor checks (they contact the servers)")
    p.add_argument("--results", action="append", default=[],
                   help="a stress or self-test results folder to include (repeatable; found by itself at the repo root)")
    p = sub.add_parser("version", help="code, data format, packages; --check-update compares with a new version")
    p.add_argument("--check-update", metavar="PATH", help="folder of the new code (a clone or unpacked bundle)")
    p.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):          # Windows consoles default to cp1252/cp437
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    s = config.load(args.settings)
    # --- process-safe log file for Python logging (logsetup.py; [log] file_dir, "" = off)
    if s.get("log.file_dir", "../logs"):
        try:
            from .logsetup import setup_logging
            setup_logging(s.resolve(s.get("log.file_dir", "../logs")), level=20)
        except Exception:
            pass
    # --- model files: fail early and clearly if a bundled model is missing or changed (models.py)
    if args.cmd in ("serve", "nightly", "ingest", "index", "reprocess"):
        from . import models
        bad = models.startup_check(s)
        if bad:
            print("Model check failed:\n  " + "\n  ".join(bad) +
                  "\nCopy offline\\models again from the bundle (or set [models] verify = \"off\").", file=sys.stderr)
            return 2

    if args.cmd == "serve":
        from .server import run
        run(s); return 0
    if args.cmd == "calibrate-meaning":                        # --- claim checker (nli.py)
        from . import nli
        rows = nli.read_csv(Path(args.file))
        scorer = nli.get_scorer(s) if any(r.get("score") in (None, "") for r in rows) else None
        if scorer is None and any(r.get("score") in (None, "") for r in rows):
            print("No claim-checker model available ([meaning] model_path) and the file has no score column.")
            return 1
        res = nli.calibrate(rows, scorer)
        _print(res)
        print(f"\nSet [meaning] threshold = {res['chosen']['threshold']} in config/settings.toml")
        return 0
    if args.cmd in ("backup", "restore", "restore-test"):      # --- backup / restore
        return _backup_cmd(args, s)
    if args.cmd == "models":                                   # --- model routing (routing.py)
        from . import routing
        print("\n".join(routing.describe(s)))
        for prob in routing.problems(s):
            print(f"WARN {prob}")
        return 0
    if args.cmd == "report-out":                               # --- report for outside help (reportout.py)
        from . import reportout
        try:
            rep = reportout.build(s, kb=args.kb, since=reportout.parse_since(args.since), doctor=not args.no_doctor,
                                  extra_dirs=[Path(x) for x in args.results])
        except (KeyError, ValueError) as e:
            print(f"report-out: {e}", file=sys.stderr)
            return 2
        md, js = reportout.write(rep, Path(args.out))
        print(f"Wrote {md} and {js}. Read it before it leaves the network.")
        return 0
    if args.cmd == "version":                                  # --- versions and update check (updatecheck.py)
        from . import updatecheck
        if args.check_update:
            res = updatecheck.check(s, Path(args.check_update))
            if args.json:
                _print(res)
            else:
                print("\n".join(updatecheck.lines(res)))
            return 0 if res.get("ok", True) else 1
        from . import reportout
        v = reportout.versions(s)
        _print(v) if args.json else print("\n".join(updatecheck.version_lines(s, v)))
        return 0
    if args.cmd in ("agent-token", "audit", "secret", "service-xml"):   # --- governance without a KB
        return _gov_cmd(args, s)

    shared, kbs = _kbs(args, s)
    kb = kbs[0]
    from .migrations import FormatError, check as format_check   # data format guard (docs/DATA_FORMAT.md)
    try:
        if args.cmd == "migrate":
            from . import migrations
            out = [migrations.run(k, dry_run=args.dry_run, merge_local=args.merge_local) for k in kbs]
            _print(out if len(out) > 1 else out[0])
            return 0
        if args.cmd not in ("init", "doctor", "poll"):      # poll must still pull a migration merge
            for k in kbs:
                format_check(k, "read")
        if args.cmd in ("ingest", "propose", "wiki", "questions-draft", "review-session", "label", "hold") or \
                (args.cmd in ("revert", "ontology-migrate", "retract", "import-kb") and not args.dry_run) or \
                (args.cmd == "purge" and args.execute) or \
                (args.cmd == "names" and args.action in ("merge", "unmerge", "split", "never-merge", "decide", "shadow")):
            # writers: hold the KB write lock (locks.py; it also checks the data format)
            from .locks import kb_write_lock
            with kb_write_lock(kb, what=args.cmd):
                return _run(args, s, kb, kbs)
        return _run(args, s, kb, kbs)
    except FormatError as e:
        print(f"intelkb: {e}", file=sys.stderr)
        return 3
    except Exception as e:                          # a damaged search index: one clear line, no traceback
        from .index import IndexDamaged, _is_damage
        if isinstance(e, IndexDamaged):
            print(f"intelkb: {e}", file=sys.stderr)
            return 4
        if args.cmd in ("search", "cite", "verify-answer", "eval") and _is_lance(e) and _is_damage(e):
            print(f"intelkb: {IndexDamaged(kb.name if len(kbs) == 1 else None, f'{type(e).__name__}: {str(e)[:160]}')}",
                  file=sys.stderr)
            return 4
        raise


def _is_lance(e: BaseException) -> bool:
    """The error came from the search index library (LanceDB / Arrow), not from our own code."""
    import traceback as _tb
    return any(("lance" in (f.filename or "").lower() or "pyarrow" in (f.filename or "").lower())
               for f in _tb.extract_tb(e.__traceback__)) or "lance" in type(e).__module__.lower()


def _run(args, s, kb, kbs) -> int:
    if args.cmd == "export-docx":                    # --- Word export with real notes
        from pathlib import Path as _P

        from . import docx_export
        kb.activate_schema()
        try:
            md, title = docx_export.load_input(kb, args.what)
        except (FileNotFoundError, ValueError) as e:
            print(f"export-docx: {e}", file=sys.stderr)
            return 2
        res = docx_export.export(md, _P(args.out), args.style, _P(args.reference_docx) if args.reference_docx else None,
                                 args.title or title, kb)
        _print({"out": args.out, **res})
        return 0 if res["ok"] else 1
    if args.cmd == "ach":                            # --- tradecraft (docs/TRADECRAFT.md)
        from . import ach
        try:
            spec = ach.load_file(args.file)
            if args.as_of:
                spec["as_of"] = args.as_of
            if args.known_at:
                spec["known_at"] = args.known_at
            res = ach.build(kb, spec, use_ai=args.ai)
        except (OSError, ValueError) as e:
            print(f"ach: {e}", file=sys.stderr)
            return 2
        md = ach.markdown(res)
        if args.out:
            Path(args.out).write_text(md, encoding="utf-8")
        if args.json:
            _print(res)
        elif not args.out:
            print(md)
        return 0
    if args.cmd == "grade-sources":
        from . import tradecraft
        from .pipeline import RunLog
        from .locks import kb_write_lock
        with kb_write_lock(kb, what="grade-sources"):
            res = tradecraft.propose_grades(kb, RunLog(kb.name), args.limit)
        _print(res)
        return 0
    if args.cmd == "lint-language":
        from . import tradecraft
        issues = tradecraft.lint(Path(args.file).read_text(encoding="utf-8"), tradecraft.load(kb.repo_path), s)
        _print(issues)
        return 1 if any(i["severity"] == "error" for i in issues) else 0
    if args.cmd == "classify-sources":
        from .sourceinfo import classify_all
        res = classify_all(kb, args.force)
        _print(res)
        if kb.git.commit_all(f"Sources: item types re-detected ({res['items']} items, {res['synthesis']} synthesis)"):
            kb.git.push_main()
        return 0

    if args.cmd == "review-session":                 # --- review screen (review_screen.py, E5)
        from . import review_screen
        kb.activate_schema()
        res = review_screen.run_session(kb, args.reviewer, args.batch, args.minutes)
        _commit_leftovers(kb, f"Review session {res['session']}: decisions by {args.reviewer}")
        return 0
    if args.cmd in ("label", "hold", "retract", "purge", "retention", "reports", "watchdog"):
        return _gov_kb_cmd(args, s, kb, kbs)

    if args.cmd == "init":
        _print({k.name: str(k.repo_path) for k in kbs})
    elif args.cmd == "ingest":
        from .pipeline import RunLog, ingest_file
        from .parsers import SUPPORTED
        log = RunLog(kb.name)
        for raw in args.paths:
            p = Path(raw)
            files = [x for x in p.rglob("*") if x.is_file() and x.suffix.lower() in SUPPORTED] if p.is_dir() else [p]
            for f in files:
                try:
                    ingest_file(kb, f, log)
                    print(f"ok   {f}")
                except Exception as e:
                    log.failed.append({"source": str(f), "error": str(e)}); print(f"FAIL {f}: {e}")
        if kb.git.commit_all(f"Manual ingest: {len(log.ingested)} sources") and not args.no_push:
            kb.git.push_main()
        kb.reload()
        log.index = kb.index.sync(kb.repo_path, kb.store)
        _print({"ingested": len(log.ingested), "unchanged": log.unchanged, "failed": log.failed,
                "candidates": log.candidates, "flagged_cards": log.flagged_cards, "index": log.index})
    elif args.cmd == "nightly":
        from .pipeline import nightly
        from .pipeline import exit_code
        rc = 0
        for k in kbs:                            # exit codes: pipeline.EXIT_* (docs/OPERATIONS.md)
            log = nightly(k, args.budget, args.ignore_window)
            code = exit_code(log, s)
            rc = max(rc, code)
            _print({"kb": k.name, "ingested": len(log.ingested), "failed": len(log.failed),
                    "merge_requests": log.merge_requests, "stopped_early": log.stopped_early,
                    "fault": log.fault, "exit_code": code,
                    "digest": str(k.repo_path / "digests" / f"{log.started[:10]}.md")})
            _after_nightly(s, k, log)
            if code:
                run_errs = [f for f in log.failed if f.get("scope") != "document"] or log.failed
                print(f"intelkb nightly ({k.name}): exit {code}: " +
                      "; ".join(f"{f.get('source')}: {str(f.get('error'))[:200]}" for f in run_errs[:3]),
                      file=sys.stderr)
        return rc
    elif args.cmd == "poll":
        from .pipeline import poll
        out = {k.name: poll(k) for k in kbs}
        from . import watchdog
        for k in kbs:
            watchdog.mark(s, k.name, "poll")
        _print(out)
    elif args.cmd == "propose":
        from .pipeline import RunLog, propose_and_route
        log = RunLog(kb.name)
        propose_and_route(kb, log)
        _commit_leftovers(kb, "Propose run: log and review decisions")
        kb.reload(); kb.index.sync(kb.repo_path, kb.store)
        _print({"auto_merged": log.auto_merged, "merge_requests": log.merge_requests, "failed": log.failed})
    elif args.cmd == "wiki":
        from .pipeline import RunLog, refresh_wiki
        log = RunLog(kb.name)
        refresh_wiki(kb, log)
        _commit_leftovers(kb, "Wiki run: log and review decisions")
        _print({"pages": log.wiki_pages, "merge_requests": log.merge_requests, "failed": log.failed})
    elif args.cmd == "index":
        for k in kbs:
            if args.status:
                _print({k.name: k.index.stats()})
                continue
            if args.rollback:
                _print({k.name: k.index.rollback()})
                continue
            if args.rebuild:
                k.index.reset()
            _print({k.name: k.index.sync(k.repo_path, k.store)})
    elif args.cmd == "search":
        _print(kb.searcher(log_gaps=True).search(args.query, args.k, include_external=not args.no_external,
                                                 deep=args.deep, explain=args.explain))
    elif args.cmd == "gaps":
        from . import gaps
        _print({"kb": kb.name, "days": args.days, "groups": gaps.report(kb, days=args.days)})
    elif args.cmd == "cite":
        _print(kb.citer.verify(args.quote, args.source).as_dict())
    elif args.cmd == "verify-answer":
        from .answers import verify_answer
        r = verify_answer(kb, Path(args.file).read_text(encoding="utf-8"))
        _print({k: v for k, v in r.items() if k != "evidence_table"})
        print("\n" + r["evidence_table"])
        return 0 if r["ok"] else 1
    elif args.cmd == "check":
        from . import curator
        issues = curator.check(kb)
        from . import access
        issues += access.check(kb)                   # permission labels (access.py)
        if not args.core_only:
            from . import checks
            wider = checks.run(kb)
            issues += wider
        out = {"issues": issues, "ok": not [i for i in issues if i.get("severity") != "warning"]}
        if not args.core_only:
            out["warnings_by_check"] = checks.counts(wider)
        if args.shacl:
            from .export import shacl
            out["shacl"] = shacl(kb)
        _print(out)
        return 0 if out["ok"] else 1
    elif args.cmd == "discover":
        from .discover import run
        print(run(kb, args.sample, args.rag_query))
    elif args.cmd == "agent-eval":
        from . import agent_eval
        r = agent_eval.run(kb, Path(args.questions), Path(args.runs), args.label, Path(args.out) if args.out else None)
        _print(agent_eval.summary_line(r))
    elif args.cmd == "questions-draft":
        from . import questions
        hints = Path(args.hints).read_text(encoding="utf-8") if args.hints else ""
        _print(questions.draft(kb, args.sample, args.seed, propose=not args.no_branch, hints=hints))
    elif args.cmd == "import-kb":
        from . import importkb
        seeds = [x.strip() for x in args.seeds.split(",") if x.strip()] if args.seeds else None
        try:
            res = importkb.run(kb, args.folder, args.name, True if args.dry_run else None, seeds,
                               merge_local=args.merge_local, budget=args.budget)
        except ValueError as e:
            print(f"import-kb: {e}", file=sys.stderr)
            return 2
        res.pop("report", None)
        _print(res)
        print(res.get("summary", ""))
    elif args.cmd == "ontology-test":
        from . import questions
        out = questions.ontology_test(kb)
        _print(out)
        return 0 if out["ok"] else 1
    elif args.cmd == "ontology-stats":
        from . import ontology_ops
        if args.json:
            _print(ontology_ops.cardinality(kb))
        else:
            print(ontology_ops.cardinality_report(kb))
    elif args.cmd == "ontology-migrate":
        from . import ontology_ops
        _print(ontology_ops.migrate(kb, args.dry_run))
    elif args.cmd == "eval":
        from .evaluate import run
        r = run(kb, Path(args.questions), args.k, args.label,
                [c.strip() for c in args.configs.split(",")] if args.configs else None,
                True if args.answers else None, Path(args.out) if args.out else None,
                Path(args.compare) if args.compare else None)
        _print({"out_dir": r["out_dir"], "summary": r["summary"], "findings": r["findings"]})
    elif args.cmd == "revert":
        from .revert import run as revert_run
        _print(revert_run(kb, args.by, args.since, args.until,
                          [k.strip() for k in args.kind.split(",")] if args.kind else None, args.dry_run))
        if not args.dry_run:
            _commit_leftovers(kb, "Revert: log update")
    elif args.cmd == "review-audit":
        from .evaluate import review_audit, review_audit_md
        a = review_audit(kb, Path(args.file) if args.file else None)
        print(review_audit_md(a)) if args.md else _print(a)
    elif args.cmd == "review-calibrate":
        from .evaluate import calibrate
        _print(calibrate(kb, Path(args.file) if args.file else None))
    elif args.cmd == "jobs":
        from . import agentjobs
        q = agentjobs.Queue(agentjobs.jobs_dir(s, kb.name), s)
        if args.cleanup:
            print(f"deleted {q.cleanup()} old jobs")
        _print({"enabled": agentjobs.enabled(s), "dir": str(q.root), **q.status(),
                "deferred_sources": len(q.deferred_sources())})
    elif args.cmd == "stats":
        from .evaluate import stats
        _print(stats(kb, args.days))
    elif args.cmd == "export":
        from .export import export_ttl
        print(export_ttl(kb, Path(args.out)))
    elif args.cmd == "reset-proposed":
        p = s.kb_index(kb.name) / "proposed.json"
        p.unlink(missing_ok=True); print("cleared")
    elif args.cmd == "findings":                     # --- synthesis
        from .synthesis import list_findings
        _print(list_findings(kb, args.stale))
    elif args.cmd == "reprocess":                    # --- reprocess
        from .reprocess import run as reprocess_run
        _print(reprocess_run(kb, args.job, below=args.below, model=args.model, source=args.source,
                             since=args.since, budget=args.budget, dry_run=args.dry_run, limit=args.limit))
    elif args.cmd == "doctor":
        from .doctor import run
        ok = run(s, kbs)
        return 0 if ok else 1
    elif args.cmd == "names":                        # --- names across scripts
        return _names_cmd(args, kb)
    return 0


def _names_cmd(args, kb) -> int:
    import dataclasses
    import getpass

    from . import names
    a, n = args.args, len(args.args)
    need = {"key": 1, "match": 2, "merge": 2, "unmerge": 1, "split": 3, "never-merge": 2, "decide": 2}
    if n < need.get(args.action, 0):
        print(f"intelkb names {args.action}: needs {need[args.action]} argument(s); see --help", file=sys.stderr)
        return 2
    by = args.by or f"human:{getpass.getuser()}"
    if args.action == "key":
        k = names.keys(a[0])
        _print({**dataclasses.asdict(k), "lang": names.lang_tag(a[0])}); return 0
    if args.action == "match":
        got = names.pair_decision(a[0], a[1], args.type, assume_corroborated=args.corroborated)
        from .entities import Entity
        m = names.Matcher([Entity("x/b", args.type or "Thing", a[1])])
        sc = m.score(a[0], "x/b", args.type)
        _print({"decision": {True: "merge", None: "review", False: "different"}[got], "weight": sc.total,
                "features": sc.features, "blocked": sc.blocked, "common": sc.common,
                "cross_script": sc.cross_script}); return 0
    from . import name_review
    if args.action == "eval":
        if not a:                                 # the AI's name decisions vs people's, per kind
            _print(name_review.audit(kb)); return 0
        import csv
        rows = list(csv.DictReader(open(a[0], encoding="utf-8-sig", newline="")))
        if args.ai:
            _print(name_review.eval_pairs_ai(rows, kb.shared.llm, int(kb.s.get("review.self_consistency_k", 3)),
                                             name_review.wrong_merge_weight(kb.s))); return 0
        res = names.evaluate_pairs(rows, lambda x, y, t: names.pair_decision(x, y, t,
                                                                             assume_corroborated=args.corroborated))
        _print(res); return 0
    if args.action == "pending":
        keep = ("id", "kind", "item", "pair", "at")
        _print([{k: r.get(k) for k in keep} | ({"ai": r.get("name_decision"), "reasons": r.get("reasons"),
                                                "score": r.get("score")} if args.show_ai else {})
                for r in name_review.pending(kb.repo_path)]); return 0
    if args.action == "decide":
        try:
            _print(name_review.record_human_by_item(kb.repo_path, a[0], a[1], by, args.why))
        except ValueError as e:
            print(f"intelkb names decide: {e}", file=sys.stderr)
            return 2
        return 0
    if args.action == "shadow":
        res = name_review.shadow_duplicates(kb, args.limit)
        if res.get("merged"):
            kb.reload()
            if kb.git.commit_all(f"Names: {len(res['merged'])} AI merges (earned)"):
                kb.git.push_main()
        _print(res); return 0
    if args.action == "duplicates":
        _print(names.possible_duplicates(kb.store)); return 0
    if args.action == "merges":
        _print(names.read_merges(kb.repo_path)); return 0
    fns = {
        "merge": (lambda st: {"merge": names.merge_entities(st, a[0], a[1], by, args.why)["id"]},
                  f"merge {a[1]} into {a[0]}" if n >= 2 else ""),
        "unmerge": (lambda st: {"undo": names.unmerge(st, a[0], by, args.why)["id"]}, f"undo {a[0]}" if n else ""),
        "split": (lambda st: {"split": names.split_entity(st, a[0], a[2:], a[1], by, args.why, args.alias,
                                                          args.type)["id"]},
                  f"split '{a[1]}' out of {a[0]}" if n >= 2 else ""),
        "never-merge": (lambda st: {"never_merge": str(names.add_never_merge(st.repo, a[0], a[1], by, args.why)
                                                       .relative_to(st.repo).as_posix())},
                        f"never merge {a[0]} and {a[1]}" if n >= 2 else ""),
    }
    fn, title = fns[args.action]
    human = _names_human_call(kb, args, a, by)        # the person's call, logged next to the AI's (name_review)
    try:
        if args.direct:
            info = fn(kb.store)
            kb.reload()
            if kb.git.commit_all(f"Names: {title}"):
                kb.git.push_main()
            _print({"direct": True, **info})
        else:
            _print(names.propose_change(kb, args.action, fn, title))
    except ValueError as e:
        print(f"intelkb names {args.action}: {e}", file=sys.stderr)
        return 2
    if human is not None:
        try:
            human()
        except Exception as e:                     # noqa: BLE001 - never fail the change on the log
            print(f"intelkb names {args.action}: decision not logged: {e}", file=sys.stderr)
    return 0


def _names_human_call(kb, args, a, by):
    """What a person's names command says about a pair (merge / keep apart), as a callable that logs it
    to review/decisions.jsonl after the change succeeded; None when there is nothing to log."""
    from . import name_review, names
    store = kb.store

    def eid(x):
        if store.get(x) is not None:
            return store.get(x).id
        from .mdstore import fold
        return store._alias.get(fold(x), x)

    def nm(x):
        e = store.get(x)
        return e.name if e is not None else x
    act = args.action
    why = args.why
    if act == "merge":
        x, y = eid(a[0]), eid(a[1])
        return lambda: name_review.record_human(kb.repo_path, x, y, "merge", by, why,
                                                kind=name_review.kind_for(nm(x), nm(y), "name_merge"), names_=(nm(x), nm(y)))
    if act == "never-merge":
        x, y = eid(a[0]), eid(a[1])
        return lambda: name_review.record_human(kb.repo_path, x, y, "apart", by, why,
                                                kind=name_review.kind_for(nm(x), nm(y), "name_merge"), names_=(nm(x), nm(y)))
    if act == "unmerge":
        row = next((r for r in names.read_merges(kb.repo_path) if r.get("id") == a[0]), None)
        if not row or not row.get("keep") or not row.get("drop"):
            return None
        call = "merge" if row.get("kind") == "split" else "apart"     # undoing a split joins them again
        k = "name_split" if row.get("kind") == "split" else None
        return lambda: name_review.record_human(kb.repo_path, row["keep"], row["drop"], call, by,
                                                why or f"undo {a[0]}", kind=k)
    if act == "split" and store.get(a[0]) is not None:
        new_id = names.split_new_id(store, a[0], a[1], args.type)
        try:                                       # the AI's call first, without seeing the person's
            name_review.shadow_split(kb, a[0], a[1], new_id, a[2:])
        except Exception:                          # noqa: BLE001 - the split goes on without AI advice
            pass
        return lambda: name_review.record_human(kb.repo_path, a[0], new_id, "apart", by, why, kind="name_split")
    return None


def _backup_cmd(args, s) -> int:
    from . import backup as bk
    if args.cmd == "restore":
        r = bk.restore(args.archive, args.target)
        print(f"restored {r['files']} files for KB '{r['kb']}' into {r['dir']}")
        if r["bad"]:
            print(f"FAIL hash mismatch: {r['bad'][:10]}"); return 1
        name = r["kb"]
        repo = None if r["manifest"]["repo_included"] else (s.kb_repo(name) if name in s.kb_names() else None)
        ok = True
        for good, what, detail in bk.verify(s, name, r["dir"], repo):
            ok &= good is not False
            print(f"{ {True: 'PASS', False: 'FAIL', None: 'skip'}[good]} {what} - {detail}")
        if not r["manifest"]["repo_included"]:
            print(f"note: restore the KB repo with: git clone {r['manifest']['git_remote']}")
        return 0 if ok else 1
    names = s.kb_names() if getattr(args, "all", False) else [args.kb or s.kb_names()[0]]
    if args.cmd == "backup":
        dest = Path(args.dest) if args.dest else config.REPO_ROOT / "backups"
        from . import watchdog
        for z in bk.backup(s, names, dest, include_originals=not args.no_originals, include_repo=args.repo):
            print(f"Saved {z}")
        for n in names:
            watchdog.mark(s, n, "backup", str(dest))
        return 0
    ok, lines = bk.drill(s, names, keep=args.keep)
    print("\n".join(lines))
    return 0 if ok else 1


def _after_nightly(s, k, log) -> None:
    """Last-success mark, retention proposals and the audit anchor after a nightly run (never fatal)."""
    try:
        from . import watchdog
        if not any(f.get("source") == "nightly" for f in log.failed):     # it ran (not busy, not stopped)
            watchdog.mark(s, k.name, "nightly", f"{len(log.ingested)} ingested, {len(log.failed)} failed")
        if s.get("retention.enabled", False):
            from . import lifecycle
            r = lifecycle.run_retention(k, propose=True)
            if r["due"]:
                print(f"retention: {len(r['due'])} source(s) due; merge request: "
                      f"{(r.get('proposed') or {}).get('branch')}")
        if s.get("audit.anchor_in_git", False):
            from . import audit
            if audit.anchor(k):
                _commit_leftovers(k, "Audit: daily hash-chain anchor")
            audit.prune(s)
    except Exception as e:                       # noqa: BLE001
        print(f"intelkb: after-nightly steps failed: {e}", file=sys.stderr)


def _gov_cmd(args, s) -> int:
    from . import agents, audit
    if args.cmd == "agent-token":
        if args.action == "list":
            _print(agents.listing(s)); return 0
        if not args.agent:
            print("give the agent id (add) or a token id / agent id (revoke)", file=sys.stderr); return 2
        if args.action == "revoke":
            n = agents.revoke(s, args.agent)
            audit.admin_event(s, "token_revoked", {"ref": args.agent, "count": n})
            print(f"revoked {n} token(s)"); return 0 if n else 1
        tok, rec = agents.add(s, args.agent, args.scopes, args.days, args.rate, args.clearance,
                              args.compartments, args.note)
        audit.admin_event(s, "token_issued", {"token_id": rec["id"], "agent": rec["agent"], "scopes": rec["scopes"]})
        print(f"Token for {rec['agent']} ({rec['id']}, scopes {','.join(rec['scopes'])}, expires {rec['expires'] or 'never'}):")
        print(tok)
        print("Shown once and not stored. Give it to the agent's configuration as its bearer token; do not paste it in chat or files.")
        return 0
    if args.cmd == "audit":
        if args.action == "verify":
            r = audit.verify(s); _print(r); return 0 if r["ok"] else 1
        if args.action == "report":
            _print(audit.report(s, args.days)); return 0
        if args.action == "prune":
            print(f"removed {audit.prune(s)} file(s) older than [audit] keep_days"); return 0
        from .kb import KB, Shared
        shared = Shared(s)
        for n in s.kb_names():
            k = KB(n, shared).ensure()
            if audit.anchor(k):
                _commit_leftovers(k, "Audit: hash-chain anchor")
        print("anchored"); return 0
    if args.cmd == "secret":
        from . import secrets
        if args.action == "check":
            print(f"{args.name}: {secrets.where(s, args.name)} (store = {s.get('secrets.store', 'env')}, "
                  f"backend {secrets.backend(s)})"); return 0
        if args.action == "delete":
            ok = secrets.delete_secret(s, args.name); print("deleted" if ok else "not found"); return 0 if ok else 1
        import getpass
        v = getpass.getpass(f"Value for {args.name} (not shown): ")
        if not v.strip():
            print("empty: nothing stored", file=sys.stderr); return 1
        secrets.set_secret(s, args.name, v.strip())
        print(f"stored {args.name} in {secrets.backend(s)} for this Windows account"); return 0
    from . import watchdog                        # service-xml
    root = Path(args.root) if args.root else config.REPO_ROOT
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(watchdog.service_xml(s, root), encoding="utf-8")
    print(f"wrote {args.out}"); return 0


def _gov_kb_cmd(args, s, kb, kbs) -> int:
    if args.cmd == "label":
        from . import access
        if args.action == "set":
            comp = None if args.compartments is None else args.compartments
            lab = access.set_label(kb, args.item, args.classification, comp, args.owner)
            if args.retention_class is not None and args.item.startswith("doc-"):
                import yaml
                rec = kb.registry.record(args.item)
                rec["retention_class"] = args.retention_class
                (kb.registry.dir(args.item) / "source.yaml").write_text(
                    yaml.safe_dump(rec, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")
            from . import kblog
            kblog.log_event(kb, "label", f"{args.item}: {lab}")
            _commit_leftovers(kb, f"Labels: {args.item}")
            _print({"item": args.item, "effective": lab}); return 0
        lab = access.fact_label(kb, args.item) if args.item.startswith("f-") else access.source_label(kb, args.item)
        _print({"item": args.item, "effective": lab, "enforce": access.enforced(s)}); return 0
    if args.cmd == "hold":
        from . import lifecycle
        if args.action == "list":
            _print(lifecycle.load_holds(kb)); return 0
        if args.action == "remove":
            ok = lifecycle.remove_hold(kb, args.id or "", args.by or "unknown")
            print("lifted" if ok else "no such hold"); return 0 if ok else 1
        _print(lifecycle.add_hold(kb, args.reason, args.by or "unknown", args.source, args.path_glob)); return 0
    if args.cmd == "retract":
        from . import lifecycle
        _print(lifecycle.retract(kb, args.items, args.reason, args.by, args.dry_run))
        if not args.dry_run:
            _commit_leftovers(kb, "Retract: log update")
        return 0
    if args.cmd == "purge":
        from . import lifecycle
        r = lifecycle.purge(kb, args.source, args.reason, args.by or "unknown", args.execute)
        _print(r)
        return 0 if r["ok"] else 1
    if args.cmd == "retention":
        from . import lifecycle
        _print(lifecycle.run_retention(kb, args.propose)); return 0
    if args.cmd == "reports":
        from . import reports
        if args.action == "list":
            _print(reports.listing(kb, args.status)); return 0
        if args.action == "close":
            ok = reports.close(kb, args.id or "", args.note, args.by or "unknown")
            print("closed" if ok else "no open report with that id"); return 0 if ok else 1
        r = reports.add(kb, args.by or "person", args.id or "", args.problem)
        _print(r); return 0 if r["ok"] else 1
    from . import watchdog                        # watchdog
    names = s.kb_names() if getattr(args, "all", False) else [kb.name]
    if not getattr(args, "all", False) and not args.kb:
        names = s.kb_names()                      # default: every KB
    from .kb import KB
    all_kbs = kbs if len(kbs) == len(names) else [KB(n, kb.shared).ensure() for n in names]
    st = watchdog.run(s, all_kbs, canary=args.canary)
    for r in st["rows"]:
        print(f"{r['state']:<4} {r['check']} - {r['detail']}")
    return 0 if st["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
