import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    workspace_root: Path
    openai_model: str
    max_file_lines: int
    tool_timeout_seconds: int


def load_settings() -> Settings:
    workspace = Path(os.getenv("REPOPILOT_WORKSPACE", os.getcwd())).expanduser()
    return Settings(
        workspace_root=workspace.resolve(),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5.4-mini"),
        max_file_lines=int(os.getenv("REPOPILOT_MAX_FILE_LINES", "220")),
        tool_timeout_seconds=int(os.getenv("REPOPILOT_TOOL_TIMEOUT_SECONDS", "20")),
    )
