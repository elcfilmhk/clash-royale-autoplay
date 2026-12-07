"""Attribute deploy-attempt losses from runner logs or Codex session JSONL.

Examples:

    python tools/deploy_failure_report.py runs/v79b26-0134.log
    python tools/deploy_failure_report.py --session path/to/session.jsonl --version 9.3
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

SUMMARY_RE = re.compile(
    r"deploys: confirmed hand=(\d+) elixir=(\d+).*?"
    r"retried=(\d+) gaveup=(\d+) unknown=(\d+) unaffordable=(\d+)"
)
ATTEMPTS_RE = re.compile(r"attempts=(\d+)")
RESULT_RE = re.compile(r"RESULT: (win|loss|draw)")
NO_SPEND_RE = re.compile(r"\[deploy\].*no spend")
COORD_RETRY_RE = re.compile(r"no spend - retry at x=")
GAVEUP_RE = re.compile(r"still in hand after retry - giving up")
HAND_CONF_RE = re.compile(r"hand_conf=\[([0-9., ]+)\]")


def _chunks(text: str) -> list[str]:
    return re.split(r"=== match \d+", text)[1:]


def parse_text(text: str) -> dict:
    matches = []
    for chunk in _chunks(text):
        summaries = list(SUMMARY_RE.finditer(chunk))
        attempts = list(ATTEMPTS_RE.finditer(chunk))
        results = list(RESULT_RE.finditer(chunk))
        if not summaries or not attempts or not results:
            continue
        s = summaries[-1]
        hand, elixir, retried, gaveup, unknown, unaffordable = map(int, s.groups())
        confirmed = hand + elixir
        attempt_count = int(attempts[-1].group(1))
        matches.append({
            "result": results[-1].group(1),
            "confirmed": confirmed,
            "attempts": attempt_count,
            "retried": retried,
            "gaveup": gaveup,
            "unknown": unknown,
            "unaffordable": unaffordable,
            "no_spend": len(NO_SPEND_RE.findall(chunk)),
            "coordinate_retries": len(COORD_RETRY_RE.findall(chunk)),
            "giveup_lines": len(GAVEUP_RE.findall(chunk)),
            "low_conf_frames": len(HAND_CONF_RE.findall(chunk)),
        })
    confirmed = sum(m["confirmed"] for m in matches)
    attempts = sum(m["attempts"] for m in matches)
    failed = attempts - confirmed
    explicit = sum(m["gaveup"] + m["unknown"] + m["unaffordable"] for m in matches)
    return {
        "matches": matches,
        "n": len(matches),
        "wins": sum(m["result"] == "win" for m in matches),
        "losses": sum(m["result"] == "loss" for m in matches),
        "draws": sum(m["result"] == "draw" for m in matches),
        "confirmed": confirmed,
        "attempts": attempts,
        "failed_attempts": failed,
        "confirmed_per_match": confirmed / len(matches) if matches else 0.0,
        "attempts_per_match": attempts / len(matches) if matches else 0.0,
        "no_spend_per_match": sum(m["no_spend"] for m in matches) / len(matches) if matches else 0.0,
        "coordinate_retry_per_match": sum(m["coordinate_retries"] for m in matches) / len(matches) if matches else 0.0,
        "gaveup_per_match": sum(m["gaveup"] for m in matches) / len(matches) if matches else 0.0,
        "unaffordable_per_match": sum(m["unaffordable"] for m in matches) / len(matches) if matches else 0.0,
        "explicit_failed_decisions": explicit,
        "silent_rejected_attempts": failed - explicit,
    }


def session_outputs(path: Path, version: str) -> list[str]:
    needle = f"strategy v{version}"
    outputs = []
    seen = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if record.get("type") != "event_msg":
            continue
        item = (record.get("payload") or {}).get("item") or {}
        if item.get("type") != "CommandExecution":
            continue
        output = item.get("aggregated_output") or ""
        if needle not in output or "deploys: confirmed" not in output:
            continue
        digest = hashlib.sha1(output.encode()).hexdigest()
        if digest not in seen:
            outputs.append(output)
            seen.add(digest)
    return outputs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="*")
    ap.add_argument("--session")
    ap.add_argument("--version")
    a = ap.parse_args()
    texts = [Path(p).read_text(encoding="utf-8", errors="replace") for p in a.logs]
    if a.session:
        if not a.version:
            ap.error("--version is required with --session")
        texts.extend(session_outputs(Path(a.session), a.version))
    merged = parse_text("\n=== match 0\n".join(texts))
    print(json.dumps(merged, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
