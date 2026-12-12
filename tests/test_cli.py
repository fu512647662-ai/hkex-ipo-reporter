from pathlib import Path
import os
import sys
import subprocess

from hkex_ipo_reporter.cli import main


def test_main_returns_zero_with_empty_result(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr("hkex_ipo_reporter.cli.run_crawl", lambda days: [])
    exit_code = main(["--output-dir", str(tmp_path)])
    assert exit_code == 0
    assert (tmp_path / "runs").exists()


def test_module_execution_invokes_main(tmp_path: Path) -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
    env["HKEX_IPO_REPORTER_SKIP_CRAWL"] = "1"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "hkex_ipo_reporter.cli",
            "--output-dir",
            str(tmp_path),
        ],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        env=env,
        timeout=180,
    )
    assert result.returncode == 0
    assert (tmp_path / "runs").exists()
