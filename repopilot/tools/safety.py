from pathlib import Path


SKIP_DIRS = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "build",
    "dist",
    "node_modules",
}

SKIP_FILE_NAMES = {
    ".env",
    ".env.local",
    ".env.development",
    ".env.production",
}

SKIP_FILE_PREFIXES = (".~lock.",)
SKIP_FILE_SUFFIXES = (".pyc",)


def resolve_workspace_path(workspace_root: Path, requested_path: str | None = None) -> Path:
    if not requested_path:
        return workspace_root

    raw_path = Path(requested_path).expanduser()
    candidate = raw_path if raw_path.is_absolute() else workspace_root / raw_path
    resolved = candidate.resolve()

    if resolved != workspace_root and workspace_root not in resolved.parents:
        raise ValueError(f"Path escapes workspace: {requested_path}")

    return resolved


def should_skip(path: Path) -> bool:
    return (
        any(part in SKIP_DIRS for part in path.parts)
        or path.name in SKIP_FILE_NAMES
        or path.name.startswith(SKIP_FILE_PREFIXES)
        or path.name.endswith(SKIP_FILE_SUFFIXES)
    )


def relative_to_workspace(workspace_root: Path, path: Path) -> str:
    return str(path.resolve().relative_to(workspace_root))
