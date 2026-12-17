"""Claude calls that return validated JSON, by forcing a single tool call with a JSON schema."""
import json
import time
from .config import PROJECTS_DIR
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


def _tool_block(msg, tool_name):
    for block in msg.content:
        if block.type == "tool_use" and block.name == tool_name:
            return block
    return None


def _repair(out, schema):
    """Fix the common shape slips: a nested list or object sent as a JSON string."""
    if not isinstance(out, dict):
        return out
    props = schema.get("properties", {})
    for k, v in list(out.items()):
        want = props.get(k, {}).get("type")
        if isinstance(v, str) and want in ("array", "object"):
            try:
                out[k] = json.loads(v)
            except Exception:
                pass
    return out


def _problems(out, schema, msg):
    probs = []
    if msg.stop_reason == "max_tokens":
        probs.append("your answer was cut off because it was too long; keep every field but write more tightly")
    if not isinstance(out, dict):
        return probs + ["the tool input must be a JSON object"]
    props = schema.get("properties", {})
    for k in schema.get("required", []):
        if k not in out:
            probs.append(f"missing required field '{k}'")
        else:
            want = props.get(k, {}).get("type")
            if want == "array" and not isinstance(out[k], list):
                probs.append(f"'{k}' must be a JSON array, not {type(out[k]).__name__}")
            elif want == "array" and not out[k] and k in ("scenes", "panels", "key_points"):
                probs.append(f"'{k}' must not be empty")
            elif want == "object" and not isinstance(out[k], dict):
                probs.append(f"'{k}' must be a JSON object, not {type(out[k]).__name__}")
    return probs


def _debug(tool_name, msg):
    try:
        d = PROJECTS_DIR / "_debug"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{tool_name}-{int(time.time())}.json").write_text(
            json.dumps({"stop_reason": msg.stop_reason, "content": [b.model_dump() for b in msg.content]}, indent=1),
            encoding="utf-8")
    except Exception:
        pass


def call_json(system: str, user: str, tool_name: str, schema: dict, max_tokens: int = 16000, retries: int = 2) -> dict:
    """Ask Claude for one structured result. Returns the tool input dict, checked against the schema's
    required top-level fields. If Claude answers in text, sends a broken shape, or runs out of room,
    it is told what was wrong and asked to submit again."""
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
            for fix in range(2):
                block = _tool_block(msg, tool_name)
                if block is not None:
                    out = _repair(block.input, schema)
                    probs = _problems(out, schema, msg)
                    if not probs:
                        return out
                    reply = [{"type": "tool_result", "tool_use_id": block.id, "is_error": True,
                              "content": "Not accepted: " + "; ".join(probs) +
                                         f". Call {tool_name} again with the complete result."}]
                else:
                    probs = ["no tool call"] + (["answer cut off"] if msg.stop_reason == "max_tokens" else [])
                    reply = f"Please submit the complete result now by calling the {tool_name} tool."
                _debug(tool_name, msg)
                last = RuntimeError(f"Claude's {tool_name.replace('submit_', '')} was incomplete ({'; '.join(probs)}).")
                if msg.stop_reason == "max_tokens" and block is None:
                    break  # a cut-off text answer can't be continued usefully; start over with more room
                messages = messages + [{"role": "assistant", "content": msg.content}, {"role": "user", "content": reply}]
                msg = _request(system, messages, tool_name, schema, max_tokens, False)
            max_tokens = min(int(max_tokens * 1.5), 64000)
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
