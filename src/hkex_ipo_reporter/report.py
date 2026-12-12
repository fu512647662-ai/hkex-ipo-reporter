from __future__ import annotations

import re

from .memo_financials import build_financial_panels
from .models import FilingRecord


SECTION_ORDER = (
    "概要",
    "業務",
    "行業概覽",
    "財務資料",
    "主要股東",
    "風險因素",
    "歷史、發展及公司架構",
    "董事及高級管理層",
)
PAGE_MARKER_PATTERN = re.compile(r"^[–-]?\s*\d+\s*[–-]?$")
SENTENCE_SPLIT_PATTERN = re.compile(r"(?<=[。！？；])")
WHITESPACE_PATTERN = re.compile(r"\s+")
BOILERPLATE_MARKERS = (
    "本文件為草擬本",
    "本文件並不完整",
    "本概覽僅為摘要",
)
COMMON_PUNCTUATION = set("，。！？；：、（）()《》「」【】%/- ")
INDUSTRY_SUBJECT_RE = re.compile(r"([\u4e00-\u9fffA-Za-z0-9（）()、]+?(?:市場|行業))")


def _clean_text(text: str) -> str:
    cleaned_lines: list[str] = []
    for raw_line in text.replace("\r", "\n").split("\n"):
        line = WHITESPACE_PATTERN.sub(" ", raw_line).strip()
        if not line:
            continue
        if PAGE_MARKER_PATTERN.fullmatch(line):
            continue
        if any(marker in line for marker in BOILERPLATE_MARKERS):
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def _split_sentences(text: str) -> list[str]:
    normalized = _clean_text(text)
    if not normalized:
        return []
    fragments = SENTENCE_SPLIT_PATTERN.split(normalized.replace("\n", " "))
    sentences: list[str] = []
    seen: set[str] = set()
    for fragment in fragments:
        sentence = fragment.strip(" \t-•")
        if len(sentence) < 8:
            continue
        if sentence not in seen:
            sentences.append(sentence)
            seen.add(sentence)
    return sentences


def _first_matching_chapter(chapter_texts: dict[str, str], *labels: str) -> tuple[str, str]:
    for label in labels:
        text = chapter_texts.get(label, "")
        if text.strip():
            return label, text
    return labels[0], ""


def _looks_garbled(sentence: str) -> bool:
    cjk_count = sum(1 for char in sentence if "\u4e00" <= char <= "\u9fff")
    unusual_count = sum(
        1
        for char in sentence
        if not char.isascii() and not ("\u4e00" <= char <= "\u9fff") and char not in COMMON_PUNCTUATION
    )
    return unusual_count >= 3 and cjk_count < max(8, unusual_count * 2)


def _pick_summary_sentence(
    chapter_texts: dict[str, str],
    *labels: str,
    keywords: tuple[str, ...] = (),
    forbidden_keywords: tuple[str, ...] = (),
    preferred_keywords: tuple[str, ...] = (),
    max_digits: int = 6,
) -> str:
    _, text = _first_matching_chapter(chapter_texts, *labels)
    best_sentence = ""
    best_score = -1
    for sentence in _split_sentences(text):
        if _looks_garbled(sentence):
            continue
        if forbidden_keywords and any(keyword in sentence for keyword in forbidden_keywords):
            continue
        if sum(1 for char in sentence if char.isdigit()) > max_digits:
            continue
        score = (
            sum(3 for keyword in preferred_keywords if keyword in sentence)
            + sum(2 for keyword in keywords if keyword in sentence)
            + min(len(sentence), 60) // 20
        )
        if score > best_score:
            best_sentence = sentence
            best_score = score
    return best_sentence


def _sentence_tail(sentence: str) -> str:
    return sentence.rstrip("。！？；")


def _industry_subject(sentence: str) -> str:
    match = INDUSTRY_SUBJECT_RE.search(sentence)
    if match:
        return match.group(1)
    return "相關行業"


def _industry_trends(sentence: str) -> list[str]:
    keywords = ("需求", "增長", "擴大", "競爭", "國產替代", "滲透率", "整合", "集中")
    return [
        clause.strip()
        for clause in re.split(r"[，,]", _sentence_tail(sentence))
        if any(keyword in clause for keyword in keywords)
    ]


def _build_industry_summary(chapter_texts: dict[str, str]) -> str:
    sentence = _pick_summary_sentence(
        chapter_texts,
        "行業概覽",
        "財務資料",
        "概要",
        keywords=("市場", "行業", "需求", "增長", "競爭", "滲透率"),
        forbidden_keywords=("本公司", "董事", "股東", "下表", "人民幣", "2023年", "2024年", "2025年"),
        preferred_keywords=("市場", "行業", "競爭", "需求"),
    )
    if not sentence:
        return "未能生成行業概述。"

    subject = _industry_subject(sentence)
    trends = _industry_trends(sentence)
    if trends:
        return f"公司所處行業為{subject}，{ '，'.join(trends) }。"
    return f"公司所處行業為{subject}，{_sentence_tail(sentence)}。"


def _extract_company_position_phrase(sentence: str) -> str:
    match = re.search(r"(?:本公司|公司|我們)是一家([^，。；]+)", sentence)
    if match:
        return match.group(1).strip()
    match = re.search(r"(?:本公司|公司|我們)為([^，。；]+)", sentence)
    if match:
        return match.group(1).strip()
    return _sentence_tail(sentence)


def _extract_business_model_tail(chapter_texts: dict[str, str]) -> str:
    sentence = _pick_summary_sentence(
        chapter_texts,
        "業務",
        "概要",
        keywords=("主要", "提供", "變現", "模式", "服務", "產品"),
        forbidden_keywords=("客戶及供應商", "主要客戶", "主要供應商"),
    )
    if not sentence:
        return ""
    for marker in ("主要通過", "主要向", "以"):
        if marker in sentence:
            tail = sentence.split(marker, 1)[1].rstrip("。！？；")
            return f"{marker}{tail}"
    return ""


def _build_company_position_summary(chapter_texts: dict[str, str]) -> str:
    sentence = _pick_summary_sentence(
        chapter_texts,
        "概要",
        "業務",
        keywords=("是一家", "領先", "龍頭", "主要", "提供", "集團"),
        forbidden_keywords=(
            "客戶及供應商",
            "主要客戶",
            "主要供應商",
            "我們的供應商",
            "毛利率",
            "股息",
            "截至最後實際可行日期",
            "下表",
            "人民幣",
            "品牌如下",
        ),
        preferred_keywords=("是一家", "酒店集團", "供應商", "集團"),
        max_digits=4,
    )
    if not sentence:
        return "未能生成公司定位與地位概述。"

    position = _extract_company_position_phrase(sentence)
    tail = _extract_business_model_tail(chapter_texts)
    if tail and tail not in position:
        return f"公司目前定位為{position}，{tail}。"
    return f"公司目前定位為{position}。"


def _render_table(columns: list[str], rows: list[tuple[str, list[str]]]) -> list[str]:
    header = "| " + " | ".join(columns) + " |"
    divider = "| " + " | ".join("---" for _ in columns) + " |"
    rendered = [header, divider]
    for label, values in rows:
        rendered.append("| " + " | ".join([label, *values]) + " |")
    return rendered


def _filtered_panel_rows(title: str, rows: list[tuple[str, list[str]]]) -> list[tuple[str, list[str]]]:
    if title != "分業務收入與毛利":
        return rows

    filtered: list[tuple[str, list[str]]] = []
    forbidden = ("我們", "下表", "截至", "於往績", "董事", "客戶", "供應商", "管理基礎設施")
    for label, values in rows:
        if not any(values):
            continue
        if len(label) > 18:
            continue
        if any(token in label for token in forbidden):
            continue
        if sum(1 for char in label if char.isdigit()) > 0:
            continue
        filtered.append((label, values))
    return filtered


def _render_financial_panels(chapter_texts: dict[str, str], extracted_text: str) -> list[str]:
    _, financial_text = _first_matching_chapter(chapter_texts, "財務資料")
    _, segment_text = _first_matching_chapter(chapter_texts, "業務", "概要")
    panels = build_financial_panels(financial_text or extracted_text, segment_text)

    lines = ["## 核心財務整理", ""]
    for panel in panels:
        lines.append(f"### {panel.title}")
        lines.append("")
        lines.extend(_render_table(panel.columns, _filtered_panel_rows(panel.title, panel.rows)))
        lines.append("")
    return lines


def build_report_markdown(
    record: FilingRecord,
    extracted_text: str,
    chapter_texts: dict[str, str] | None = None,
) -> str:
    chapter_texts = chapter_texts or {}
    company_name = record.company_name or record.title
    chapter_hints = [label for label in SECTION_ORDER if chapter_texts.get(label, "").strip()]
    extra_hints = [
        label for label, text in chapter_texts.items()
        if label not in chapter_hints and text.strip()
    ]

    lines = [
        f"# {company_name}",
        "",
        "## 遞表信息",
        "",
        f"- 遞表日期：{record.filing_date}",
        f"- 文件類型：{record.title}",
        f"- 市場：{record.market or '未知'}",
        f"- 多檔案頁：{record.detail_url}",
        f"- PDF：{record.pdf_url or '未提供'}",
        "",
        "## 行業概述",
        "",
        _build_industry_summary(chapter_texts),
        "",
        "## 公司定位與地位",
        "",
        _build_company_position_summary(chapter_texts),
        "",
        *_render_financial_panels(chapter_texts, extracted_text),
        "## 來源章節",
        "",
    ]

    if chapter_hints or extra_hints:
        lines.extend(f"- {label}" for label in [*chapter_hints, *extra_hints])
    else:
        lines.append("- 未識別到可用章節。")

    if not chapter_texts and extracted_text.strip():
        lines.extend(
            [
                "",
                "## 附註",
                "",
                "目前僅取得非結構化正文，尚未拆出對應章節，需回看原始文件。",
            ]
        )

    return "\n".join(lines) + "\n"
