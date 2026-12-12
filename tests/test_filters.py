from hkex_ipo_reporter.crawler import is_first_submission, is_target_filing


def test_is_target_filing_matches_application_proof() -> None:
    assert is_target_filing(
        "Application Proofs, OC Announcements and Post Hearing Information Packs or PHIPs",
        "Example Holdings Limited - Application Proof",
    )


def test_is_target_filing_rejects_regular_announcement() -> None:
    assert not is_target_filing(
        "Announcements and Notices - [Final Results]",
        "Annual results announcement",
    )


def test_is_first_submission_matches_chinese_label() -> None:
    assert is_first_submission("申請版本（第一次呈交）")


def test_is_first_submission_rejects_other_ap_documents() -> None:
    assert not is_first_submission("整體協調人公告－委任")


def test_explicit_first_proof_is_distinct_from_phip_and_revisions() -> None:
    assert is_first_submission("Application Proof (1st submission)")
    assert is_first_submission("申请版本 (第一次呈交)")
    assert not is_first_submission("PHIP (First Submission)")
    assert not is_first_submission("Application Proof (2nd submission)")
    assert not is_first_submission("Application Proof")
