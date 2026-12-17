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


_FORCE_OK = True  # some models reject a forced tool_choice; we then ask for the tool in words instead


def _request(system, messages, tool_name, schema, max_tokens, force):
    kw = dict(model=CLAUDE_MODEL, max_tokens=max_tokens, system=system, messages=messages,
              tools=[{"name": tool_name, "description": f"Submit the {tool_name.replace('submit_', '')}.",
                      "input_schema": schema}])
    if force:
        kw["tool_choice"] = {"type": "tool", "name": tool_name}
    else:
        kw["system"] = system + (f"\n\nReturn your answer ONLY by calling the {tool_name} tool exactly once, "
                                 "with every required field. Do not reply in plain text.")
    with client().messages.stream(**kw) as stream:
        return stream.get_final_message()


def _tool_input(msg, tool_name):
    for block in msg.content:
        if block.type == "tool_use" and block.name == tool_name:
            return block.input
    return None


def call_json(system: str, user: str, tool_name: str, schema: dict, max_tokens: int = 16000, retries: int = 2) -> dict:
    """Ask Claude for one structured result. Returns the tool input dict."""
    global _FORCE_OK
    last = None
    for attempt in range(retries + 1):
        messages = [{"role": "user", "content": user}]
        try:
            try:
                msg = _request(system, messages, tool_name, schema, max_tokens, _FORCE_OK)
            except Exception as e:
                if _FORCE_OK and "tool_choice" in str(e):
                    _FORCE_OK = False
                    msg = _request(system, messages, tool_name, schema, max_tokens, False)
                else:
                    raise
            out = _tool_input(msg, tool_name)
            if out is None and msg.stop_reason != "max_tokens":
                # Claude answered in text: ask once more, in the same conversation, for the tool call.
                messages += [{"role": "assistant", "content": msg.content},
                             {"role": "user", "content": f"Please submit that now by calling the {tool_name} tool."}]
                out = _tool_input(_request(system, messages, tool_name, schema, max_tokens, False), tool_name)
            if out is not None:
                return out
            last = RuntimeError("Claude didn't return a result" +
                                (" (it ran out of room; try a shorter article)." if msg.stop_reason == "max_tokens" else "."))
        except Exception as e:  # network blips, overloads
            last = e
            name = e.__class__.__name__
            if "Authentication" in name:
                raise RuntimeError("Your Anthropic API key was rejected. Check ANTHROPIC_API_KEY in .env.")
            if "NotFound" in name:
                raise RuntimeError(f"Model '{CLAUDE_MODEL}' wasn't found. Set CLAUDE_MODEL in .env to a model your key can use.")
            if "BadRequest" in name:
                break  # retrying the same request won't help
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Claude call failed: {last}")
