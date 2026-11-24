"""Codex watchdog: terminate stalled Codex CLI processes of ONE runner process.

Why this exists (H6 Part II, 2026-11-21): on Windows ``subprocess.run(...,
timeout=300)`` kills the direct child (``node codex.js``) when the timeout
fires, but then calls ``communicate()`` again *without* a timeout. A grandchild
(``codex.exe``) that inherited the stdout pipe keeps it open, so the runner
blocks forever; one call hung for days. Killing that stalled process closes the
pipe, ``TimeoutExpired`` propagates, and the adapter's own retry logic carries
on (each attempt charged to the crash-safe ledger, within ``max_retries``).

Safety properties:

* **Process-specific.** Only processes that are descendants of ``root_pid``
  (seen while their ancestry chain to the root was intact), created after the
  watchdog started, and whose image name is in ``names`` (default
  ``node.exe``/``codex.exe``) are candidates. Unrelated Codex sessions of the
  user are never touched. A tracked process stays tracked after its parent dies
  (that orphan is exactly the stalled grandchild).
* **PID-reuse safe.** A process is identified by (pid, creation time); the
  creation time is re-checked immediately before ``TerminateProcess``.
* **Never earlier than the adapter's own timeout.** ``kill_after_s`` must exceed
  the frozen per-call timeout (300 s) plus a grace period, so the watchdog can
  never cut off a call that could still return an answer: it only acts after the
  adapter has already given up on that attempt.
* **No duplicate calls, no retries of its own.** The watchdog never starts a
  process and never re-sends a prompt. Retries remain the adapter's (bounded by
  ``max_retries``), and every attempt is charged to the authorization ledger
  (bounded by the cap). Usage limits are untouched: a Codex usage-limit message
  still raises ``QuotaExhausted`` and stops the runner.
* **Bounded.** At most ``max_kills`` stalled calls are terminated; after that
  the watchdog only logs (a stuck run is then visible, never silently looped).
* **Crash-safe log.** Every event is one JSON line, flushed and fsync'ed.

The process table is an injectable object, so the policy is tested offline
with a fake table and no model call.
"""

from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Tuple

DEFAULT_NAMES = ("node.exe", "codex.exe")


@dataclass(frozen=True)
class Proc:
    pid: int
    ppid: int
    name: str
    created: float          # epoch seconds

    @property
    def key(self) -> Tuple[int, float]:
        return (self.pid, round(self.created, 3))


# --------------------------------------------------------------------------- #
class WindowsProcessTable:
    """Process snapshot and termination through the Win32 API (stdlib ctypes)."""

    def __init__(self) -> None:
        import ctypes
        from ctypes import wintypes
        self.ctypes, self.wt = ctypes, wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k = k

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                        ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260)]
        self.PE = PROCESSENTRY32W
        k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        k.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        k.OpenProcess.restype = wintypes.HANDLE
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        k.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
        k.CloseHandle.argtypes = [wintypes.HANDLE]

    def _created(self, handle) -> Optional[float]:
        ft = [self.wt.FILETIME() for _ in range(4)]
        if not self.k.GetProcessTimes(handle, *[self.ctypes.byref(f) for f in ft]):
            return None
        v = (ft[0].dwHighDateTime << 32) | ft[0].dwLowDateTime
        return (v - 116444736000000000) / 1e7

    def created_of(self, pid: int) -> Optional[float]:
        h = self.k.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return None
        try:
            return self._created(h)
        finally:
            self.k.CloseHandle(h)

    def snapshot(self) -> Dict[int, Proc]:
        snap = self.k.CreateToolhelp32Snapshot(0x2, 0)    # TH32CS_SNAPPROCESS
        if not snap or snap == self.wt.HANDLE(-1).value:
            raise OSError("CreateToolhelp32Snapshot failed")
        out: Dict[int, Proc] = {}
        try:
            e = self.PE()
            e.dwSize = self.ctypes.sizeof(self.PE)
            ok = self.k.Process32FirstW(snap, self.ctypes.byref(e))
            while ok:
                pid = int(e.th32ProcessID)
                if pid:
                    c = self.created_of(pid)
                    if c is not None:
                        out[pid] = Proc(pid, int(e.th32ParentProcessID), e.szExeFile.lower(), c)
                ok = self.k.Process32NextW(snap, self.ctypes.byref(e))
        finally:
            self.k.CloseHandle(snap)
        return out

    def terminate(self, p: Proc) -> str:
        h = self.k.OpenProcess(0x0001 | 0x1000, False, p.pid)   # TERMINATE | QUERY_LIMITED
        if not h:
            return "gone"
        try:
            c = self._created(h)
            if c is None or abs(c - p.created) > 0.01:
                return "pid-reused"                            # never kill a different process
            return "terminated" if self.k.TerminateProcess(h, 1) else "terminate-failed"
        finally:
            self.k.CloseHandle(h)


# --------------------------------------------------------------------------- #
class JsonlLog:
    def __init__(self, path: Optional[str], echo: Callable[[str], None] = lambda s: None) -> None:
        self.path, self.echo = path, echo
        self.events: List[dict] = []

    def write(self, event: str, **kw) -> dict:
        rec = {"t": round(time.time(), 3), "event": event, **kw}
        self.events.append(rec)
        line = json.dumps(rec, ensure_ascii=False)
        if self.path:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
                f.flush()
                os.fsync(f.fileno())
        self.echo(line)
        return rec


@dataclass
class Watchdog:
    table: object
    root_pid: int
    kill_after_s: float = 420.0
    names: Tuple[str, ...] = DEFAULT_NAMES
    max_kills: int = 200
    dry_run: bool = False
    log: JsonlLog = field(default_factory=lambda: JsonlLog(None))
    clock: Callable[[], float] = time.time
    min_timeout_s: float = 0.0      # the adapter timeout; kill_after_s must exceed it

    def __post_init__(self) -> None:
        if self.kill_after_s <= self.min_timeout_s:
            raise ValueError(f"kill_after_s ({self.kill_after_s}) must exceed the adapter timeout "
                             f"({self.min_timeout_s}): the watchdog may never pre-empt a live call")
        self.names = tuple(n.lower() for n in self.names)
        self.started = self.clock()
        self.tracked: Dict[Tuple[int, float], Proc] = {}
        self.killed: set = set()
        self.kills = 0
        self.exhausted_logged = False
        snap = self.table.snapshot()
        root = snap.get(self.root_pid)
        if root is None:
            raise ProcessLookupError(f"root pid {self.root_pid} not running")
        self.root = root
        self.log.write("start", root_pid=self.root_pid, root_name=root.name, kill_after_s=self.kill_after_s,
                       names=list(self.names), max_kills=self.max_kills, dry_run=self.dry_run)

    # -- helpers ------------------------------------------------------------ #
    def root_alive(self, snap: Dict[int, Proc]) -> bool:
        p = snap.get(self.root_pid)
        return p is not None and p.key == self.root.key

    def _children(self, snap: Dict[int, Proc]) -> Dict[int, List[Proc]]:
        ch: Dict[int, List[Proc]] = {}
        for p in snap.values():
            # a child is only genuine if it was created after its parent (PID-reuse guard)
            par = snap.get(p.ppid)
            if par is not None and par.created <= p.created and p.pid != p.ppid:
                ch.setdefault(p.ppid, []).append(p)
        return ch

    def _subtree(self, top: Proc, snap: Dict[int, Proc], ch: Dict[int, List[Proc]]) -> List[Proc]:
        out, stack = [], [top]
        while stack:
            p = stack.pop()
            out.append(p)
            stack.extend(ch.get(p.pid, []))
        return out

    # -- one polling step ---------------------------------------------------- #
    def poll(self) -> bool:
        """One step. Returns False when the watchdog should exit."""
        snap = self.table.snapshot()
        now = self.clock()
        ch = self._children(snap)
        alive = self.root_alive(snap)
        if alive:                                         # register new descendants of the root
            for p in self._subtree(self.root, snap, ch)[1:]:
                if p.created >= self.started - 1.0:
                    self.tracked.setdefault(p.key, p)
        live = {p.pid: p for p in snap.values()}
        self.tracked = {k: p for k, p in self.tracked.items()
                        if p.pid in live and live[p.pid].key == k}   # drop exited / reused
        stale = [p for p in self.tracked.values()
                 if p.name in self.names and now - p.created > self.kill_after_s and p.key not in self.killed]
        stale_keys = {p.key for p in stale}
        # one stalled call = a stale process whose tracked parent is not itself stale
        tops = [p for p in stale
                if not any(q.pid == p.ppid and q.created <= p.created and q.key in stale_keys for q in stale)]
        for top in sorted(tops, key=lambda p: p.created):
            if self.kills >= self.max_kills:
                if not self.exhausted_logged:
                    self.log.write("kill_budget_exhausted", kills=self.kills, pid=top.pid, name=top.name,
                                   age_s=round(now - top.created, 1))
                    self.exhausted_logged = True
                break
            group = self._subtree(top, snap, ch)      # the stalled call: top + everything it spawned
            results = []
            for q in sorted(group, key=lambda q: -q.created):           # leaves first
                res = "dry-run" if self.dry_run else self.table.terminate(q)
                results.append({"pid": q.pid, "ppid": q.ppid, "name": q.name,
                                "age_s": round(now - q.created, 1), "result": res})
                self.killed.add(q.key)
            self.kills += 1
            self.log.write("kill", n=self.kills, dry_run=self.dry_run, processes=results)
        if not alive:
            self.log.write("root_exit", kills=self.kills, still_tracked=len(self.tracked))
            return False
        return True

    def heartbeat(self) -> None:
        self.log.write("heartbeat", kills=self.kills, tracked=len(self.tracked),
                       tracked_names=sorted({p.name for p in self.tracked.values()}))

    def run(self, poll_s: float = 5.0, heartbeat_s: float = 600.0, sleep=time.sleep) -> int:
        last_hb = self.clock()
        while True:
            try:
                if not self.poll():
                    return 0
            except Exception as exc:                      # log and keep watching; never crash silently
                self.log.write("error", error=repr(exc)[:500])
            if self.clock() - last_hb >= heartbeat_s:
                self.heartbeat()
                last_hb = self.clock()
            sleep(poll_s)


def main(argv: Optional[Iterable[str]] = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Terminate stalled Codex processes of one runner process.")
    ap.add_argument("--root-pid", type=int, required=True, help="PID of the runner (python) process")
    ap.add_argument("--log", required=True, help="JSONL event log (append, fsync per event)")
    ap.add_argument("--kill-after", type=float, default=420.0, help="seconds; must exceed --adapter-timeout")
    ap.add_argument("--adapter-timeout", type=float, default=300.0, help="the frozen per-call timeout_s")
    ap.add_argument("--poll", type=float, default=5.0)
    ap.add_argument("--heartbeat", type=float, default=600.0)
    ap.add_argument("--max-kills", type=int, default=200)
    ap.add_argument("--names", default=",".join(DEFAULT_NAMES))
    ap.add_argument("--dry-run", action="store_true", help="log what would be terminated, terminate nothing")
    a = ap.parse_args(list(argv) if argv is not None else None)
    if sys.platform != "win32":
        print("codex watchdog: Windows only")
        return 2
    wd = Watchdog(WindowsProcessTable(), a.root_pid, kill_after_s=a.kill_after,
                  names=tuple(n.strip() for n in a.names.split(",") if n.strip()), max_kills=a.max_kills,
                  dry_run=a.dry_run, log=JsonlLog(a.log), min_timeout_s=a.adapter_timeout)
    return wd.run(poll_s=a.poll, heartbeat_s=a.heartbeat)
