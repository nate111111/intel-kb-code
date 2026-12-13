"""Config loading and `bench run`: ask every question to each system, one system at a time.

bench.yaml (paths relative to the file):
  corpus: corpus/corpus.json          from `bench corpus`
  questions: questions.yaml
  results_dir: results
  seed: 42
  k: 10                               retrieval cut-off for hit@k
  llm:   {provider: openai_compatible, base_url: ..., model: ..., api_key_env: ...}   answer writer for baselines/intelkb
  judge: {provider: llm, base_url: ..., model: ..., api_key_env: ...}               or provider: heuristic
  systems:                            system cards (files) or inline dicts, see system_card.example.yaml
    - cards/intelkb.yaml
    - cards/friend-a.yaml
    - {name: plain-rag, adapter: bm25_chunks}
"""
from __future__ import annotations

import os
from pathlib import Path

from . import adapters, monitor, util
from . import questions as Q
from .corpus import Corpus

BASELINES = [{"name": "baseline-no-retrieval", "adapter": "llm_only", "approach": "LLM without retrieval"},
             {"name": "baseline-chunk-rag", "adapter": "bm25_chunks", "approach": "classic chunk RAG (BM25)"}]
FULL_CONTEXT = {"name": "baseline-full-context", "adapter": "full_context",
                "approach": "whole data chunk pasted into the prompt (long context)"}


def full_context_budget(cfg: dict) -> int:
    return int(cfg.get("full_context_chars") or (cfg.get("llm") or {}).get("max_context_chars") or 100000)


def want_full_context(cfg: dict, corpus: Corpus | None = None) -> tuple[bool, str]:
    """H4: the long-context baseline. full_context_baseline: auto (only if the data fits the budget) | on | off."""
    mode = str(cfg.get("full_context_baseline", "auto")).lower()
    if mode in ("off", "false", "no"):
        return False, "off"
    if mode in ("on", "true", "yes"):
        return True, "on"
    if corpus is None:
        try:
            corpus = Corpus.load(cfg["corpus"])
        except Exception:
            return False, "corpus not readable"
    total = sum(len(corpus.text(p)) for p in corpus.paths)
    budget = full_context_budget(cfg)
    return (total <= budget), f"data {total} chars, budget {budget}"


WRITER_ADAPTERS = ("llm_only", "bm25_chunks", "full_context", "intelkb")


def _model_info(llm: dict | None) -> dict:
    llm = llm or {}
    return {"provider": llm.get("provider", "fake"), "model": llm.get("model", "heuristic")}


def load_config(path: str | Path) -> dict:
    p = Path(path).resolve()
    cfg = util.read_yaml(p) or {}
    cfg["config_dir"] = str(p.parent)
    for key in ("corpus", "questions", "results_dir"):
        if cfg.get(key) and not Path(cfg[key]).is_absolute():
            cfg[key] = str(p.parent / cfg[key])
    cfg.setdefault("results_dir", str(p.parent / "results"))
    cfg.setdefault("seed", 42)
    cfg.setdefault("k", 10)
    return cfg


def load_card(ref, base: str | Path) -> dict:
    if isinstance(ref, dict):
        card = dict(ref)
        card["_card_dir"] = str(base)
        return card
    p = Path(ref)
    if not p.is_absolute():
        p = Path(base) / p
    card = util.read_yaml(p) or {}
    card["_card_file"] = str(p)
    card["_card_dir"] = str(p.parent)
    if "name" not in card:
        card["name"] = p.stem
    return card


def systems_from(cfg: dict, extra_cards: list[str] | None = None, include_baselines: bool = True) -> list[dict]:
    if extra_cards:
        cards = [load_card(c, os.getcwd()) for c in extra_cards]
    else:
        cards = [load_card(c, cfg["config_dir"]) for c in cfg.get("systems") or []]
        if include_baselines and cfg.get("baselines", True):
            names = {c["name"] for c in cards}
            base = list(BASELINES)
            if want_full_context(cfg)[0]:
                base.append(dict(FULL_CONTEXT, options={"max_chars": full_context_budget(cfg)}))
            cards += [dict(b, _card_dir=cfg["config_dir"]) for b in base if b["name"] not in names]
    return cards


def run_dir_for(cfg: dict, label: str | None) -> Path:
    return Path(cfg["results_dir"]) / f"{util.today()}-{label or 'run'}"


def run_system(card: dict, qs: list[dict], corpus: Corpus, cfg: dict, out: Path, log=print) -> dict:
    name = card["name"]
    ctx = {"corpus": corpus, "llm": card.get("llm") or cfg.get("llm"), "config_dir": card.get("_card_dir")}
    adapter = adapters.make(card, ctx)
    roots = monitor.find_processes(card.get("monitor"))
    if card.get("adapter") in WRITER_ADAPTERS and monitor.psutil:
        roots.append(monitor.psutil.Process(os.getpid()))
    mon = monitor.Monitor(roots)
    ctx["monitor"] = mon
    rows = []
    if card.get("monitor") and not roots:
        log(f"  warning: no process matched monitor {card.get('monitor')}; RAM/CPU of the server not measured")
    with mon:
        for i, q in enumerate(qs, 1):
            rec = adapter.run(q)
            rows.append(rec)
            status = "error: " + rec["error"][:80] if rec.get("error") else f"{rec.get('latency_s') or 0:.1f}s"
            log(f"  [{name}] {i}/{len(qs)} {q['id']} {status}")
    util.write_jsonl(out / "answers" / f"{name}.jsonl", rows)
    lat = [r["latency_s"] for r in rows if r.get("latency_s") is not None and not r.get("error")]
    meta = {"system": name, "adapter": card.get("adapter"), "corpus_hash": corpus.hash,
            "card_corpus_hash": card.get("corpus_hash"), "questions": len(qs),
            "errors": sum(1 for r in rows if r.get("error")), "started": util.now(),
            "resources": mon.result(), "latency_p50": util.percentile(lat, 0.5),
            "latency_p95": util.percentile(lat, 0.95), "hardware": monitor.hardware(),
            "answer_writer": _model_info(ctx["llm"]) if card.get("adapter") in WRITER_ADAPTERS else None,
            "card": {k: v for k, v in card.items() if not k.startswith("_") and k not in ("options",)}}
    if card.get("adapter") == "answers_file":
        meta["resources"] = {"wall_s": None, "peak_ram_mb": None, "cpu_mean_pct": None, "cpu_peak_pct": None}
        meta["note"] = "answers handed in as a file; time and RAM come from the system card"
    util.write_json(out / "systems" / f"{name}.json", meta)
    return meta


def run(cfg: dict, cards: list[dict], label: str | None = None, out: Path | None = None, log=print,
        which: str = "all", repeat: int = 1) -> Path:
    """Ask the questions. which: all | dev | heldout (needs a frozen set for a held-out split).
    repeat > 1: the same run N times into <out>-r1 .. <out>-rN (run-to-run variation; `bench variation`)."""
    corpus = Corpus.load(cfg["corpus"])
    qs_all = Q.load(cfg["questions"])
    changed = Q.check_frozen(qs_all, cfg["questions"])
    if changed:
        raise SystemExit("The question set was edited after `bench freeze`:\n  " + "\n  ".join(changed[:20]) +
                         "\nUndo the edits, or re-freeze with `bench freeze --force` (recorded in the lock file).")
    qs = Q.select(qs_all, cfg["questions"], which)
    if not qs:
        raise SystemExit(f"no questions in the '{which}' part of the set")
    if repeat and repeat > 1:
        base = out or run_dir_for(cfg, label)
        last = base
        for i in range(1, repeat + 1):
            log(f"Repeat {i}/{repeat}")
            last = run(cfg, cards, label, base.with_name(f"{base.name}-r{i}"), log, which, 1)
        return last
    out = out or run_dir_for(cfg, label)
    out.mkdir(parents=True, exist_ok=True)
    busy = monitor.busy_intelkb()
    if busy:
        log("WARNING: intelkb processes are running; they share this PC and distort timings and RAM.")
        log("         Stop them first: powershell -ExecutionPolicy Bypass -File scripts\\stop.ps1")
        log("         (and wait for a nightly run to finish). Running anyway:")
        for b in busy[:5]:
            log("           " + b)
    rp = out / "run.json"
    info = util.read_json(rp) if rp.exists() else {"label": label, "corpus_hash": corpus.hash, "sessions": []}
    info.update({"questions_file": cfg["questions"], "question_count": len(qs),
                 "questions_hash": util.sha(util.read_text(cfg["questions"])), "question_set": which or "all",
                 "question_ids": [q["id"] for q in qs], "frozen": Q.lock_path(cfg["questions"]).exists()})
    info["sessions"].append({"started": util.now(), "systems": [c["name"] for c in cards],
                             "hardware": monitor.hardware(), "intelkb_running": bool(busy)})
    util.write_json(rp, info)
    for card in cards:
        log(f"Running {card['name']} ({card.get('adapter')}) - one system at a time")
        run_system(card, qs, corpus, cfg, out, log)
    return out
