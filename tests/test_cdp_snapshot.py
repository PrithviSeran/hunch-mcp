"""CDP snapshot filter: live regions and named lists appear as lines; unnamed ones don't."""
from hunch import cdp


def _node(nid, role, name="", children=(), parent=None, ignored=False):
    n = {"nodeId": nid, "role": {"value": role}, "childIds": list(children),
         "backendDOMNodeId": int(nid) + 100}
    if name:
        n["name"] = {"value": name}
    if parent:
        n["parentId"] = parent
    if ignored:
        n["ignored"] = True
    return n


def _snapshot(nodes):
    s = cdp.CDPSession.__new__(cdp.CDPSession)
    s.registry, s._counter, s.snapshot_count = {}, 0, 0
    s.target_id = "t"
    s._follow_new_tab = lambda: None

    def command(method, params=None):
        if method == "Accessibility.getFullAXTree":
            return {"nodes": nodes}
        if method == "Page.getFrameTree":
            return {"frameTree": {"frame": {"id": "f", "loaderId": "l", "url": "u"}}}
        if method == "Runtime.evaluate":
            return {"result": {"value": "Page"}}
        return {}
    s._cmd = command
    text, meta = s.snapshot()
    return s, text.splitlines()[1:], meta


def test_status_text_and_named_list_appear_as_lines():
    nodes = [
        _node("1", "RootWebArea", "Page", ["2", "4", "7", "9"]),
        _node("2", "status", "", ["3"], "1"),
        _node("3", "StaticText", "Item deleted", [], "2"),
        _node("4", "list", "Done", ["5"], "1"),
        _node("5", "listitem", "", ["6"], "4"),
        _node("6", "button", "Write tests", [], "5"),
        _node("7", "list", "", ["8"], "1"),           # unnamed list: not a line
        _node("8", "link", "Home", [], "7"),
        _node("9", "status", "", [], "1"),            # empty live region: not a line
    ]
    s, lines, meta = _snapshot(nodes)
    assert lines == [
        '[e1] status "Item deleted"',
        '  [e2] StaticText "Item deleted"',
        '[e3] list "Done"',
        '  [e4] button "Write tests"',
        '[e5] link "Home"',
    ]
    assert s.registry["e1"] == 102 and s.registry["e3"] == 104
    assert meta["refs"] == 5


def test_log_and_alert_use_their_text_when_unnamed():
    nodes = [
        _node("1", "RootWebArea", "Page", ["2", "5"]),
        _node("2", "log", "", ["3"], "1"),
        _node("3", "generic", "", ["4"], "2"),
        _node("4", "StaticText", "Build passed", [], "3"),
        _node("5", "alert", "", ["6"], "1"),
        _node("6", "StaticText", "Saved", [], "5"),
    ]
    _, lines, _ = _snapshot(nodes)
    assert lines[0] == '[e1] log "Build passed"'
    assert '[e3] alert "Saved"' in lines
