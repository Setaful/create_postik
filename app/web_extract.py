import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from app.config import settings

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; NTETomatoEditor/1.0)"}

def extract_url_text(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return ""
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "html" not in content_type:
            return f"Ссылка: {url}\nСтраница не вернула HTML-текст ({content_type})."
        soup = BeautifulSoup(response.text, "html.parser")
        for node in soup(["script", "style", "nav", "footer", "header", "noscript", "svg"]):
            node.decompose()
        title = soup.title.get_text(" ", strip=True) if soup.title else ""
        main = soup.find("article") or soup.find("main") or soup.body or soup
        text = " ".join(main.stripped_strings)
        text = " ".join(text.split())
        return f"URL: {url}\nЗаголовок: {title}\nТекст страницы:\n{text[:settings.max_source_chars]}"
    except Exception as exc:
        return f"Ссылка: {url}\nНе удалось прочитать страницу автоматически ({type(exc).__name__}). Если текст важен, пришли его отдельно."
