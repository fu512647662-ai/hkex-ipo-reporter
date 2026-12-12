from hkex_ipo_reporter.daily_brief_financials import extract_financial_summary


def test_extract_financial_summary_pulls_required_fields() -> None:
    text = (
        "2023年收入100 2024年收入150 2025年收入210。"
        "2023年毛利55 2024年毛利66 2025年毛利84。"
        "2025年淨利潤18。"
        "總資產260 總負債120 淨資產140。"
        "現金及現金等價物90 經營現金流22 投資現金流(18) 融資現金流35。"
    )

    summary = extract_financial_summary(text)

    assert summary["收入"] == "210"
    assert summary["毛利"] == "84"
    assert summary["毛利率"] == "40.0%"
    assert summary["淨利潤/淨虧損"] == "18"
    assert summary["總資產"] == "260"
    assert summary["總負債"] == "120"
    assert summary["淨資產"] == "140"
    assert summary["現金及現金等價物"] == "90"
    assert summary["經營現金流"] == "22"
    assert summary["投資現金流"] == "-18"
    assert summary["融資現金流"] == "35"


def test_extract_financial_summary_leaves_missing_fields_blank() -> None:
    summary = extract_financial_summary("2025年收入210。")

    assert summary["收入"] == "210"
    assert summary["毛利"] == ""
    assert summary["毛利率"] == ""
    assert summary["經營現金流"] == ""


def test_extract_financial_summary_uses_latest_value_for_repeated_year_pairs() -> None:
    text = (
        "收入 2023年 100 2024年 150 2025年 210。"
        "毛利 2023年 55 2024年 66 2025年 84。"
    )

    summary = extract_financial_summary(text)

    assert summary["收入"] == "210"
    assert summary["毛利"] == "84"


def test_extract_financial_summary_ignores_date_noise_and_uses_row_values() -> None:
    text = (
        "截至12月31日止年度\n"
        "收入 ...................... 1,000 1,200 1,500\n"
        "毛利 ...................... 200 300 450\n"
        "現金及現金等價物 .......... 1,100 1,200 1,300 1,400\n"
    )

    summary = extract_financial_summary(text)

    assert summary["收入"] == "1500"
    assert summary["毛利"] == "450"
    assert summary["毛利率"] == "30.0%"
    assert summary["現金及現金等價物"] == "1400"


def test_extract_financial_summary_does_not_treat_month_day_as_cash_value() -> None:
    text = (
        "截至12月31日止年度\n"
        "現金及現金等價物 .................. 1,100 1,200 1,300 1,400\n"
    )

    summary = extract_financial_summary(text)

    assert summary["現金及現金等價物"] == "1400"


def test_extract_financial_summary_prefers_amount_columns_over_margin_columns() -> None:
    text = (
        "毛利 ...................... 5,000,010 41.0 5,100,020 39.0 5,200,030 38.0\n"
        "現金及現金等價物 .................. 8,000,010 8,100,020 8,200,030 8,300,040\n"
    )

    summary = extract_financial_summary(text)

    assert summary["毛利"] == "5200030"
    assert summary["現金及現金等價物"] == "8300040"


def test_extract_financial_summary_supports_profit_and_cash_flow_table_labels() -> None:
    text = (
        "年內溢利 ................... 1,200,010 8.5 1,100,020 8.0 990,030 7.5\n"
        "經營活動所得現金淨額 ............................. 3,100,010 3,200,020 3,300,030\n"
        "投資活動所得╱（所用）現金淨額 ..................... 1,100,010 1,200,020 (2,000,030)\n"
        "融資活動所用現金淨額 ............................. (3,100,010) (3,200,020) (3,300,030)\n"
    )

    summary = extract_financial_summary(text)

    assert summary["淨利潤/淨虧損"] == "990030"
    assert summary["經營現金流"] == "3300030"
    assert summary["投資現金流"] == "-2000030"
    assert summary["融資現金流"] == "-3300030"


def test_extract_financial_summary_supports_spaced_investing_cash_flow_label() -> None:
    text = "投資活動所得 ╱ （所用） 現金淨額 ..................... 1,100,010 1,200,020 (2,000,030)\n"

    summary = extract_financial_summary(text)

    assert summary["投資現金流"] == "-2000030"


def test_extract_financial_summary_derives_totals_from_current_and_noncurrent_sections() -> None:
    text = (
        "流動資產\n"
        "現金及現金等價物 .................. 8,000,010 8,100,020 8,200,030 8,300,040\n"
        "總計 ............................. 11,000,010 12,000,020 13,000,030 14,000,040\n"
        "流動負債\n"
        "貸款及借款 ........................ 4,000,010 4,100,020 4,200,030 4,300,040\n"
        "總計 ............................. 8,000,010 9,000,020 10,000,030 11,000,040\n"
        "非流動資產\n"
        "其他非流動資產 ................... 100,010 110,020 120,030\n"
        "總計 ............................ 31,000,010 32,000,020 33,000,030\n"
        "非流動負債\n"
        "其他非流動負債 ................... 200,010 210,020 220,030\n"
        "非流動負債總計 ................... 15,000,010 16,000,020 17,000,030\n"
    )

    summary = extract_financial_summary(text)

    assert summary["總資產"] == "46000060"
    assert summary["總負債"] == "27000060"
    assert summary["淨資產"] == "19000000"
