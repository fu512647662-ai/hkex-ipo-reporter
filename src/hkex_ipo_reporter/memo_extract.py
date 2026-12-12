from __future__ import annotations

import re

from .memo_models import CounterpartyEntry, MemoSummary

_SPLIT_RE = re.compile(r"[。！？!?；;、]\s*")
_PAGE_MARKER_RE = re.compile(r"^[–-]?\s*\d+\s*[–-]?$")
_SPACE_RE = re.compile(r"\s+")
_HEADING_MARKERS = {
    "概要",
    "業務",
    "財務資料",
    "風險因素",
    "行業概覽",
    "主要股東",
    "董事及高級管理層",
    "歷史、發展及公司架構",
}
_BOILERPLATE_MARKERS = (
    "本文件為草擬本",
    "閱讀本文件資料時",
    "本節內容僅為概要",
    "本概要旨在",
    "在決定[編纂]前",
)
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")

_POSITIVE_PHRASES = (
    "收入恢復增長",
    "恢復增長",
    "形成",
    "已形成",
    "產品矩陣",
    "平台",
    "領先",
    "優勢",
)
_NEGATIVE_PHRASES = (
    "仍錄得虧損",
    "淨虧損",
    "經營現金流持續為負",
    "現金流持續為負",
    "客戶集中度較高",
    "集中度較高",
    "虧損",
    "現金流為負",
)


def _normalize_text(text: str) -> str:
    return _SPACE_RE.sub(" ", text.strip())


def _looks_meaningful(clause: str) -> bool:
    cjk_count = len(_CJK_RE.findall(clause))
    if cjk_count == 0:
        return True
    if cjk_count < 6:
        return False
    if sum(1 for char in clause if char.isascii() and char.isalpha()) > 30:
        return False
    return True


def _first_clause(text: str, fallback: str) -> str:
    if not text.strip():
        return fallback
    for raw_line in text.splitlines():
        line = _normalize_text(raw_line)
        if not line or _PAGE_MARKER_RE.fullmatch(line):
            continue
        if line in _HEADING_MARKERS or any(marker in line for marker in _BOILERPLATE_MARKERS):
            continue
        for part in _SPLIT_RE.split(line):
            clause = part.strip()
            if not clause or _PAGE_MARKER_RE.fullmatch(clause):
                continue
            if clause in _HEADING_MARKERS or any(marker in clause for marker in _BOILERPLATE_MARKERS):
                continue
            if len(clause) < 8:
                continue
            if not _looks_meaningful(clause):
                continue
            return clause
    return fallback


def _find_phrases(text: str, phrases: tuple[str, ...]) -> list[str]:
    hits: list[str] = []
    for phrase in phrases:
        if phrase in text and phrase not in hits:
            hits.append(phrase)
    return hits


def _join_unique(values: list[str]) -> str:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            ordered.append(value)
    return "、".join(ordered)


def _judgment_from_texts(*texts: str) -> str:
    combined = " ".join(_normalize_text(text) for text in texts if text and text.strip())
    if not combined:
        return "整體判斷：未提供可用文本，暫無法下結論。"

    positive_hits = _find_phrases(combined, _POSITIVE_PHRASES)
    negative_hits = _find_phrases(combined, _NEGATIVE_PHRASES)

    if positive_hits and negative_hits:
        positive = _join_unique(positive_hits[:2])
        negative = _join_unique(negative_hits[:3])
        return f"整體判斷：可見{positive}等訊號，但仍受{negative}等因素約束，結論偏審慎。"
    if negative_hits:
        negative = _join_unique(negative_hits[:3])
        return f"整體判斷：文本主要反映{negative}等壓力，整體判斷偏保守。"
    if positive_hits:
        positive = _join_unique(positive_hits[:3])
        return f"整體判斷：可見{positive}等正面訊號，但仍建議結合上下文審視。"

    overview = _first_clause(combined, "")
    if not overview:
        return "整體判斷：未提供可用文本，暫無法下結論。"
    return f"整體判斷：文本可支持的明確結論有限，暫以中性判斷處理。"


def _build_note(label: str, text: str, fallback: str) -> str:
    clause = _first_clause(text, fallback)
    return f"{label}：{clause}"


def build_summary_block(
    overview_text: str,
    business_text: str,
    financial_text: str,
    risk_text: str,
) -> MemoSummary:
    overall_judgment = _judgment_from_texts(
        overview_text,
        business_text,
        financial_text,
        risk_text,
    )

    left_notes = [
        _build_note("概覽", overview_text, "概覽資訊待補充"),
        _build_note("業務", business_text, "業務模式待補充"),
    ]
    right_notes = [
        _build_note("財務", financial_text, "財務表述待補充"),
        _build_note("風險", risk_text, "風險表述待補充"),
    ]

    return MemoSummary(
        overall_judgment=overall_judgment,
        left_notes=left_notes,
        right_notes=right_notes,
    )


def build_counterparty_entries(
    names: list[str],
    values: list[str],
    comment: str,
) -> list[CounterpartyEntry]:
    normalized_comment = _normalize_text(comment)
    max_len = max(len(names), len(values))
    entries: list[CounterpartyEntry] = []

    for index in range(max_len):
        raw_name = names[index] if index < len(names) else ""
        raw_value = values[index] if index < len(values) else ""
        name = _normalize_text(raw_name) or "未披露"
        value = _normalize_text(raw_value) or "未披露"
        entries.append(CounterpartyEntry(name=name, value=value, comment=normalized_comment))

    return entries
