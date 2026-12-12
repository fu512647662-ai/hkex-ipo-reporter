from __future__ import annotations

from html import escape

from .memo_models import CounterpartyEntry, FinancialPanel, MemoCompanyBlock, MemoDocumentMeta, MemoSummary


def _text_list(items: list[str], *, empty_label: str = "-") -> str:
    if not items:
        return f'<li class="empty">{escape(empty_label)}</li>'
    return "".join(f"<li>{escape(item)}</li>" for item in items)


def _chip_list(items: list[str], *, empty_label: str = "-") -> str:
    if not items:
        return f'<span class="chip chip--empty">{escape(empty_label)}</span>'
    return "".join(f'<span class="chip">{escape(item)}</span>' for item in items)


def _meta_tile(label: str, value: str) -> str:
    return f"""
      <div class="meta-tile">
        <span class="meta-tile__label">{escape(label)}</span>
        <strong class="meta-tile__value">{escape(value)}</strong>
      </div>
    """


def _counterparty_rows(items: list[CounterpartyEntry]) -> str:
    if not items:
        return '<tr><td colspan="3" class="empty">-</td></tr>'
    return "".join(
        "<tr>"
        f"<td>{escape(item.name)}</td>"
        f"<td class=\"value\">{escape(item.value)}</td>"
        f"<td>{escape(item.comment)}</td>"
        "</tr>"
        for item in items
    )


def _counterparty_card(title: str, items: list[CounterpartyEntry]) -> str:
    return f"""
      <section class="card card--compact counterparty-card">
        <header class="section-title">
          <div>
            <h3>{escape(title)}</h3>
            <p class="section-title__meta">{len(items)} items disclosed</p>
          </div>
        </header>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>名称</th><th>比例</th><th>说明</th></tr>
            </thead>
            <tbody>{_counterparty_rows(items)}</tbody>
          </table>
        </div>
      </section>
    """


def _financial_panel(panel: FinancialPanel) -> str:
    header_cells = "".join(f"<th>{escape(column)}</th>" for column in panel.columns)
    rows = []
    for label, values in panel.rows:
        cells = "".join(f"<td>{escape(value)}</td>" for value in values)
        rows.append(f"<tr><th>{escape(label)}</th>{cells}</tr>")
    return f"""
      <section class="card financial-panel">
        <header class="section-title section-title--compact">
          <div>
            <h3>{escape(panel.title)}</h3>
            <p class="section-title__meta">{escape(panel.comment)}</p>
          </div>
        </header>
        <div class="table-wrap">
          <table>
            <thead><tr>{header_cells}</tr></thead>
            <tbody>{''.join(rows)}</tbody>
          </table>
        </div>
      </section>
    """


def _labeled_list(title: str, items: list[str]) -> str:
    return f"""
      <section class="card card--compact">
        <header class="section-title">
          <div>
            <h3>{escape(title)}</h3>
          </div>
        </header>
        <ul class="bullet-list">{_text_list(items)}</ul>
      </section>
    """


def _evidence_strip(
    *,
    detail_url: str,
    pdf_url: str | None,
    generated_at: str | None,
    chapter_coverage: list[str] | None,
    soft_warning_note: str | None,
) -> str:
    source_links = [f'<a class="link-pill" href="{escape(detail_url)}">Detail</a>']
    if pdf_url:
        source_links.append(f'<a class="link-pill" href="{escape(pdf_url)}">PDF</a>')
    coverage_html = _chip_list(chapter_coverage or [])
    generated_html = escape(generated_at) if generated_at else "-"
    warning_html = f'<p class="warning">{escape(soft_warning_note)}</p>' if soft_warning_note else ""
    return f"""
      <footer class="evidence-strip card">
        <div class="evidence-strip__row">
          <div><strong>Sources</strong><div class="link-row">{''.join(source_links)}</div></div>
          <div><strong>Generated</strong><div class="evidence-value">{generated_html}</div></div>
        </div>
        <div class="evidence-strip__row evidence-strip__row--stacked">
          <div><strong>Coverage</strong><div class="chip-row">{coverage_html}</div></div>
          {warning_html}
        </div>
      </footer>
    """


def render_html_memo(
    *,
    meta: MemoDocumentMeta,
    summary: MemoSummary,
    company: MemoCompanyBlock,
    panels: list[FinancialPanel],
    risks: list[str],
    follow_ups: list[str],
    news_items: list[str],
    generated_at: str | None = None,
    chapter_coverage: list[str] | None = None,
    soft_warning_note: str | None = None,
) -> str:
    sponsor_text = "、".join(meta.sponsor_names) if meta.sponsor_names else "-"
    pdf_html = f'<a class="link-pill" href="{escape(meta.pdf_url)}">PDF</a>' if meta.pdf_url else '<span class="link-pill link-pill--empty">-</span>'
    detail_html = f'<a class="link-pill" href="{escape(meta.detail_url)}">Detail</a>'
    panel_html = "".join(_financial_panel(panel) for panel in panels) or '<section class="card financial-panel"><div class="empty-panel">-</div></section>'

    return f"""<!doctype html>
<html lang="zh-Hans">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escape(meta.company_name)} - {escape(meta.title)}</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f3f6fb;
      --bg-soft: #eef3f9;
      --card: #ffffff;
      --ink: #102033;
      --muted: #627082;
      --line: #dce5f0;
      --accent: #2f6df6;
      --accent-soft: rgba(47, 109, 246, 0.1);
      --shadow: 0 14px 36px rgba(31, 52, 89, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "PingFang SC", "Microsoft YaHei", Arial, sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(47, 109, 246, 0.08), transparent 30%),
        linear-gradient(180deg, #f8faff 0%, var(--bg) 100%);
    }}
    a {{ color: inherit; }}
    .memo-shell {{
      max-width: 1260px;
      margin: 0 auto;
      padding: 24px;
      display: grid;
      gap: 16px;
    }}
    .card {{
      background: var(--card);
      border: 1px solid rgba(220, 229, 240, 0.95);
      border-radius: 20px;
      box-shadow: var(--shadow);
      overflow: hidden;
    }}
    .card--compact .section-title,
    .financial-panel .section-title {{
      border-bottom: 1px solid rgba(220, 229, 240, 0.7);
    }}
    .hero-card {{
      padding: 22px 24px 18px;
      background:
        linear-gradient(135deg, rgba(47, 109, 246, 0.11), rgba(255, 255, 255, 0.92) 42%, rgba(255, 255, 255, 1)),
        #fff;
    }}
    .hero-grid {{
      display: grid;
      grid-template-columns: minmax(0, 1.7fr) minmax(340px, 0.9fr);
      gap: 18px;
      align-items: start;
    }}
    .eyebrow {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: var(--accent);
      margin-bottom: 12px;
    }}
    .eyebrow::before {{
      content: "";
      width: 12px;
      height: 12px;
      border-radius: 50%;
      background: var(--accent);
      box-shadow: 0 0 0 4px var(--accent-soft);
    }}
    .hero-title {{
      margin: 0;
      font-size: 28px;
      line-height: 1.15;
      letter-spacing: -0.02em;
    }}
    .hero-subtitle {{
      margin-top: 8px;
      color: var(--muted);
      font-size: 14px;
    }}
    .hero-judgment {{
      margin: 14px 0 0;
      padding: 14px 16px;
      border-radius: 16px;
      background: linear-gradient(180deg, rgba(47, 109, 246, 0.08), rgba(47, 109, 246, 0.04));
      border-left: 4px solid var(--accent);
      font-size: 15px;
      line-height: 1.7;
    }}
    .chip-row, .link-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .chip {{
      display: inline-flex;
      align-items: center;
      padding: 6px 10px;
      border-radius: 999px;
      background: #eef4ff;
      color: #244a9b;
      font-size: 12px;
      font-weight: 600;
    }}
    .chip--empty {{
      background: #f1f4f8;
      color: var(--muted);
    }}
    .hero-meta {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
    }}
    .meta-tile {{
      padding: 14px 16px;
      border-radius: 16px;
      background: var(--bg-soft);
      border: 1px solid rgba(220, 229, 240, 0.7);
      min-height: 82px;
    }}
    .meta-tile__label {{
      display: block;
      color: var(--muted);
      font-size: 12px;
      margin-bottom: 8px;
    }}
    .meta-tile__value {{
      display: block;
      font-size: 14px;
      line-height: 1.5;
      font-weight: 700;
      color: var(--ink);
      word-break: break-word;
    }}
    .hero-links {{
      margin-top: 10px;
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .link-pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 7px 11px;
      border-radius: 999px;
      border: 1px solid rgba(47, 109, 246, 0.18);
      background: #fff;
      color: var(--accent);
      text-decoration: none;
      font-size: 12px;
      font-weight: 700;
    }}
    .link-pill--empty {{
      color: var(--muted);
      border-color: var(--line);
      background: #f7f9fd;
    }}
    .summary-band {{
      display: grid;
      grid-template-columns: minmax(0, 1.65fr) minmax(320px, 0.95fr);
      gap: 16px;
      align-items: start;
    }}
    .section-title {{
      display: flex;
      align-items: start;
      gap: 12px;
      padding: 16px 18px 14px;
    }}
    .section-title::before {{
      content: "";
      width: 4px;
      border-radius: 999px;
      background: var(--accent);
      align-self: stretch;
    }}
    .section-title h3 {{
      margin: 0;
      font-size: 17px;
      line-height: 1.2;
    }}
    .section-title__meta {{
      margin: 6px 0 0;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.5;
    }}
    .section-title--compact {{
      padding-top: 14px;
      padding-bottom: 12px;
    }}
    .summary-main {{
      padding: 2px 18px 18px;
    }}
    .summary-main p {{
      margin: 0;
      line-height: 1.8;
      font-size: 15px;
    }}
    .summary-side {{
      display: grid;
      gap: 16px;
    }}
    .bullet-list {{
      margin: 0;
      padding: 0 18px 18px 34px;
      display: grid;
      gap: 10px;
    }}
    .bullet-list li {{
      line-height: 1.65;
      font-size: 14px;
    }}
    .bullet-list li.empty,
    .empty {{
      color: var(--muted);
    }}
    .content-grid {{
      display: grid;
      grid-template-columns: minmax(0, 1.2fr) minmax(340px, 0.8fr);
      gap: 16px;
      align-items: start;
    }}
    .sidebar-stack {{
      display: grid;
      gap: 16px;
    }}
    .company-card .body {{
      padding: 0 18px 18px;
      display: grid;
      gap: 14px;
    }}
    .company-rows {{
      display: grid;
      gap: 12px;
    }}
    .company-row {{
      padding: 14px 16px;
      border-radius: 16px;
      background: linear-gradient(180deg, rgba(47, 109, 246, 0.06), rgba(47, 109, 246, 0.02));
      border: 1px solid rgba(220, 229, 240, 0.72);
    }}
    .company-row__label {{
      color: var(--accent);
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.02em;
      margin-bottom: 8px;
    }}
    .company-row__text {{
      margin: 0;
      line-height: 1.75;
      color: var(--ink);
      font-size: 14px;
    }}
    .mini-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
    }}
    .card--compact .table-wrap,
    .financial-panel .table-wrap {{
      padding: 0 18px 18px;
      overflow-x: auto;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    th, td {{
      padding: 10px 10px;
      text-align: left;
      vertical-align: top;
      border-bottom: 1px solid var(--line);
    }}
    thead th {{
      color: var(--muted);
      font-size: 12px;
      font-weight: 700;
      background: #f7f9fd;
      border-top: 1px solid var(--line);
      white-space: nowrap;
    }}
    tbody th {{
      font-weight: 700;
      color: var(--ink);
      width: 24%;
      background: #fbfcfe;
    }}
    td.value {{
      white-space: nowrap;
      font-weight: 700;
      color: #244a9b;
    }}
    .financial-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
    }}
    .financial-panel {{
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .risk-card .body {{
      padding: 0 18px 18px;
      display: grid;
      gap: 16px;
    }}
    .stack {{
      display: grid;
      gap: 10px;
    }}
    .stack__title {{
      font-size: 12px;
      color: var(--accent);
      font-weight: 700;
      letter-spacing: 0.02em;
      text-transform: uppercase;
    }}
    .stack__text {{
      margin: 0;
      line-height: 1.7;
      font-size: 14px;
      color: var(--ink);
    }}
    .risk-card ul {{
      margin: 0;
      padding-left: 18px;
      display: grid;
      gap: 8px;
      color: var(--ink);
    }}
    .evidence-strip {{
      padding: 16px 18px;
    }}
    .evidence-strip__row {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }}
    .evidence-strip__row + .evidence-strip__row {{
      margin-top: 14px;
      padding-top: 14px;
      border-top: 1px solid var(--line);
    }}
    .evidence-value {{
      margin-top: 8px;
      font-size: 13px;
      color: var(--muted);
      word-break: break-all;
    }}
    .warning {{
      margin: 0;
      color: #8c5500;
      font-size: 13px;
      line-height: 1.6;
    }}
    .empty-panel {{
      padding: 18px;
      color: var(--muted);
    }}
    @media (max-width: 1100px) {{
      .hero-grid,
      .summary-band,
      .content-grid,
      .financial-grid,
      .evidence-strip__row,
      .mini-grid {{
        grid-template-columns: 1fr;
      }}
    }}
    @media (max-width: 720px) {{
      .memo-shell {{ padding: 14px; }}
      .hero-card {{ padding: 18px; }}
      .hero-title {{ font-size: 24px; }}
      .section-title, .section-title--compact {{ padding-inline: 16px; }}
      .summary-main, .company-card .body, .risk-card .body, .evidence-strip, .table-wrap {{
        padding-left: 16px;
        padding-right: 16px;
      }}
    }}
    @media print {{
      body {{ background: #fff; }}
      .memo-shell {{ padding: 0; }}
      .card {{ box-shadow: none; }}
    }}
  </style>
</head>
<body>
  <main class="memo-shell">
    <section class="card hero-card">
      <div class="hero-grid">
        <div>
          <div class="eyebrow">HKEX Memo</div>
          <h1 class="hero-title">{escape(meta.company_name)}</h1>
          <div class="hero-subtitle">{escape(meta.title)} | {escape(meta.market)} | {escape(meta.filing_date)}</div>
          <p class="hero-judgment">{escape(summary.overall_judgment)}</p>
          <div class="hero-links">
            <div class="chip-row">{_chip_list(meta.sponsor_names)}</div>
          </div>
        </div>
        <div class="hero-meta">
          {_meta_tile("Market", meta.market)}
          {_meta_tile("Filing date", meta.filing_date)}
          {_meta_tile("Sponsor", sponsor_text)}
          <div class="meta-tile">
            <span class="meta-tile__label">Sources</span>
            <div class="hero-links">
              {detail_html}
              {pdf_html}
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="summary-band">
      <section class="card">
        <header class="section-title">
          <div>
            <h3>核心判断</h3>
            <p class="section-title__meta">Top-line judgment, then the supporting notes that justify it.</p>
          </div>
        </header>
        <div class="summary-main">
          <p>{escape(summary.overall_judgment)}</p>
        </div>
      </section>
      <div class="summary-side">
        <section class="card card--compact">
          <header class="section-title section-title--compact">
            <div>
              <h3>左侧支撑</h3>
              <p class="section-title__meta">Business-side support for the main call.</p>
            </div>
          </header>
          <ul class="bullet-list">{_text_list(summary.left_notes)}</ul>
        </section>
        <section class="card card--compact">
          <header class="section-title section-title--compact">
            <div>
              <h3>右侧支撑</h3>
              <p class="section-title__meta">Risk-side support that keeps the memo decision-oriented.</p>
            </div>
          </header>
          <ul class="bullet-list">{_text_list(summary.right_notes)}</ul>
        </section>
      </div>
    </section>

    <section class="content-grid">
      <section class="card company-card">
        <header class="section-title">
          <div>
            <h3>公司与行业</h3>
            <p class="section-title__meta">Short analyst-style context instead of prospectus prose.</p>
          </div>
        </header>
        <div class="body">
          <div class="company-rows">
            <div class="company-row">
              <div class="company-row__label">行业概述</div>
              <p class="company-row__text">{escape(company.industry_summary)}</p>
            </div>
            <div class="company-row">
              <div class="company-row__label">公司概述</div>
              <p class="company-row__text">{escape(company.company_summary)}</p>
            </div>
            <div class="company-row">
              <div class="company-row__label">保荐商评论</div>
              <p class="company-row__text">{escape(company.sponsor_comment)}</p>
            </div>
          </div>
        </div>
      </section>

      <section class="card risk-card">
        <header class="section-title">
          <div>
            <h3>风险与跟进</h3>
            <p class="section-title__meta">Compact watchlist for the decision maker.</p>
          </div>
        </header>
        <div class="body">
          <div class="stack">
            <div class="stack__title">风险</div>
            <ul>{_text_list(risks)}</ul>
          </div>
          <div class="stack">
            <div class="stack__title">后续关注</div>
            <ul>{_text_list(follow_ups)}</ul>
          </div>
        </div>
      </section>
      <section class="card">
        <header class="section-title">
          <div>
            <h3>最新消息</h3>
            <p class="section-title__meta">External or filing-derived signals, kept brief.</p>
          </div>
        </header>
        <ul class="bullet-list">{_text_list(news_items)}</ul>
      </section>
    </div>

    <section class="mini-grid">
      {_counterparty_card("主要股东", company.shareholders)}
      {_counterparty_card("主要客户", company.customers)}
      {_counterparty_card("主要供应商", company.suppliers)}
    </section>

    <section class="financial-grid">
      {panel_html}
    </section>

    {_evidence_strip(
        detail_url=meta.detail_url,
        pdf_url=meta.pdf_url,
        generated_at=generated_at,
        chapter_coverage=chapter_coverage,
        soft_warning_note=soft_warning_note,
    )}
  </main>
</body>
</html>
"""
