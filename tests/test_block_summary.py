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


CHAIN_LOG = """strategy v9.9.0 (no-opener-allin)
deck spear-giant: Knight · Archers · Minions · Spear Goblins · Fireball · Giant · Mini P.E.K.K.A · Musketeer
  our trophies: 609
  RESULT: loss  (banner_y=145, trophy -30)  deploys=19 defends=4  streak=0
  RESULT: win  (banner_y=537, trophy +30)  deploys=26 defends=1  streak=1
  RESULT: win  (gold-fallback, trophy None)  deploys=56 defends=19  streak=2
"""


def test_the_chain_log_has_no_run_header_and_is_one_run_not_zero():
    """cra-blocks-3to5.sh tees the runner directly: no `block on <sha>` line, but 47 real results."""
    runs = parse_runs(CHAIN_LOG, build="1a35f85")
    assert len(runs) == 1 and len(runs[0]["rows"]) == 3
    assert runs[0]["build"] == "1a35f85" and runs[0]["version"] == "v9.9.0"
    assert runs[0]["trophies_before"] == "609"


def test_a_headerless_log_summarises_instead_of_reading_as_a_missing_block(tmp_path):
    p = tmp_path / "2026-12-10.out"
    p.write_text(CHAIN_LOG)
    out = tmp_path / "s.json"
    assert main([str(p), "--out", str(out), "--build", "1a35f85"]) == 0
    s = json.loads(out.read_text())
    assert s["matches"] == 3 and s["wins"] == 2
    assert s["longest_win_streak"] == 2 and s["trophies_before"] == "609"
    assert s["dumped"] == 1


def test_a_headerless_log_with_no_results_is_still_a_missing_block(tmp_path, capsys):
    p = tmp_path / "2026-12-10.out"
    p.write_text("[04:56:27] lobby ok\nstrategy v9.9.0\n")
    assert main([str(p), "--out", str(tmp_path / "s.json")]) == 2
    assert "BLOCK INCOMPLETE" in capsys.readouterr().err


# The row shape from 2026-12-13 07:54 onward: `attempts=N` sits between defends and streak. A positional
# pattern scored that morning's whole block as 0 results and the chain aborted a block that played 5 matches.
ATTEMPTS_LOG = """[09:17:48] lobby ok
[09:17:48] block on 8a3843a | trophies before 1036
strategy v9.12.0 (intercept-in-front)
  RESULT: loss  (banner_y=145, trophy -29)  deploys=22 defends=8  attempts=24  streak=0
  RESULT: loss  (banner_y=144, trophy +7)  deploys=12 defends=6  attempts=14  streak=0
  RESULT: win  (banner_y=538, trophy None)  deploys=34 defends=3  attempts=37  streak=1
  RESULT: loss  (banner_y=145, trophy -30)  deploys=15 defends=4  attempts=15  streak=0
"""


def test_extra_fields_between_defends_and_streak_do_not_zero_the_block():
    s = build_summary(ATTEMPTS_LOG, "2026-12-13", scope="last")
    assert s["matches"] == 4 and s["wins"] == 1 and s["losses"] == 3
    assert s["seq"] == "LLWL"
    assert s["trophies_before"] == "1036"
    assert s["trophy_delta_known"] == -52 and s["trophy_delta_unread"] == 1


def test_attempts_is_reported_separately_from_confirmed_deploys():
    """deploys is confirmed-only; attempts is the placement count. Both must survive the parse."""
    s = build_summary(ATTEMPTS_LOG, "2026-12-13", scope="last")
    assert s["deploys_mean"] == 20.8 and s["attempts_mean"] == 22.5


def test_a_result_row_with_a_missing_field_is_not_counted():
    """A truncated row must not become a fabricated match with a guessed deploy count."""
    log = ("[09:17:48] block on 8a3843a | trophies before 1036\n"
           "  RESULT: win  (banner_y=537, trophy +30)  deploys=31 defends=4\n")
    assert parse_runs(log)[0]["rows"] == []
