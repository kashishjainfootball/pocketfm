"""Validate a Sherpa Academy URL and fetch the article text."""
import re
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup

ARTICLE_PATH = re.compile(r"^/academy/[a-z0-9-]+/[a-z0-9-]+/?$")


class NotSherpaArticle(ValueError):
    pass


def validate_url(url: str) -> str:
    """Return the normalised URL, or raise NotSherpaArticle with a reason a person can act on."""
    url = (url or "").strip()
    if not url:
        raise NotSherpaArticle("Paste a Sherpa Academy article link.")
    if url.startswith("/academy/"):
        url = "https://sherpa.pocketfm.com" + url
    if not re.match(r"^https?://", url):
        url = "https://" + url
    u = urlparse(url)
    if u.hostname not in ("sherpa.pocketfm.com", "www.sherpa.pocketfm.com"):
        raise NotSherpaArticle("That link isn't from sherpa.pocketfm.com. Use a Sherpa Academy article link.")
    path = u.path.rstrip("/") or "/"
    if path in ("/academy", "/"):
        raise NotSherpaArticle("That's the Academy home page. Open one article and paste its link.")
    if not ARTICLE_PATH.match(path + ("/" if not path.endswith("/") else "")) and not ARTICLE_PATH.match(path):
        raise NotSherpaArticle("That isn't a Sherpa Academy article link. Article links look like "
                               "sherpa.pocketfm.com/academy/<section>/<article>.")
    return f"https://sherpa.pocketfm.com{path}"


def fetch_article(url: str) -> dict:
    url = validate_url(url)
    try:
        r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 (Sherpa explainer agent)"})
    except requests.RequestException as e:
        raise RuntimeError(f"Couldn't reach the article ({e.__class__.__name__}). Check your internet connection.")
    if r.status_code == 404:
        raise NotSherpaArticle("That Sherpa Academy page doesn't exist (404). Check the link.")
    if r.status_code >= 400:
        raise RuntimeError(f"The article page returned an error ({r.status_code}).")
    soup = BeautifulSoup(r.text, "html.parser")
    art = soup.find("article")
    if art is None:
        raise NotSherpaArticle("That page has no article on it. Use a Sherpa Academy article link.")
    for t in art.find_all(["script", "style", "nav", "button", "svg", "form"]):
        t.decompose()
    for t in art.find_all(attrs={"role": ["status", "group"]}):
        t.decompose()
    for t in art.find_all("p"):
        if t.decomposed:
            continue
        txt = t.get_text(" ", strip=True)
        if re.search(r"\bmin read\b", txt):
            t.decompose()
        elif txt in ("Up next", "Was this article helpful?") and t.parent is not None:
            t.parent.decompose()
    title_el = art.find("h1") or soup.find("h1")
    title = title_el.get_text(" ", strip=True) if title_el else (soup.title.get_text(strip=True) if soup.title else url)
    title = re.sub(r"\s*[–|-]\s*Pocket FM\s*$", "", title)
    blocks = []
    for el in art.find_all(["h1", "h2", "h3", "h4", "p", "li", "blockquote"]):
        if el.find_parent(["li"]) and el.name != "li":
            continue
        txt = el.get_text(" ", strip=True)
        if not txt or txt in ("Share", "Was this article helpful?", "Up next", "In this article"):
            continue
        if el.name in ("h2", "h3", "h4"):
            blocks.append(f"\n## {txt}")
        elif el.name == "li":
            blocks.append(f"- {txt}")
        else:
            blocks.append(txt)
    text = "\n".join(blocks).strip()
    # drop the "Up next" tail if present
    text = re.split(r"\n(?:## )?Up next\b", text)[0].strip()
    if len(text.split()) < 120:
        raise NotSherpaArticle("Couldn't find enough article text on that page. Check that it's a Sherpa Academy article.")
    return {"url": url, "title": title, "text": text, "words": len(text.split())}
