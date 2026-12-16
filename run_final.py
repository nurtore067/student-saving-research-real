"""Reproduce every number and figure of the final paper with one command.

    python run_final.py            # from archived logs and persona answers (~1 min)
    python run_final.py --measure  # also re-run the 5-session benchmark on this machine (~1 min more)

Steps: unit tests -> calculator verification -> (optional) benchmark ->
merge LLM-persona answers -> statistics and figures -> copy figures into paper/.
The LLM-persona answers themselves are archived, not regenerated: re-asking a
language model gives different answers (see docs/llm_persona_protocol.md).
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def step(title, *cmd):
    print(f'\n=== {title}')
    subprocess.run([sys.executable, *cmd], cwd=ROOT, check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--measure', action='store_true', help='replace benchmark logs with a new run')
    a = ap.parse_args()
    step('Unit tests', '-m', 'unittest', 'discover', '-s', 'tests')
    step('Calculator verification (TQ1)', '-m', 'src.verify_calculator')
    if a.measure:
        step('Benchmark, 5 sessions (TQ2)', '-m', 'src.final_benchmark', '--sessions', '5')
    step('Merge archived LLM-persona answers (not in paper)', 'scripts/collect_llm_personas.py')
    step('Statistics and figures', '-m', 'src.final_analysis')
    step('Real student data, SAVINGS Trial (TQ3)', '-m', 'src.real_data_eval')
    for name in ['final_latency_vs_load.pdf']:
        shutil.copy(ROOT / 'reports/figures' / name, ROOT / 'paper/figures' / name)
    print('\nDone: data/processed/final_*.csv|json, reports/figures/final_*, paper/figures/')


if __name__ == '__main__':
    main()
