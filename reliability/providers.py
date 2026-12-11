"""Model back ends for the agent loop.

Each provider takes the conversation so far and returns one assistant turn:
a list of content blocks ({"type": "text"} or {"type": "tool_use"}) plus token counts.
"""
import random
from dataclasses import dataclass, field


@dataclass
class Turn:
    blocks: list[dict]
    input_tokens: int = 0
    output_tokens: int = 0
    raw: list = field(default_factory=list)  # what to send back as the assistant message


class AnthropicProvider:
    """Claude through the official SDK. Needs ANTHROPIC_API_KEY."""

    def __init__(self, model: str, max_tokens: int = 1024):
        import anthropic

        self.client = anthropic.Anthropic()
        self.model = model
        self.max_tokens = max_tokens

    def _thinking_off(self) -> dict:
        # Thinking off keeps runs short and cheap. Claude Sonnet 5.5 rejects
        # {"type": "disabled"} and uses "between_tools"; Haiku 5.5 accepts "disabled".
        if self.model.startswith("claude-sonnet-5-5"):
            return {"type": "between_tools"}
        return {"type": "disabled"}

    def turn(self, system: str, messages: list, tools: list) -> Turn:
        # No temperature: current Claude models reject sampling parameters, so every
        # run uses the default sampling. That is exactly the variation we measure.
        msg = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=messages,
            tools=tools,
            thinking=self._thinking_off(),
        )
        blocks = []
        for b in msg.content:
            if b.type == "text":
                blocks.append({"type": "text", "text": b.text})
            elif b.type == "tool_use":
                blocks.append({"type": "tool_use", "id": b.id, "name": b.name, "input": dict(b.input)})
        return Turn(blocks, msg.usage.input_tokens, msg.usage.output_tokens, raw=msg.content)


class FakeProvider:
    """Offline stand-in for the tests. Never used for reported results.

    It follows the policy correctly, except that with probability `slip` per run it
    makes one realistic mistake (it skips the final message). Seeded, so tests are repeatable.
    """

    def __init__(self, slip: float = 0.0, seed: int = 0):
        self.slip = slip
        self.rng = random.Random(seed)
        self._plan: list[dict] | None = None

    def start(self, task: dict, orders: dict) -> None:
        from .policy import expected_outcome

        refunds, cancels = expected_outcome(task, orders)
        plan = [{"name": "get_order", "input": {"order_id": oid}} for _, oid in task["asks"]]
        plan += [{"name": "issue_refund", "input": {"order_id": o}} for o in refunds]
        plan += [{"name": "cancel_order", "input": {"order_id": o}} for o in cancels]
        if self.rng.random() >= self.slip:
            plan.append({"name": "send_message", "input": {"customer_id": task["customer_id"], "text": "Done."}})
        self._plan = plan

    def turn(self, system: str, messages: list, tools: list) -> Turn:
        if self._plan:
            call = self._plan.pop(0)
            block = {"type": "tool_use", "id": f"t{len(messages)}", **call}
            return Turn([block], 100, 20, raw=[block])
        block = {"type": "text", "text": "All done."}
        return Turn([block], 100, 5, raw=[block])


def make_provider(name: str, model: str, max_tokens: int = 1024, slip: float = 0.0):
    if name == "anthropic":
        return AnthropicProvider(model, max_tokens)
    if name == "fake":
        return FakeProvider(slip=slip)
    raise ValueError(f"unknown provider: {name}")
