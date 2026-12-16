"""The agent loop.

A deliberately small, readable manual tool-use loop on the Claude Messages
API: send the conversation, run whatever tools Claude asks for, send the
results back, repeat until Claude answers. The loop keeps the full
conversation so follow-up questions ("now draft the email") work.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Callable

import anthropic

from .data import BookOfBusiness, load_book
from .prompts import SYSTEM_PROMPT
from .tools import TOOL_DEFINITIONS, run_tool

MODEL = os.environ.get("CSM_COPILOT_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("CSM_COPILOT_EFFORT", "high")  # low | medium | high | xhigh | max
MAX_TOOL_ROUNDS = 12

# Server-side refusal fallback: if the primary model declines a request, the
# API re-runs it on a suitable fallback model in the same call.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


@dataclass
class ToolCall:
    name: str
    input: dict[str, Any]
    is_error: bool


@dataclass
class TurnResult:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    stop_reason: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0


class CSMCopilot:
    provider = "claude"

    def __init__(
        self,
        client: Any | None = None,
        book: BookOfBusiness | None = None,
        model: str = MODEL,
        effort: str = EFFORT,
        on_tool_call: Callable[[str, dict], None] | None = None,
    ) -> None:
        self.client = client or anthropic.Anthropic()
        self.book = book or load_book()
        self.model = model
        self.effort = effort
        self.on_tool_call = on_tool_call
        self.messages: list[dict] = []

    def ask(self, question: str) -> TurnResult:
        self.messages.append({"role": "user", "content": question})
        result = TurnResult(text="")

        for _ in range(MAX_TOOL_ROUNDS):
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                system=SYSTEM_PROMPT,
                tools=TOOL_DEFINITIONS,
                messages=self.messages,
                thinking={"type": "adaptive"},
                output_config={"effort": self.effort},
                cache_control={"type": "ephemeral"},
                betas=[FALLBACK_BETA],
                fallbacks="default",
            )
            result.input_tokens += response.usage.input_tokens
            result.output_tokens += response.usage.output_tokens
            result.stop_reason = response.stop_reason

            # Keep the assistant turn exactly as returned (thinking blocks included).
            self.messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "refusal":
                result.text = "The model declined this request. Try rephrasing it."
                return result
            if response.stop_reason == "pause_turn":
                continue

            tool_uses = [b for b in response.content if b.type == "tool_use"]
            if response.stop_reason != "tool_use" or not tool_uses:
                result.text = "\n".join(b.text for b in response.content if b.type == "text").strip()
                if response.stop_reason == "max_tokens":
                    result.text += "\n\n_[Output hit the token limit and was cut off.]_"
                return result

            # Run every requested tool and return all results in one user turn.
            tool_results = []
            for block in tool_uses:
                if self.on_tool_call:
                    self.on_tool_call(block.name, block.input)
                content, is_error = run_tool(block.name, block.input, self.book)
                result.tool_calls.append(ToolCall(block.name, block.input, is_error))
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": content,
                    "is_error": is_error,
                })
            self.messages.append({"role": "user", "content": tool_results})

        result.text = "Stopped after too many tool rounds without a final answer."
        return result


PROVIDERS = ("claude", "gemini", "openai")

PROVIDER_KEYS = {
    "claude": ("ANTHROPIC_API_KEY",),
    "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    "openai": ("OPENAI_API_KEY",),
}


def default_provider() -> str:
    """CSM_COPILOT_PROVIDER wins; otherwise the first provider whose API key is set (Claude, Gemini, OpenAI)."""
    chosen = os.environ.get("CSM_COPILOT_PROVIDER", "").strip().lower()
    if chosen:
        return chosen
    for provider, keys in PROVIDER_KEYS.items():
        if any(os.environ.get(k) for k in keys):
            return provider
    return "claude"


# Answer depth. "fast" spends less time reasoning before each step; "thorough" is the
# full-effort setting used for the saved examples. Explicit kwargs still win.
DEPTH = {
    "fast": {"claude": {"effort": "low"}, "gemini": {"thinking_level": "low"}, "openai": {"effort": "low"}},
    "thorough": {"claude": {"effort": "high"}, "gemini": {"thinking_level": "high"}, "openai": {"effort": "medium"}},
}


def make_copilot(provider: str | None = None, depth: str | None = None, **kwargs: Any):
    """Build the agent for a provider: 'claude' (default), 'gemini' or 'openai'.

    depth: None keeps the environment/default settings; 'fast' or 'thorough' picks a preset.
    """
    provider = (provider or default_provider()).lower()
    if depth:
        kwargs = {**DEPTH[depth].get(provider, {}), **kwargs}
    if provider == "claude":
        return CSMCopilot(**kwargs)
    if provider == "gemini":
        from .gemini_agent import GeminiCopilot

        return GeminiCopilot(**kwargs)
    if provider == "openai":
        from .openai_agent import OpenAICopilot

        return OpenAICopilot(**kwargs)
    raise ValueError(f"Unknown provider '{provider}'. Choose one of: {', '.join(PROVIDERS)}")
