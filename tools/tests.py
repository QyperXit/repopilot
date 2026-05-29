import subprocess
import sys

from settings import load_settings
from tools.safety import resolve_workspace_path


def run_tests(path: str | None = None) -> dict:
    settings = load_settings()
    command = [sys.executable, "-m", "pytest"]

    if path:
        target = resolve_workspace_path(settings.workspace_root, path)
        if not target.exists():
            return {"error": f"Test target does not exist: {path}"}
        command.append(str(target))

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
        return {"error": f"Tests timed out after {settings.tool_timeout_seconds}s"}

    output = "\n".join(part for part in [completed.stdout, completed.stderr] if part).strip()
    return {
        "command": " ".join(command),
        "exit_code": completed.returncode,
        "output": output[-6000:],
        "truncated": len(output) > 6000,
    }

