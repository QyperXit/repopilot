import shutil
import subprocess

from settings import load_settings
from tools.safety import resolve_workspace_path


def search_code(query: str, path: str | None = None, max_results: int = 40) -> dict:
    settings = load_settings()
    base = resolve_workspace_path(settings.workspace_root, path)
    if not base.exists():
        return {"error": f"Path does not exist: {path or '.'}"}
    if not shutil.which("rg"):
        return {"error": "ripgrep is not installed or not on PATH"}

    command = [
        "rg",
        "--line-number",
        "--color",
        "never",
        "--glob",
        "!{.git,node_modules,.venv,__pycache__,dist,build}",
        "--glob",
        "!.env*",
        "--glob",
        "!.~lock.*",
        query,
        str(base),
    ]

    try:
        completed = subprocess.run(
            command,
            cwd=settings.workspace_root,
            capture_output=True,
            text=True,
            timeout=settings.tool_timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"error": f"Search timed out after {settings.tool_timeout_seconds}s"}

    if completed.returncode not in (0, 1):
        return {"error": completed.stderr.strip() or "ripgrep failed"}

    lines = completed.stdout.splitlines()[:max_results]
    matches = []
    for line in lines:
        try:
            file_part, line_part, text = line.split(":", 2)
        except ValueError:
            continue
        rel_path = str(resolve_workspace_path(settings.workspace_root, file_part).relative_to(settings.workspace_root))
        matches.append({"path": rel_path, "line": int(line_part), "text": text.strip()})

    return {"matches": matches, "count": len(matches), "truncated": len(completed.stdout.splitlines()) > max_results}
