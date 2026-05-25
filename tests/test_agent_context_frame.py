"""Tests for agent-context-frame."""

from __future__ import annotations

import pytest

from agent_context_frame import ContextFrame, ContextStack, EmptyStackError

# ---------------------------------------------------------------------------
# ContextFrame
# ---------------------------------------------------------------------------


def test_frame_defaults():
    f = ContextFrame("task")
    assert f.scope == "task"
    assert f.data == {}


def test_frame_initial_data():
    f = ContextFrame("task", user="alice", goal="summarise")
    assert f.data["user"] == "alice"
    assert f.data["goal"] == "summarise"


def test_frame_get_existing():
    f = ContextFrame("s", key="val")
    assert f.get("key") == "val"


def test_frame_get_missing_default():
    f = ContextFrame("s")
    assert f.get("missing") is None


def test_frame_get_custom_default():
    f = ContextFrame("s")
    assert f.get("missing", 42) == 42


def test_frame_set():
    f = ContextFrame("s")
    f.set("x", 99)
    assert f.get("x") == 99


def test_frame_set_overwrites():
    f = ContextFrame("s", x=1)
    f.set("x", 2)
    assert f.get("x") == 2


def test_frame_delete_existing():
    f = ContextFrame("s", key="val")
    removed = f.delete("key")
    assert removed is True
    assert f.get("key") is None


def test_frame_delete_missing():
    f = ContextFrame("s")
    assert f.delete("no_such_key") is False


def test_frame_keys():
    f = ContextFrame("s", a=1, b=2)
    assert set(f.keys()) == {"a", "b"}


def test_frame_to_dict():
    f = ContextFrame("mytask", x=10)
    d = f.to_dict()
    assert d["scope"] == "mytask"
    assert d["data"]["x"] == 10


def test_frame_repr():
    f = ContextFrame("task", key="val")
    r = repr(f)
    assert "task" in r
    assert "key" in r


# ---------------------------------------------------------------------------
# ContextStack — construction
# ---------------------------------------------------------------------------


def test_stack_new_empty():
    s = ContextStack()
    assert s.is_empty()
    assert s.depth() == 0
    assert len(s) == 0


def test_stack_current_empty():
    s = ContextStack()
    assert s.current is None


def test_stack_repr_empty():
    s = ContextStack()
    assert "ContextStack" in repr(s)


# ---------------------------------------------------------------------------
# ContextStack — push / pop
# ---------------------------------------------------------------------------


def test_push_returns_frame():
    s = ContextStack()
    f = s.push("task")
    assert isinstance(f, ContextFrame)
    assert f.scope == "task"


def test_push_increments_depth():
    s = ContextStack()
    s.push("a")
    s.push("b")
    assert s.depth() == 2


def test_push_with_data():
    s = ContextStack()
    f = s.push("task", user="bob")
    assert f.data["user"] == "bob"


def test_pop_returns_frame():
    s = ContextStack()
    pushed = s.push("task")
    popped = s.pop()
    assert pushed is popped


def test_pop_decrements_depth():
    s = ContextStack()
    s.push("a")
    s.push("b")
    s.pop()
    assert s.depth() == 1


def test_pop_empty_raises():
    s = ContextStack()
    with pytest.raises(EmptyStackError):
        s.pop()


def test_clear():
    s = ContextStack()
    s.push("a")
    s.push("b")
    s.clear()
    assert s.is_empty()


# ---------------------------------------------------------------------------
# ContextStack — get / set / delete / has
# ---------------------------------------------------------------------------


def test_get_from_innermost():
    s = ContextStack()
    s.push("outer", key="outer_val")
    s.push("inner", key="inner_val")
    assert s.get("key") == "inner_val"


def test_get_falls_through_to_outer():
    s = ContextStack()
    s.push("outer", shared="outer_shared")
    s.push("inner")  # no 'shared' key
    assert s.get("shared") == "outer_shared"


def test_get_missing_returns_default():
    s = ContextStack()
    s.push("a")
    assert s.get("no_such_key") is None


def test_get_none_as_value():
    # None should be returned correctly (not treated as missing)
    s = ContextStack()
    s.push("a", key=None)
    assert s.get("key") is None


def test_has_existing():
    s = ContextStack()
    s.push("a", x=1)
    assert s.has("x")


def test_has_missing():
    s = ContextStack()
    s.push("a")
    assert not s.has("missing")


def test_has_in_outer():
    s = ContextStack()
    s.push("outer", y=2)
    s.push("inner")
    assert s.has("y")


def test_set_writes_to_innermost():
    s = ContextStack()
    s.push("outer")
    s.push("inner")
    s.set("key", "from_inner")
    assert s.current.get("key") == "from_inner"
    # outer frame is unchanged
    assert s.frames()[0].get("key") is None


def test_set_empty_raises():
    s = ContextStack()
    with pytest.raises(EmptyStackError):
        s.set("x", 1)


def test_delete_from_innermost():
    s = ContextStack()
    s.push("a", key="val")
    result = s.delete("key")
    assert result is True
    assert s.get("key") is None


def test_delete_empty_returns_false():
    s = ContextStack()
    assert s.delete("anything") is False


# ---------------------------------------------------------------------------
# ContextStack — current / frames / scopes
# ---------------------------------------------------------------------------


def test_current_is_innermost():
    s = ContextStack()
    s.push("outer")
    inner = s.push("inner")
    assert s.current is inner


def test_frames_order():
    s = ContextStack()
    s.push("first")
    s.push("second")
    scopes = [f.scope for f in s.frames()]
    assert scopes == ["first", "second"]


def test_scopes():
    s = ContextStack()
    s.push("a")
    s.push("b")
    s.push("c")
    assert s.scopes() == ["a", "b", "c"]


# ---------------------------------------------------------------------------
# ContextStack — merged
# ---------------------------------------------------------------------------


def test_merged_empty():
    s = ContextStack()
    assert s.merged() == {}


def test_merged_single():
    s = ContextStack()
    s.push("a", x=1, y=2)
    assert s.merged() == {"x": 1, "y": 2}


def test_merged_inner_wins():
    s = ContextStack()
    s.push("outer", key="outer_val", only_outer=True)
    s.push("inner", key="inner_val", only_inner=True)
    m = s.merged()
    assert m["key"] == "inner_val"
    assert m["only_outer"] is True
    assert m["only_inner"] is True


# ---------------------------------------------------------------------------
# ContextStack — context manager
# ---------------------------------------------------------------------------


def test_frame_context_manager_basic():
    s = ContextStack()
    with s.frame("sub", x=10) as f:
        assert f.scope == "sub"
        assert s.depth() == 1
        assert s.get("x") == 10
    assert s.depth() == 0


def test_frame_context_manager_pops_on_exception():
    s = ContextStack()
    try:
        with s.frame("sub", x=1):
            raise ValueError("oops")
    except ValueError:
        pass
    assert s.is_empty()


def test_frame_context_manager_nested():
    s = ContextStack()
    s.push("outer", level="outer")
    with s.frame("inner", level="inner"):
        assert s.get("level") == "inner"
        assert s.depth() == 2
    assert s.get("level") == "outer"
    assert s.depth() == 1


# ---------------------------------------------------------------------------
# ContextStack — to_dict
# ---------------------------------------------------------------------------


def test_to_dict():
    s = ContextStack()
    s.push("task", key="val")
    d = s.to_dict()
    assert d["depth"] == 1
    assert len(d["frames"]) == 1
    assert d["frames"][0]["scope"] == "task"


def test_to_dict_empty():
    s = ContextStack()
    d = s.to_dict()
    assert d["depth"] == 0
    assert d["frames"] == []
