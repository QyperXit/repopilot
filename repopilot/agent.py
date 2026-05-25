import json
from typing import Any

from openai import OpenAI

from models import ToolCallRecord
from settings import load_settings
from tools import TOOL_REGISTRY


SYSTEM_PROMPT = """You are RepoPilot, a coding assistant for understanding repositories.

Use tools before answering when the question asks about files, code, tests, architecture, or implementation details.
Ground answers in file paths and line numbers when available.
Do not claim you inspected code unless a tool result supports it.
You cannot edit files or run arbitrary shell commands.
If a tool errors, explain the limitation and continue with available evidence.
"""


TOOL_SCHEMAS = [
    {
        "type": "function",
        "name": "list_files",
        "description": "List files inside the configured workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Glob pattern, for example '*.py'."},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 200},
                "path": {"type": "string", "description": "Optional workspace-relative path."},
            },
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "search_code",
        "description": "Search code with ripgrep and return matching files, lines, and snippets.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "path": {"type": "string", "description": "Optional workspace-relative path."},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 100},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "read_file",
        "description": "Read a bounded line range from a file inside the workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "start_line": {"type": "integer", "minimum": 1},
                "end_line": {"type": "integer", "minimum": 1},
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "get_file_tree",
        "description": "Return a shallow directory tree for the configured workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Optional workspace-relative path."},
                "max_depth": {"type": "integer", "minimum": 1, "maximum": 6},
                "max_entries": {"type": "integer", "minimum": 1, "maximum": 300},
            },
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "run_tests",
        "description": "Run python -m pytest with an optional workspace-local target path.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Optional test file or directory."}
            },
            "additionalProperties": False,
        },
    },
]


def _get_output_text(response: Any) -> str:
    text = getattr(response, "output_text", None)
    if text:
        return text

    parts: list[str] = []
    for item in getattr(response, "output", []) or []:
        for content in getattr(item, "content", []) or []:
            value = getattr(content, "text", None)
            if value:
                parts.append(value)
    return "\n".join(parts).strip()


def _function_calls(response: Any) -> list[Any]:
    return [
        item
        for item in getattr(response, "output", []) or []
        if getattr(item, "type", None) == "function_call"
    ]


def _safe_preview(result: dict) -> str:
    preview = json.dumps(result, ensure_ascii=False)
    return preview[:500] + ("..." if len(preview) > 500 else "")


def _call_tool(name: str, arguments_json: str) -> tuple[dict, dict]:
    try:
        arguments = json.loads(arguments_json or "{}")
    except json.JSONDecodeError as exc:
        return {}, {"error": f"Invalid tool arguments JSON: {exc}"}

    tool = TOOL_REGISTRY.get(name)
    if not tool:
        return arguments, {"error": f"Unknown tool: {name}"}

    try:
        return arguments, tool(**arguments)
    except Exception as exc:
        return arguments, {"error": f"{type(exc).__name__}: {exc}"}


def ask_repo(question: str, max_tool_rounds: int) -> tuple[str, list[ToolCallRecord], str]:
    settings = load_settings()
    client = OpenAI()
    tool_trace: list[ToolCallRecord] = []

    response = client.responses.create(
        model=settings.openai_model,
        instructions=SYSTEM_PROMPT,
        input=[{"role": "user", "content": question}],
        tools=TOOL_SCHEMAS,
    )

    for _ in range(max_tool_rounds):
        calls = _function_calls(response)
        if not calls:
            break

        tool_outputs = []
        for call in calls:
            name = getattr(call, "name", "")
            call_id = getattr(call, "call_id", "")
            arguments, result = _call_tool(name, getattr(call, "arguments", "{}"))
            tool_trace.append(
                ToolCallRecord(name=name, arguments=arguments, result_preview=_safe_preview(result))
            )
            tool_outputs.append(
                {
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": json.dumps(result, ensure_ascii=False),
                }
            )

        response = client.responses.create(
            model=settings.openai_model,
            instructions=SYSTEM_PROMPT,
            previous_response_id=response.id,
            input=tool_outputs,
            tools=TOOL_SCHEMAS,
        )

    answer = _get_output_text(response)
    if not answer:
        answer = "I could not produce a final answer from the model response."

    return answer, tool_trace, settings.openai_model

