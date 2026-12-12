from __future__ import annotations

_MAX_ITEMS = 3
_MAX_SUMMARY_CHARS = 120


def _clean_text(text: str) -> str:
    return " ".join(text.split()).strip()


def _truncate_summary(summary: str) -> str:
    if len(summary) <= _MAX_SUMMARY_CHARS:
        return summary
    return summary[: _MAX_SUMMARY_CHARS - 1].rstrip() + "…"


def _build_snippet(item: dict[str, str]) -> str:
    title = _clean_text(item.get("title", ""))
    summary = _clean_text(item.get("summary", ""))

    if title and summary:
        return f"{title}: {_truncate_summary(summary)}"
    if title:
        return title
    return summary


def normalize_news_items(items: list[dict[str, str]]) -> list[str]:
    snippets: list[str] = []
    seen: set[str] = set()

    for item in items[:_MAX_ITEMS]:
        snippet = _build_snippet(item)
        if not snippet or snippet in seen:
            continue
        seen.add(snippet)
        snippets.append(snippet)

    return snippets
