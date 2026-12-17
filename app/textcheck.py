"""Checks that keep output faithful to the article."""
import re


def norm(s: str) -> str:
    s = (s or "").lower()
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    s = re.sub(r"[*_#>|\[\]()]", " ", s)
    s = re.sub(r"[^\w'$%\-\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def quote_found(quote: str, source: str) -> str:
    """'ok' if the quote is in the source, 'close' if most of it is, else 'missing'."""
    q, src = norm(quote), norm(source)
    if not q:
        return "missing"
    if q in src:
        return "ok"
    w = q.split()
    if len(w) < 4:
        return "missing"
    grams = [" ".join(w[i:i + 3]) for i in range(len(w) - 2)]
    hit = sum(g in src for g in grams) / len(grams)
    return "ok" if hit >= 0.85 else "close" if hit >= 0.5 else "missing"


def numbers(text: str) -> set:
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text or "")}


def unknown_numbers(text: str, source: str) -> set:
    """Numbers in text that never appear in the source (1-10 are allowed as ordinals/episode numbers)."""
    src = numbers(source)
    return {n for n in numbers(text) if n not in src and not (n.isdigit() and 0 < int(n) <= 10)}


def words(text: str) -> list:
    return (text or "").split()
