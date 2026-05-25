# agent-context-frame

Frame-stack for agent working memory with scoped key/value frames. Zero dependencies.

## Install

```bash
pip install agent-context-frame
```

## Quick start

```python
from agent_context_frame import ContextStack

stack = ContextStack()
stack.push("task", user="alice", goal="summarise")
stack.push("subtask", tool="search", query="news")

print(stack.get("user"))   # "alice"  (resolved from outer frame)
print(stack.get("tool"))   # "search" (from inner frame)
print(stack.depth())       # 2

stack.pop()
print(stack.get("tool"))   # None (frame removed)

# Context-manager style — auto pop on exit
with stack.frame("another", key="value") as f:
    f.set("extra", 42)
    print(stack.get("key"))    # "value"
    print(stack.get("extra"))  # 42
# Frame automatically popped here
```

## Concepts

- **Frame**: a named scope holding key/value data.
- **Stack**: frames stacked outermost-to-innermost.
- **get**: searches innermost-first, so inner frames shadow outer ones.
- **set**: writes to the innermost frame only.
- **merged**: flattened view with inner values winning.

## API

### `ContextStack`

| Method | Description |
|---|---|
| `push(scope, **data)` | Push a new frame; returns `ContextFrame` |
| `pop()` | Remove and return innermost frame |
| `clear()` | Remove all frames |
| `get(key, default=None)` | Resolve key innermost-first |
| `set(key, value)` | Write to innermost frame |
| `delete(key)` | Remove key from innermost frame |
| `has(key)` | `True` if key exists in any frame |
| `current` | Innermost frame, or `None` |
| `depth()` | Number of frames |
| `frames()` | All frames outermost-first |
| `scopes()` | Scope names outermost-first |
| `merged()` | Flat dict, inner values win |
| `frame(scope, **data)` | Context manager: push + auto-pop |
| `to_dict()` | JSON-serialisable representation |

### `ContextFrame`

| Method | Description |
|---|---|
| `get(key, default=None)` | Read from this frame |
| `set(key, value)` | Write to this frame |
| `delete(key)` | Remove key; returns `True` if it existed |
| `keys()` | All keys in this frame |
| `to_dict()` | JSON-serialisable dict |

## License

MIT
