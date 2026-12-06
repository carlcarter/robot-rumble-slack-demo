"""The DemoJam Premiere story: it routes, it runs in stage mode, and its numbers agree."""
import asyncio

from agent import agent as agent_mod
from agent import slackcode
from scenarios import load_scenario, route_scenario
from listeners.events.app_mentioned import STAGE_SCENARIOS
from listeners.events.slack_code import recognize_code_action

s = load_scenario("se_renewal_export")


def test_the_trigger_routes_to_the_story_and_runs_in_place():
    assert route_scenario("build the Excel export Carl promised Hobbs & Shaw") == "se_renewal_export"
    assert "se_renewal_export" in STAGE_SCENARIOS


def test_the_red_card_still_routes():
    assert route_scenario("fix the late stop on red cards in line_follower.py") == "robot_red_card"


def test_the_scan_beat_is_the_check():
    for said in ("run the security scan", "@Claude AI scan it", "run the scan please"):
        assert recognize_code_action(said) == "check", said


def test_the_numbers_agree_everywhere():
    n = str(s.SCAN["draft_high"])
    assert n in s.check_fail_report() and n in s.recap_canvas()
    assert str(s.SCAN["other_customers"]) in s.check_fail_report()
    assert str(s.SCAN["tests_passed"]) in s.check_pass_report()


def test_every_beat_speaker_is_a_participant():
    names = {p["name"] for p in s.PARTICIPANTS}
    assert all(b["name"] in names for b in s.participant_beats())


def test_the_patch_fixes_what_the_scan_flags():
    assert "without sharing" in s.base_diff() and "with sharing" in s.patch_diff()
    assert "WITH USER_MODE" in s.patch_diff()


def test_scripted_replies_follow_the_channels_story(monkeypatch):
    monkeypatch.setenv("SCRIPTED_ONLY", "1")
    monkeypatch.delenv("SCRIPTED_SCENARIO", raising=False)
    slackcode._CHANNEL_SCENARIO["CPREMIERE"] = "se_renewal_export"
    try:
        assert agent_mod.scripted_reply("The task: build the export", "CPREMIERE") == s.SCRIPTED_REPLIES["open"]
        assert agent_mod.scripted_reply("Request: can I approve it?", "CPREMIERE") == s.provenance()["who_approves"]
        red = load_scenario("robot_red_card")
        assert agent_mod.scripted_reply("The task: fix it", "COTHER") == red.SCRIPTED_REPLIES["open"]
    finally:
        slackcode._CHANNEL_SCENARIO.pop("CPREMIERE", None)
