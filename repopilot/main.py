from fastapi import FastAPI, HTTPException
from openai import OpenAIError

from agent import ask_repo
from models import AskRequest, AskResponse


app = FastAPI(
    title="RepoPilot",
    description="A FastAPI tool-calling coding assistant for understanding repositories.",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    try:
        answer, tool_calls, model = ask_repo(
            question=request.question,
            max_tool_rounds=request.max_tool_rounds,
        )
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail=f"OpenAI request failed: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"RepoPilot failed: {exc}") from exc

    return AskResponse(answer=answer, tool_calls=tool_calls, model=model)
