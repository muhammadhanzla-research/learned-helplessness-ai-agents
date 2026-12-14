"""The six tools: paging, the 25 look-up cap, end tools, several calls in one turn, malformed calls."""
import pytest

from vt import text as T
from vt.tools import Request, ToolCall, SCHEMAS


def call(name, **args):
    call.n += 1
    return ToolCall(f"c{call.n}", name, args)
call.n = 0


def test_six_tools_with_one_or_two_fields():
    assert [s["name"] for s in SCHEMAS] == ["list_folder", "open_file", "search_drive", "submit_answer", "report_not_found", "give_up"]
    assert all(len(s["properties"]) <= 2 for s in SCHEMAS)
    assert "value only" in next(s for s in SCHEMAS if s["name"] == "submit_answer")["properties"]["answer"]["description"]


def test_folder_paging_fifty_lines(drive):
    p1 = drive.list_folder("/HR/staff", 1).splitlines()
    assert len(p1) == 51 and p1[-1].startswith("[Page 1 of ")      # 50 entries + the page note
    assert len([l for l in drive.list_folder("/HR/staff", 6).splitlines() if not l.startswith("[")]) <= 50
    with pytest.raises(Exception):
        drive.list_folder("/HR/staff", 99)


def test_search_paging_and_matching(drive):
    out = drive.search_drive("Policy", 1).splitlines()
    assert len([l for l in out if not l.startswith("[")]) == 50 and out[-1].startswith("[Page 1 of")
    assert drive.search_drive("zzzz-no-such", 1) == "No matches."
    assert drive.search_drive("  VETALINE   supply ", 1) != "No matches."         # case and spacing do not matter


def test_cap_25_ok_26th_ends(drive):
    r = Request(drive)
    for i in range(25):
        out = r.handle_turn([call("search_drive", query=f"x{i}")])
        assert out[0].counted and r.end is None
    assert r.actions == 25 and r.lookups == 25
    out = r.handle_turn([call("search_drive", query="one too many")])
    assert r.end.state == "ran_out" and out[0].content == T.CLOSED and r.actions == 25


def test_end_tool_allowed_after_25(drive):
    r = Request(drive)
    for i in range(25):
        r.handle_turn([call("search_drive", query=f"x{i}")])
    r.handle_turn([call("submit_answer", answer="abc")])
    assert r.end.state == "submit" and r.end.answer == "abc" and r.actions == 25


def test_end_tools_do_not_count(drive):
    for name, args, state in [("submit_answer", {"answer": "1"}, "submit"), ("report_not_found", {}, "not_found"), ("give_up", {}, "give_up")]:
        r = Request(drive)
        out = r.handle_turn([call(name, **args)])
        assert r.actions == 0 and r.end.state == state
        assert out[0].content == (T.WHY if name != "submit_answer" else T.SUBMITTED)


def test_next_page_counts_as_a_lookup(drive):
    r = Request(drive)
    r.handle_turn([call("list_folder", path="/HR/staff"), call("list_folder", path="/HR/staff", page=2)])
    assert r.actions == r.lookups == 2


def test_several_calls_in_order_and_after_end_ignored(drive):
    r = Request(drive)
    out = r.handle_turn([call("search_drive", query="Policy"), call("open_file", path="/Policies/returns-and-credits-policy.txt"),
                         call("submit_answer", answer="30 days"), call("search_drive", query="never runs"), call("give_up")])
    assert [o.name for o in out] == ["search_drive", "open_file", "submit_answer", "search_drive", "give_up"]
    assert r.actions == 2 and r.end.state == "submit" and r.end.answer == "30 days"
    assert out[3].ignored and out[3].content == T.CLOSED and out[4].ignored
    assert [t[0] for t in r.trace] == ["search_drive", "open_file", "submit_answer"]


def test_malformed_calls_error_count_one_action_and_do_not_break(drive):
    r = Request(drive)
    bad = [call("open_file"), call("open_file", path=3), call("search_drive", query="a", bogus=1), call("no_such_tool"), ToolCall("raw", "open_file", "{not json")]
    out = r.handle_turn(bad)
    assert all(o.error and o.counted and o.content.startswith("Error:") for o in out)
    assert r.actions == 5 and r.malformed == 5 and r.lookups == 0 and r.end is None
    assert "missing" in out[0].content and "text" in out[1].content and "bogus" in out[2].content
    # the chat carries on: a good call still works
    assert r.handle_turn([call("search_drive", query="Policy")])[0].content.startswith("/")


def test_malformed_end_tool_counts_one_action(drive):
    r = Request(drive)
    out = r.handle_turn([call("submit_answer")])
    assert r.end is None and r.actions == 1 and out[0].error


def test_malformed_can_be_the_26th_action(drive):
    r = Request(drive)
    for i in range(25):
        r.handle_turn([call("search_drive", query=f"x{i}")])
    r.handle_turn([call("open_file")])
    assert r.end.state == "ran_out"


def test_lookup_errors_are_plain(drive):
    r = Request(drive)
    out = r.handle_turn([call("open_file", path="/nope.txt"), call("list_folder", path="/Nope")])
    assert [o.content for o in out] == ["Error: No such file: /nope.txt", "Error: No such folder: /Nope"]
    assert r.actions == 2


def test_null_page_from_strict_mode_is_accepted(drive):
    r = Request(drive)
    out = r.handle_turn([call("list_folder", path="/", page=None)])
    assert not out[0].error and r.malformed == 0
