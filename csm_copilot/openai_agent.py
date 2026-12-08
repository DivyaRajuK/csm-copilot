"""The same agent, running on OpenAI (the models behind ChatGPT).

Same tools, same system prompt, same health model; only the model API
changes. This is a manual function-calling loop on the OpenAI Responses API
(GPT-6.2 models only support tool calling there):
send the conversation, run the functions the model asks for, send the
results back, repeat until the model answers.

OpenAI-specific details handled here:
  * The system prompt goes in a `developer` message at the start of the
    input, which keeps it cacheable (GPT-6.2 appends top-level
    `instructions` after the input).
  * Every output item (reasoning, function calls, messages) is appended back
    unchanged, so the model keeps its reasoning across tool calls.
  * Each result goes back as a `function_call_output` matched by `call_id`.
  * No temperature/top_p: GPT-6.2 models reject them.
"""

from __future__ import annotations

import json
import os
from typing import Any, Callable

from .agent import MAX_TOOL_ROUNDS, ToolCall, TurnResult
from .data import BookOfBusiness, load_book
from .prompts import SYSTEM_PROMPT
from .tools import TOOL_DEFINITIONS, run_tool

OPENAI_MODEL = os.environ.get("CSM_COPILOT_OPENAI_MODEL", "gpt-6.2-sol")
OPENAI_EFFORT = os.environ.get("CSM_COPILOT_OPENAI_EFFORT", "medium")  # low | medium | high


def _function_tools() -> list[dict]:
    """Reuse the Claude-format tool schemas in the Responses API's flat shape."""
    return [
        {
            "type": "function",
            "name": t["name"],
            "description": t["description"],
            "parameters": t["input_schema"],
            # Optional arguments exist, so strict mode (every property required) is off.
            "strict": False,
        }
        for t in TOOL_DEFINITIONS
    ]


class OpenAICopilot:
    provider = "openai"

    def __init__(
        self,
        client: Any | None = None,
        book: BookOfBusiness | None = None,
        model: str = OPENAI_MODEL,
        effort: str = OPENAI_EFFORT,
        on_tool_call: Callable[[str, dict], None] | None = None,
    ) -> None:
        if client is None:
            from openai import OpenAI  # imported here so other installs don't need it

            client = OpenAI()  # reads OPENAI_API_KEY
        self.client = client
        self.book = book or load_book()
        self.model = model
        self.effort = effort
        self.on_tool_call = on_tool_call
        self.tools = _function_tools()
        self.input: list = [{"role": "developer", "content": SYSTEM_PROMPT}]

    def ask(self, question: str) -> TurnResult:
        self.input.append({"role": "user", "content": question})
        result = TurnResult(text="")

        for _ in range(MAX_TOOL_ROUNDS):
            response = self.client.responses.create(
                model=self.model,
                input=self.input,
                tools=self.tools,
                reasoning={"effort": self.effort},
                max_output_tokens=16000,
            )
            if response.usage:
                result.input_tokens += response.usage.input_tokens
                result.output_tokens += response.usage.output_tokens
            result.stop_reason = response.status

            # Keep every output item exactly as returned (reasoning included).
            self.input += response.output

            calls = [item for item in response.output if item.type == "function_call"]
            if not calls:
                result.text = (response.output_text or "").strip()
                refusals = [
                    c.refusal for item in response.output if item.type == "message"
                    for c in item.content if getattr(c, "type", None) == "refusal"
                ]
                if refusals and not result.text:
                    result.text = "The model declined this request. Try rephrasing it."
                if response.status == "incomplete":
                    reason = getattr(response.incomplete_details, "reason", "unknown")
                    result.text += f"\n\n_[Response incomplete: {reason}.]_"
                return result

            for call in calls:
                try:
                    args = json.loads(call.arguments or "{}")
                except json.JSONDecodeError:
                    args = None
                if not isinstance(args, dict):
                    content, is_error = json.dumps({"error": "Arguments were not valid JSON. Try the call again."}), True
                    args = {}
                else:
                    if self.on_tool_call:
                        self.on_tool_call(call.name, args)
                    content, is_error = run_tool(call.name, args, self.book)
                result.tool_calls.append(ToolCall(call.name, args, is_error))
                self.input.append({"type": "function_call_output", "call_id": call.call_id, "output": content})

        result.text = "Stopped after too many tool rounds without a final answer."
        return result
