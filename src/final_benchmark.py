"""Final-exam benchmark (reviewer comments R1-M2/M3/M5/M6, R2-M2/M3).

Changes from Task 3:
- loads 1, 10, 100, 1000, 10000 (above 330 the shuffled profiles are cycled);
- a third method, MonthSim, that returns the same two timelines by month-by-month
  simulation, i.e. a comparator solving the same task as the calculator;
- several independent sessions, each a fresh Python process;
- garbage collector disabled inside the timed region and collected between blocks;
- CPU name, RAM, power plan and Git commit recorded per session.

Pre-registered requirement (set before this run, see configs/final_benchmark.yaml):
single-profile calculator latency must stay below 1 ms on the test host, i.e. far
below a network round trip (tens of ms) or a language-model call (around a second).

Run all sessions: python -m src.final_benchmark --sessions 5
"""
from __future__ import annotations

import argparse
import ctypes
import gc
import json
import math
import platform
import random
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from src.mentor_preview import plan_preview
from src.task3_benchmark import generic, load_profiles

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/raw/final'
LOADS = [1, 10, 100, 1000, 10000]
WARMUP = 10
REPEATS = 100
BASE_SEED = 5000
K, P = 4, 6000


def month_sim(profile):
    """Same timelines as plan_preview, computed by stepping month by month."""
    free = profile['income'] - profile['essential_spend'] - profile['existing_payments']
    goal = max(0, profile['target'] - profile['already_saved'])
    out = {'installment_total_cost': K * P, 'monthly_free_before_purchase': free,
           'affordability_warning': free - P < 0}
    for purchase, key in [(False, 'months_to_goal_without_purchase'), (True, 'months_to_goal_with_installments')]:
        if goal == 0:
            months = 0
        elif free <= 0 or (purchase and free < P):
            months = None
        else:
            saved = months = 0
            while saved < goal:
                months += 1
                saved += free - (P if purchase and months <= K else 0)
        out[key] = months
    return out


METHODS = {'Baseline': generic, 'Proposed': lambda p: plan_preview(**p), 'MonthSim': month_sim}


def host_info() -> dict:
    info = dict(python=sys.version.split()[0], platform=platform.platform(), processor_id=platform.processor())
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0')
        info['cpu_name'] = winreg.QueryValueEx(key, 'ProcessorNameString')[0].strip()
        info['cpu_mhz'] = winreg.QueryValueEx(key, '~MHz')[0]
    except Exception:
        info['cpu_name'] = platform.processor()
    try:
        class MEM(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                        ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                        ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                        ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                        ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
        m = MEM(); m.dwLength = ctypes.sizeof(MEM)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        info['ram_gb'] = round(m.ullTotalPhys / 2**30, 1)
    except Exception:
        pass
    try:
        info['power_plan'] = subprocess.run(['powercfg', '/getactivescheme'], capture_output=True,
                                            text=True).stdout.strip()
    except Exception:
        pass
    git = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    info['git_commit'] = git('rev-parse', 'HEAD')
    info['git_dirty'] = bool(git('status', '--porcelain', '--', 'src', 'scripts', 'data/synthetic'))
    clock = time.get_clock_info('perf_counter')
    info['timer'] = dict(implementation=clock.implementation, resolution_s=clock.resolution)
    return info


def run_session(session: int) -> None:
    rng = random.Random(BASE_SEED + session)
    profiles = load_profiles()
    rng.shuffle(profiles)
    batches = {n: [profiles[i % len(profiles)] for i in range(n)] for n in LOADS}
    logs, started = [], datetime.now(timezone.utc).isoformat()
    for phase, count in [('warmup', WARMUP), ('benchmark', REPEATS)]:
        for repeat in range(count):
            order = [(n, m) for n in LOADS for m in METHODS]
            rng.shuffle(order)
            for load, method in order:
                fn, batch = METHODS[method], batches[load]
                gc.collect()
                gc.disable()
                error = None
                start = time.perf_counter_ns()
                try:
                    out = [fn(p) for p in batch]
                except Exception as exc:  # recorded, never dropped
                    error = type(exc).__name__
                elapsed = time.perf_counter_ns() - start
                gc.enable()
                if error is None and len(out) != load:
                    error = 'InvalidOutput'
                logs.append(dict(session=session, phase=phase, repeat=repeat, load=load, method=method,
                                 latency_ns=elapsed, ok=error is None, error=error))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'session_{session}.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in logs), encoding='utf-8')
    meta = dict(session=session, seed=BASE_SEED + session, started_utc=started,
                ended_utc=datetime.now(timezone.utc).isoformat(), loads=LOADS, warmup=WARMUP, repeats=REPEATS,
                gc='disabled inside timed region; gc.collect() before each batch', **host_info())
    (OUT / f'session_{session}_meta.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    print(f'session {session}: {len(logs)} records, errors {sum(not r["ok"] for r in logs)}')


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--sessions', type=int, default=5, help='number of fresh-process sessions')
    ap.add_argument('--session', type=int, help='run one session in this process (internal)')
    ap.add_argument('--pause', type=float, default=5.0, help='seconds between sessions')
    a = ap.parse_args()
    if a.session is not None:
        run_session(a.session)
        return
    for s in range(1, a.sessions + 1):
        subprocess.run([sys.executable, '-m', 'src.final_benchmark', '--session', str(s)], cwd=ROOT, check=True)
        if s < a.sessions:
            time.sleep(a.pause)


if __name__ == '__main__':
    main()
