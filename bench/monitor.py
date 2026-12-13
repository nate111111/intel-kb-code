"""Resource measurement for runs on one PC: wall time, peak RAM and CPU of a system's process tree.

Which processes are measured:
  - command adapter: the command started for each question, plus everything it starts
  - a server (http / mcp adapters): the processes named in the system card's `monitor` block:
        monitor: {pid: 1234}                         a process id
        monitor: {name: "python.exe", cmdline_contains: "friend_server"}   match by name / command line
    plus their children. Without a monitor block only the bench's own process is measured.
"""
from __future__ import annotations

import os
import platform
import threading
import time

try:
    import psutil
except ImportError:  # psutil is in requirements; keep the bench usable without it
    psutil = None


def find_processes(spec: dict | None) -> list:
    if not psutil or not spec:
        return []
    procs = []
    if spec.get("pid"):
        try:
            procs.append(psutil.Process(int(spec["pid"])))
        except psutil.Error:
            pass
    name = str(spec.get("name") or "").lower()
    needle = str(spec.get("cmdline_contains") or "").lower()
    if name or needle:
        for p in psutil.process_iter(["name", "cmdline"]):
            try:
                pn = (p.info.get("name") or "").lower()
                cl = " ".join(p.info.get("cmdline") or []).lower()
            except psutil.Error:
                continue
            if (not name or pn == name) and (not needle or needle in cl) and p.pid != os.getpid():
                procs.append(p)
    return procs


def _tree(procs: list) -> list:
    out, seen = [], set()
    for p in procs:
        try:
            for q in [p, *p.children(recursive=True)]:
                if q.pid not in seen:
                    seen.add(q.pid)
                    out.append(q)
        except psutil.Error:
            continue
    return out


class Monitor:
    """Samples a set of root processes (and their children) in a background thread."""

    def __init__(self, roots: list | None = None, interval: float = 0.25):
        self.roots = list(roots or [])
        self.interval = interval
        self.peak_rss = 0
        self.cpu_samples: list[float] = []
        self.peak_cpu = 0.0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._cpu_prev: dict[int, float] = {}
        self.started = self.ended = None

    def add(self, proc) -> None:
        if psutil and proc is not None:
            try:
                self.roots.append(psutil.Process(proc.pid) if not isinstance(proc, psutil.Process) else proc)
            except psutil.Error:
                pass

    def _sample(self) -> None:
        if not psutil:
            return
        rss, cpu_total = 0, 0.0
        for p in _tree(self.roots):
            try:
                rss += p.memory_info().rss
                t = p.cpu_times()
                used = t.user + t.system
                prev = self._cpu_prev.get(p.pid)
                if prev is not None:
                    cpu_total += max(0.0, used - prev)
                self._cpu_prev[p.pid] = used
            except psutil.Error:
                continue
        self.peak_rss = max(self.peak_rss, rss)
        pct = 100.0 * cpu_total / self.interval / (psutil.cpu_count() or 1)
        if rss:
            self.cpu_samples.append(pct)
            self.peak_cpu = max(self.peak_cpu, pct)

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._sample()
            self._stop.wait(self.interval)

    def __enter__(self) -> "Monitor":
        self.started = time.perf_counter()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self._sample()
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
        self.ended = time.perf_counter()

    def result(self) -> dict:
        cpu = self.cpu_samples
        return {"wall_s": round((self.ended or time.perf_counter()) - (self.started or time.perf_counter()), 2),
                "peak_ram_mb": round(self.peak_rss / 2**20, 1) if self.peak_rss else None,
                "cpu_mean_pct": round(sum(cpu) / len(cpu), 1) if cpu else None,
                "cpu_peak_pct": round(self.peak_cpu, 1) if cpu else None}


def hardware() -> dict:
    info = {"machine": platform.node(), "os": f"{platform.system()} {platform.release()}",
            "cpu": platform.processor() or platform.machine(), "python": platform.python_version()}
    if psutil:
        info["cores"] = psutil.cpu_count(logical=False)
        info["threads"] = psutil.cpu_count()
        info["ram_gb"] = round(psutil.virtual_memory().total / 2**30, 1)
    return info


def busy_intelkb() -> list[str]:
    """intelkb processes running right now (scheduled nightly/poll/server tasks distort timings)."""
    if not psutil:
        return []
    found = []
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            name = (p.info.get("name") or "").lower()
            cl = " ".join(p.info.get("cmdline") or [])
        except psutil.Error:
            continue
        low = cl.lower()
        if p.pid == os.getpid() or not (name.startswith("python") or name.startswith("intelkb")):
            continue
        if any(m in low for m in ("intelkb.exe", "-m intelkb", "intelkb.cli", "run_hidden.py", "scripts\\intelkb",
                                  "scripts/intelkb")) and "-m bench" not in low:
            found.append(f"{p.pid}: {cl[:120]}")
    return found
