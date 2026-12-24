"""Ask the local Qwen4 model to review the recent losses, given the parsed per-match summaries.

The model gets facts only - counts the logs actually contain - and is asked for causes, not sympathy. Timing, elixir
and decision-mix are included because the win rate tracks deploy volume: losses happen when the bot deploys less, and
that has to be visible in the input for the answer to be about play rather than about luck.

    python tools/llm_review_losses.py --n 15
"""
import argparse
import os
import subprocess
import sys

import requests

HUB = "http://127.0.0.1:9010/v1/chat/completions"
MODEL = "OpenUncensored/Qwen4-35B-A3B-Uncensored-GGUF:Q4_K_M"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=15)
    a = ap.parse_args()

    out = subprocess.run([sys.executable, "tools/last_losses.py", "--n", str(a.n)],
                         capture_output=True, text=True).stdout
    prompt = f"""You are reviewing a Clash Royale bot's recent losses. Below are the last {a.n} lost matches, parsed from
its run logs. Each line: strategy version, duration, deploys (with how each deploy was confirmed: hand read or elixir
drop), defends, attempts, trophy delta, elixir generated/spent, then the most common decision types.

Context you may use:
- Deck is spear-giant (Goblins, Archers, Minions, Spear Goblins, Fireball, Giant, Mini P.E.K.K.A, Musketeer).
- Across all history this bot wins ~47%. Win rate strongly tracks deploy volume: matches with <=14 deploys win ~6%,
  15-24 ~31%, 25-34 ~46%, 35+ ~56%.
- LOW-CONF means a decision was taken without confident hand identification.

Answer these three questions, plainly, with numbers from the data:
1. What distinguishes these losses - is it low deploy volume, high defends, elixir waste, or something else?
2. Which two fixes would give the largest win-rate gain, ranked?
3. What would you measure next to confirm your explanation?

Data:
{out}
"""
    r = requests.post(HUB, json={"model": MODEL, "temperature": 0.2, "max_tokens": 900,
                                 "messages": [{"role": "user", "content": prompt}]}, timeout=600)
    r.raise_for_status()
    print(r.json()["choices"][0]["message"]["content"])


if __name__ == "__main__":
    main()
