from hkex_ipo_reporter.memo_financials import build_financial_panels


def test_build_financial_panels_returns_required_panel_titles() -> None:
    panels = build_financial_panels(
        financial_text=(
            "2023年收入1,000。2024年收入1,400。2025年收入1,800。"
            "2025年毛利600。2025年淨虧損(250)。"
            "研發費用300，管理費用200，銷售費用100，財務費用50。"
            "現金及現金等價物100，貿易應收款項30，存貨20，總資產300，總負債120，淨資產180。"
            "經營現金流(40)，投資現金流(20)，融資現金流30，期末現金100。"
        ),
        segment_text="AI平台收入800，毛利400；數據平台收入1,000，毛利350。",
    )

    titles = [panel.title for panel in panels]
    assert titles == [
        "利潤表總覽",
        "分業務收入與毛利",
        "費用拆解",
        "資產負債表看板",
        "現金流看板",
    ]


def test_build_financial_panels_exposes_core_columns_and_values() -> None:
    panels = build_financial_panels(
        financial_text=(
            "2023年收入1,000。2024年收入1,400。2025年收入1,800。"
            "2025年毛利600。2025年淨虧損(250)。"
            "研發費用300，管理費用200，銷售費用100，財務費用50。"
            "現金及現金等價物100，貿易應收款項30，存貨20，總資產300，總負債120，淨資產180。"
            "經營現金流(40)，投資現金流(20)，融資現金流30，期末現金100。"
        ),
        segment_text="AI平台收入800，毛利400；數據平台收入1,000，毛利350。",
    )

    overview, segments, expenses, balance_sheet, cash_flow = panels

    assert overview.columns == ["項目", "2023", "2024", "2025"]
    assert overview.rows == [
        ("收入", ["1000", "1400", "1800"]),
        ("毛利", ["", "", "600"]),
        ("毛利率", ["", "", "33.3%"]),
        ("淨虧損", ["", "", "-250"]),
    ]

    assert segments.columns == ["業務", "收入", "毛利", "毛利率"]
    assert segments.rows[0] == ("AI平台", ["800", "400", "50.0%"])
    assert segments.rows[1] == ("數據平台", ["1000", "350", "35.0%"])

    assert expenses.columns == ["費用項目", "金額", "佔收入比"]
    assert expenses.rows == [
        ("研發費用", ["300", "16.7%"]),
        ("管理費用", ["200", "11.1%"]),
        ("銷售費用", ["100", "5.6%"]),
        ("財務費用", ["50", "2.8%"]),
    ]

    assert balance_sheet.columns == ["項目", "金額"]
    assert balance_sheet.rows == [
        ("現金及現金等價物", ["100"]),
        ("貿易應收款項", ["30"]),
        ("存貨", ["20"]),
        ("總資產", ["300"]),
        ("總負債", ["120"]),
        ("淨資產", ["180"]),
    ]

    assert cash_flow.columns == ["項目", "金額"]
    assert cash_flow.rows == [
        ("經營現金流", ["-40"]),
        ("投資現金流", ["-20"]),
        ("融資現金流", ["30"]),
        ("期末現金", ["100"]),
    ]


def test_build_financial_panels_uses_fallback_labels_for_unusable_segments_and_variant_numbers() -> None:
    panels = build_financial_panels(
        financial_text=(
            "2022年毛利(900)。2023年收入1,250。2024年收入1,500。"
            "2024年毛利750。"
            "現金及現金等價物1,200，貿易應收款項450，存貨(60)。"
            "經營現金流1,000，投資現金流(300)，融資現金流(200)，期末現金1,100。"
        ),
        segment_text="收入500，毛利200；資料平台收入700，毛利280。",
    )

    overview, segments, expenses, balance_sheet, cash_flow = panels

    assert overview.columns == ["項目", "2022", "2023", "2024"]
    assert overview.rows[0] == ("收入", ["", "1250", "1500"])
    assert overview.rows[1] == ("毛利", ["-900", "", "750"])
    assert overview.rows[2] == ("毛利率", ["", "", "50.0%"])

    assert segments.rows[0][0] == "業務1"
    assert segments.rows[0][1] == ["500", "200", "40.0%"]
    assert segments.rows[1][0] == "資料平台"

    assert expenses.rows[0] == ("研發費用", ["", ""])
    assert balance_sheet.rows[2] == ("存貨", ["-60"])
    assert cash_flow.rows[1] == ("投資現金流", ["-300"])
