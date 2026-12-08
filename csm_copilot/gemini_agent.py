"""The same agent, running on Google Gemini.

Same tools, same system prompt, same health model; only the model API
changes. This is the manual function-calling loop for the google-genai SDK:
send the conversation, run the functions Gemini asks for, send the results
back, repeat until Gemini answers.

Gemini-specific details handled here:
  * The model's turn is appended back exactly as returned, so the thought
    signatures attached to function calls are preserved (Gemini rejects
    the next request without them).
  * All function results for one turn go back in a single user turn, in the
    order the calls were made.
  * Temperature is left at the default; Google advises against lowering it
    for its thinking models.
"""

from __future__ import annotations

import json
import os
from typing import Any, Callable

from .agent import MAX_TOOL_ROUNDS, ToolCall, TurnResult
from .data import BookOfBusiness, load_book
from .prompts import SYSTEM_PROMPT
from .tools import TOOL_DEFINITIONS, run_tool

GEMINI_MODEL = os.environ.get("CSM_COPILOT_GEMINI_MODEL", "gemini-3.8-flash")
GEMINI_THINKING = os.environ.get("CSM_COPILOT_GEMINI_THINKING", "high")  # minimal | low | medium | high

BLOCKED_FINISH = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION"}


def _function_declarations(types: Any) -> list:
    """Reuse the Claude-format tool schemas: Gemini accepts plain JSON Schema."""
    return [
        types.FunctionDeclaration(
            name=t["name"],
            description=t["description"],
            parameters_json_schema=t["input_schema"],
        )
        for t in TOOL_DEFINITIONS
    ]


class GeminiCopilot:
    provider = "gemini"

    def __init__(
        self,
        client: Any | None = None,
        book: BookOfBusiness | None = None,
        model: str = GEMINI_MODEL,
        thinking_level: str = GEMINI_THINKING,
        on_tool_call: Callable[[str, dict], None] | None = None,
    ) -> None:
        from google import genai  # imported here so Claude-only installs don't need it
        from google.genai import types

        self.types = types
        self.client = client or genai.Client()  # reads GEMINI_API_KEY or GOOGLE_API_KEY
        self.book = book or load_book()
        self.model = model
        self.on_tool_call = on_tool_call
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[types.Tool(function_declarations=_function_declarations(types))],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            thinking_config=types.ThinkingConfig(thinking_level=thinking_level),
            max_output_tokens=16000,
        )
        self.contents: list = []

    def ask(self, question: str) -> TurnResult:
        types = self.types
        self.contents.append(types.Content(role="user", parts=[types.Part(text=question)]))
        result = TurnResult(text="")

        for _ in range(MAX_TOOL_ROUNDS):
            response = self.client.models.generate_content(model=self.model, contents=self.contents, config=self.config)
            usage = response.usage_metadata
            if usage:
                result.input_tokens += usage.prompt_token_count or 0
                result.output_tokens += (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)

            if not response.candidates:
                result.stop_reason = "blocked"
                result.text = "Gemini returned no answer for this request (it may have been blocked). Try rephrasing it."
                return result

            candidate = response.candidates[0]
            finish = getattr(candidate.finish_reason, "name", str(candidate.finish_reason))
            result.stop_reason = finish
            if candidate.content is not None:
                # Keep the model turn exactly as returned (thought signatures included).
                self.contents.append(candidate.content)

            if finish in BLOCKED_FINISH:
                result.text = "Gemini declined this request. Try rephrasing it."
                return result

            calls = response.function_calls or []
            if not calls:
                result.text = (response.text or "").strip()
                if finish == "MAX_TOKENS":
                    result.text += "\n\n_[Output hit the token limit and was cut off.]_"
                return result

            parts = []
            for call in calls:
                args = dict(call.args or {})
                if self.on_tool_call:
                    self.on_tool_call(call.name, args)
                content, is_error = run_tool(call.name, args, self.book)
                result.tool_calls.append(ToolCall(call.name, args, is_error))
                payload = json.loads(content)
                parts.append(types.Part.from_function_response(
                    name=call.name,
                    response={"error": payload["error"]} if is_error else {"result": payload},
                    id=call.id,
                ))
            self.contents.append(types.Content(role="user", parts=parts))

        result.text = "Stopped after too many tool rounds without a final answer."
        return result
