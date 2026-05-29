from pathlib import Path

from settings import load_settings
from tools.safety import relative_to_workspace, resolve_workspace_path, should_skip


def list_files(pattern: str = "*", max_results: int = 80, path: str | None = None) -> dict:
    settings = load_settings()
    base = resolve_workspace_path(settings.workspace_root, path)
    if not base.exists():
        return {"error": f"Path does not exist: {path or '.'}"}

    results: list[str] = []
    for item in base.rglob(pattern):
        if should_skip(item):
            continue
        if item.is_file():
            results.append(relative_to_workspace(settings.workspace_root, item))
        if len(results) >= max_results:
            break

    return {"files": results, "count": len(results), "truncated": len(results) >= max_results}


def read_file(path: str, start_line: int = 1, end_line: int | None = None) -> dict:
    settings = load_settings()
    file_path = resolve_workspace_path(settings.workspace_root, path)

    if not file_path.exists():
        return {"error": f"File does not exist: {path}"}
    if not file_path.is_file():
        return {"error": f"Not a file: {path}"}
    if should_skip(file_path):
        return {"error": f"Refusing to read skipped path: {path}"}

    start = max(start_line, 1)
    requested_end = end_line or start + settings.max_file_lines - 1
    max_end = start + settings.max_file_lines - 1
    end = min(requested_end, max_end)

    try:
        lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        return {"error": str(exc)}

    selected = [
        {"line": number, "text": lines[number - 1]}
        for number in range(start, min(end, len(lines)) + 1)
    ]

    return {
        "path": relative_to_workspace(settings.workspace_root, file_path),
        "start_line": start,
        "end_line": min(end, len(lines)),
        "total_lines": len(lines),
        "lines": selected,
        "truncated": requested_end > max_end,
    }


def get_file_tree(path: str | None = None, max_depth: int = 3, max_entries: int = 120) -> dict:
    settings = load_settings()
    base = resolve_workspace_path(settings.workspace_root, path)
    if not base.exists():
        return {"error": f"Path does not exist: {path or '.'}"}

    entries: list[str] = []
    base_depth = len(base.parts)

    for item in sorted(base.rglob("*")):
        if should_skip(item):
            continue
        depth = len(item.parts) - base_depth
        if depth > max_depth:
            continue
        suffix = "/" if item.is_dir() else ""
        entries.append(f"{relative_to_workspace(settings.workspace_root, item)}{suffix}")
        if len(entries) >= max_entries:
            break

    return {"root": str(base), "entries": entries, "truncated": len(entries) >= max_entries}

