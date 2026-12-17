"""Claude calls that return validated JSON, by forcing a single tool call with a JSON schema."""
import time
from .config import ANTHROPIC_API_KEY, CLAUDE_MODEL, RULEBOOKS

_client = None


def client():
    global _client
    if _client is None:
        if not ANTHROPIC_API_KEY:
            raise RuntimeError("ANTHROPIC_API_KEY is not set. Add it to the .env file in the app folder and restart.")
        import anthropic
        _client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    return _client


def rulebook(name: str) -> str:
    return (RULEBOOKS / f"{name}-rulebook.md").read_text(encoding="utf-8")


FIDELITY = ("Fidelity rules override everything else: use only facts, numbers, names, quotes and examples that "
            "appear in the source article. Do not invent anything. Flag anything you are unsure about, or anything "
            "you simplified, merged or reordered.")


def call_json(system: str, user: str, tool_name: str, schema: dict, max_tokens: int = 16000, retries: int = 2) -> dict:
    """Ask Claude for one structured result. Returns the tool input dict."""
    last = None
    for attempt in range(retries + 1):
        try:
            with client().messages.stream(
                model=CLAUDE_MODEL,
                max_tokens=max_tokens,
                system=system,
                tools=[{"name": tool_name, "description": f"Submit the {tool_name.replace('submit_', '')}.", "input_schema": schema}],
                tool_choice={"type": "tool", "name": tool_name},
                messages=[{"role": "user", "content": user}],
            ) as stream:
                msg = stream.get_final_message()
            for block in msg.content:
                if block.type == "tool_use" and block.name == tool_name:
                    return block.input
            last = RuntimeError("Claude didn't return a result.")
        except Exception as e:  # network blips, overloads
            last = e
            name = e.__class__.__name__
            if "Authentication" in name:
                raise RuntimeError("Your Anthropic API key was rejected. Check ANTHROPIC_API_KEY in .env.")
            if "NotFound" in name:
                raise RuntimeError(f"Model '{CLAUDE_MODEL}' wasn't found. Set CLAUDE_MODEL in .env to a model your key can use.")
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Claude call failed: {last}")
