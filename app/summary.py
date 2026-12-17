"""Step 1: summary (core idea, key points, examples), under 500 words, faithful to the article."""
from .llm import call_json, FIDELITY
from .textcheck import quote_found, unknown_numbers

SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "core_idea": {"type": "string", "description": "1-3 sentences: the article's main idea"},
        "key_points": {"type": "array", "items": {"type": "object", "properties": {
            "point": {"type": "string"}, "evidence": {"type": "string", "description": "6-25 words copied exactly from the article"}},
            "required": ["point", "evidence"]}},
        "examples": {"type": "array", "items": {"type": "object", "properties": {
            "example": {"type": "string"}, "evidence": {"type": "string"}}, "required": ["example", "evidence"]}},
        "flags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["title", "core_idea", "key_points", "examples", "flags"],
}

SYSTEM = f"""You summarise articles from Pocket FM's Sherpa Academy, a guide for audio-series writers.
{FIDELITY}
- Ignore navigation, menus and links to other articles.
- Keep the article's own terms, numbers and level of certainty.
- Examples must be ones the article actually gives. If it has few or none, return fewer or none.
- Every key point and example carries "evidence": a 6-25 word quote copied character for character from the article.
- core_idea + key points + examples together stay under 450 words. Aim for 3-7 key points and 2-6 examples."""


def generate(article: dict) -> dict:
    out = call_json(SYSTEM, f"Article title: {article['title']}\nURL: {article['url']}\n\n<article>\n{article['text']}\n</article>",
                    "submit_summary", SCHEMA, max_tokens=4000)
    return check(out, article)


def check(s: dict, article: dict) -> dict:
    flags = list(s.get("flags", []))
    for kind, items, key in (("Key point", s["key_points"], "point"), ("Example", s["examples"], "example")):
        for i, it in enumerate(items, 1):
            st = quote_found(it.get("evidence", ""), article["text"])
            it["evidence_check"] = st
            if st != "ok":
                flags.append(f"{kind} {i}: its supporting quote wasn't found word for word in the article ({st}).")
            bad = unknown_numbers(it[key], article["text"])
            if bad:
                flags.append(f"{kind} {i}: number(s) {', '.join(sorted(bad))} don't appear in the article.")
    wc = len((s["core_idea"] + " " + " ".join(p["point"] for p in s["key_points"]) + " " + " ".join(e["example"] for e in s["examples"])).split())
    s["word_count"] = wc
    if wc > 500:
        flags.append(f"The summary is {wc} words, over the 500-word limit.")
    s["flags"] = flags
    return s
