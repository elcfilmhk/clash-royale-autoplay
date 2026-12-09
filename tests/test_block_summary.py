"""The review job reads the block summary, so a parser that quietly finds zero results is the worst failure mode."""

import json

from tools.block_summary import build_summary, main, parse_runs, summarise, wilson

LOG = """[08:11:03] lobby ok
[08:11:04] block on 114b4d8 | trophies before 727
strategy v9.6.0 (attack-floor)
deck spear-giant: Knight · Archers · Minions

=== match 1 (strategy v9.6.0) ===
t=  2.1s ATTACK-FLOOR Giant at 9.9 elixir
  deploys: confirmed hand=14 elixir=10
  RESULT: win  (banner_y=537, trophy +30)  deploys=31 defends=4  streak=1
  RESULT: loss  (banner_y=144, trophy -30)  deploys=12 defends=6  streak=0
[09:36:52] lobby ok
[09:36:52] block on 3dd8c0b | trophies before 755
strategy v9.7.0 (loose-amb)
  RESULT: win  (banner_y=537, trophy +29)  deploys=26 defends=5  streak=1
  RESULT: loss  (gold-fallback, trophy None)  deploys=44 defends=9  streak=0
  RESULT: win  (banner_y=538, trophy +30)  deploys=22 defends=7  streak=1
  RESULT: win  (banner_y=537, trophy None)  deploys=26 defends=11  streak=2
  RESULT: loss  (banner_y=146, trophy -30)  deploys=27 defends=4  streak=0
"""


def test_result_lines_are_actually_matched():
    """The old regex anchor (`^\\s*win deploys=`) matched nothing — a 50-match block read as matches: 0."""
    runs = parse_runs(LOG)
    assert [len(r["rows"]) for r in runs] == [2, 5]
    assert sum(len(r["rows"]) for r in runs) == 7


def test_last_scope_reports_the_final_block_on_its_own_build():
    s = build_summary(LOG, "2026-12-09", scope="last")
    assert s["build"] == "3dd8c0b" and s["strategy"] == "v9.7.0"
    assert s["matches"] == 5 and s["wins"] == 3 and s["losses"] == 2
    assert s["trophies_before"] == "755"
    assert s["seq"] == "WLWWL"


def test_all_scope_keeps_every_run_and_lists_them():
    s = build_summary(LOG, "2026-12-09", scope="all")
    assert s["matches"] == 7 and s["wins"] == 4
    assert [r["build"] for r in s["runs"]] == ["114b4d8", "3dd8c0b"]
    assert [r["matches"] for r in s["runs"]] == [2, 5]
    assert s["runs"][0]["strategy"] == "v9.6.0"


def test_streak_counts_the_longest_run_of_wins():
    assert build_summary(LOG, "2026-12-09", scope="last")["longest_win_streak"] == 2


def test_unreadable_trophy_deltas_are_counted_not_guessed():
    # +29, gold-fallback, +30, None, -30 -> only the two readable-at-failure rows are unknown
    s = build_summary(LOG, "2026-12-09", scope="last")
    assert s["trophy_delta_known"] == 29
    assert s["trophy_delta_unread"] == 2


def test_starved_and_dumped_deploy_counts_use_the_documented_thresholds():
    rows = [
        {"verdict": "win", "delta": 30, "deploys": 9, "defends": 3, "streak": 1},
        {"verdict": "win", "delta": 30, "deploys": 15, "defends": 3, "streak": 2},
        {"verdict": "loss", "delta": -30, "deploys": 41, "defends": 9, "streak": 0},
    ]
    s = summarise(rows)
    assert s["starved"] == 1 and s["dumped"] == 1


def test_wilson_interval_widens_the_estimate():
    lo, hi = wilson(11, 28)
    assert 0.20 < lo < 0.28 and 0.53 < hi < 0.60


def test_a_short_log_exits_nonzero_so_a_crashed_block_is_not_a_bad_block(tmp_path, capsys):
    p = tmp_path / "2026-12-09.out"
    p.write_text("[08:11:04] block on abc1234 | trophies before 700\n"
                 "  RESULT: win  (banner_y=537, trophy +30)  deploys=20 defends=5  streak=1\n")
    assert main([str(p), "--out", str(tmp_path / "s.json")]) == 2
    assert "BLOCK INCOMPLETE" in capsys.readouterr().err


def test_a_full_log_writes_the_summary_file(tmp_path):
    p = tmp_path / "2026-12-09.out"
    p.write_text(LOG)
    out = tmp_path / "2026-12-09.json"
    assert main([str(p), "--out", str(out), "--scope", "all"]) == 0
    blob = json.loads(out.read_text())
    assert blob["date"] == "2026-12-09" and blob["matches"] == 7
