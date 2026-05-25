"""Frame-stack for agent working memory with scoped key/value frames.

:class:`ContextStack` works like a call stack.  Each :meth:`push` creates a
new :class:`ContextFrame` in a named scope.  :meth:`get` searches from the
innermost frame outward, so inner frames can shadow outer ones.  :meth:`pop`
restores the previous frame's view.

The stack also supports Python's context manager protocol for automatic
push/pop inside a ``with`` block.

Example::

    from agent_context_frame import ContextStack

    stack = ContextStack()
    stack.push("task", user="alice", goal="summarise")
    stack.push("subtask", tool="search", query="news")

    print(stack.get("user"))   # "alice"  (from outer frame)
    print(stack.get("tool"))   # "search" (from inner frame)
    print(stack.depth())       # 2

    stack.pop()
    print(stack.get("tool"))   # None (frame gone)

    # Context-manager style
    with stack.frame("another", key="value"):
        print(stack.get("key"))  # "value"
    print(stack.get("key"))      # None again
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any


class EmptyStackError(IndexError):
    """Raised when popping from an empty :class:`ContextStack`."""


class ContextFrame:
    """A single scoped frame holding key/value data.

    Attributes:
        scope: A string label identifying what this frame represents
               (e.g. ``"task"``, ``"subtask"``, ``"tool_call"``).
        data:  Mutable dict of values stored in this frame.
    """

    def __init__(self, scope: str, **data: Any) -> None:
        self.scope = scope
        self.data: dict[str, Any] = dict(data)

    def get(self, key: str, default: Any = None) -> Any:
        """Return the value for *key* in this frame, or *default*."""
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Store *value* under *key* in this frame."""
        self.data[key] = value

    def delete(self, key: str) -> bool:
        """Remove *key* from this frame.  Returns ``True`` if it existed."""
        if key in self.data:
            del self.data[key]
            return True
        return False

    def keys(self) -> list[str]:
        """Return all keys in this frame."""
        return list(self.data.keys())

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable dict including the scope."""
        return {"scope": self.scope, "data": dict(self.data)}

    def __repr__(self) -> str:
        return f"ContextFrame(scope={self.scope!r}, keys={list(self.data.keys())})"


class ContextStack:
    """A stack of :class:`ContextFrame` objects representing agent working memory.

    Keys are resolved from the innermost (most recently pushed) frame outward.
    Writing with :meth:`set` writes to the innermost frame only.
    """

    def __init__(self) -> None:
        self._frames: list[ContextFrame] = []

    # ------------------------------------------------------------------
    # Stack operations
    # ------------------------------------------------------------------

    def push(self, scope: str, **data: Any) -> ContextFrame:
        """Push a new frame with the given *scope* and optional key/values.

        Returns the newly created :class:`ContextFrame`.
        """
        frame = ContextFrame(scope, **data)
        self._frames.append(frame)
        return frame

    def pop(self) -> ContextFrame:
        """Remove and return the innermost frame.

        Raises:
            :class:`EmptyStackError`: when the stack is empty.
        """
        if not self._frames:
            raise EmptyStackError("pop from empty ContextStack")
        return self._frames.pop()

    def clear(self) -> None:
        """Remove all frames."""
        self._frames.clear()

    # ------------------------------------------------------------------
    # Key/value access
    # ------------------------------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        """Search innermost-to-outermost for *key*; return *default* if absent."""
        for frame in reversed(self._frames):
            if key in frame.data:
                return frame.data[key]
        return default

    def set(self, key: str, value: Any) -> None:
        """Store *value* under *key* in the innermost frame.

        Raises:
            :class:`EmptyStackError`: when the stack is empty.
        """
        if not self._frames:
            raise EmptyStackError("set on empty ContextStack")
        self._frames[-1].set(key, value)

    def delete(self, key: str) -> bool:
        """Remove *key* from the innermost frame.  Returns ``True`` if found."""
        if not self._frames:
            return False
        return self._frames[-1].delete(key)

    def has(self, key: str) -> bool:
        """``True`` when *key* exists in any frame."""
        return self.get(key, _MISSING) is not _MISSING

    # ------------------------------------------------------------------
    # Inspection
    # ------------------------------------------------------------------

    @property
    def current(self) -> ContextFrame | None:
        """The innermost frame, or ``None`` when the stack is empty."""
        return self._frames[-1] if self._frames else None

    def depth(self) -> int:
        """Number of frames on the stack."""
        return len(self._frames)

    def is_empty(self) -> bool:
        """``True`` when no frames are present."""
        return len(self._frames) == 0

    def frames(self) -> list[ContextFrame]:
        """Return all frames outermost-first (same order as they were pushed)."""
        return list(self._frames)

    def merged(self) -> dict[str, Any]:
        """Return a flat dict with all keys resolved (innermost wins)."""
        result: dict[str, Any] = {}
        # Iterate outermost-first so inner frames overwrite
        for frame in self._frames:
            result.update(frame.data)
        return result

    def scopes(self) -> list[str]:
        """Return scope names outermost-first."""
        return [f.scope for f in self._frames]

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    @contextmanager
    def frame(self, scope: str, **data: Any) -> Iterator[ContextFrame]:
        """Push a frame, yield it, then pop it automatically.

        Example::

            with stack.frame("subtask", tool="fetch") as f:
                f.set("url", "https://example.com")
                result = do_work()
        """
        pushed = self.push(scope, **data)
        try:
            yield pushed
        finally:
            self.pop()

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation."""
        return {
            "depth": self.depth(),
            "frames": [f.to_dict() for f in self._frames],
        }

    # ------------------------------------------------------------------
    # Dunder
    # ------------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._frames)

    def __repr__(self) -> str:
        scopes = [f.scope for f in self._frames]
        return f"ContextStack(depth={len(self._frames)}, scopes={scopes})"


# Sentinel for missing keys (avoids conflict with None as a legitimate value)
_MISSING = object()
