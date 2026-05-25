"""Frame-stack for agent working memory with scoped key/value frames."""

from __future__ import annotations

from .core import ContextFrame, ContextStack, EmptyStackError

__all__ = [
    "ContextFrame",
    "ContextStack",
    "EmptyStackError",
]
