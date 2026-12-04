from pathlib import Path
import pytest
from slo_report import load, percentile, report


def test_nearest_rank_percentile():
    assert percentile([50, 10, 40, 20, 30], .95) == 50


def test_report_shows_exhausted_error_budget():
    samples = [{"status": 200, "latency_ms": 100}] * 99 + [{"status": 503, "latency_ms": 900}]
    result = report(samples, .99, 500)
    assert result["availability"] == .99
    assert result["availability_met"] is True
    assert result["latency_met"] is True
    assert result["error_budget_remaining"] == 0


def test_bad_log_names_line(tmp_path: Path):
    path = tmp_path / "bad.jsonl"
    path.write_text('{"status": 200}\n')
    with pytest.raises(ValueError, match="line 1"):
        load(path)


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity", "1e999"])
def test_non_finite_latency_reports_its_line(tmp_path, value):
    path = tmp_path / "requests.jsonl"
    path.write_text(
        '{"status":200,"latency_ms":10}\n'
        f'{{"status":200,"latency_ms":{value}}}\n', encoding="utf-8",
    )
    with pytest.raises(ValueError, match="non-finite latency on line 2"):
        load(path)


@pytest.mark.parametrize("target", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_latency_target_is_rejected(target):
    with pytest.raises(ValueError, match="finite"):
        report([{"status": 200, "latency_ms": 10}], latency_target_ms=target)


def test_zero_latency_is_still_valid(tmp_path):
    path = tmp_path / "requests.jsonl"
    path.write_text('{"status":200,"latency_ms":0}\n', encoding="utf-8")
    assert report(load(path))["latency_met"] is True
