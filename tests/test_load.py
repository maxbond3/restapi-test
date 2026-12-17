"""Load tests for all 10 calculation endpoints: 30 requests through 10 threads each.

Metrics are attached to the same Allure report as the functional tests.
"""

import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

import allure
import httpx

TOTAL_REQUESTS = 30
MAX_WORKERS = 10
REQUEST_TIMEOUT = 10.0
SUCCESS_RATE_THRESHOLD = 95.0
AVG_RESPONSE_TIME_LIMIT_MS = 3000.0


def _run_load(base_url: str, case: dict) -> None:
    """Send TOTAL_REQUESTS parallel calls to one endpoint and attach/report metrics."""

    # A fresh connection per request avoids stalls on reused keep-alive sockets
    # of the free PythonAnywhere host; httpx.Client itself is thread-safe.
    with httpx.Client(
        base_url=base_url,
        timeout=REQUEST_TIMEOUT,
        headers={"Connection": "close"},
    ) as client:

        def send(_):
            started = time.perf_counter()
            try:
                response = client.request(
                    case["method"],
                    case["path"],
                    json=case.get("body"),
                    params=case.get("params"),
                )
                status = response.status_code
            except Exception as exc:  # network error counts as a failed request
                status = type(exc).__name__
            return status, (time.perf_counter() - started) * 1000

        started_all = time.perf_counter()
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            results = list(pool.map(send, range(TOTAL_REQUESTS)))
        total_seconds = time.perf_counter() - started_all

    statuses = [status for status, _ in results]
    response_times_ms = [elapsed for _, elapsed in results]
    ordered_times = sorted(response_times_ms)

    total = len(results)
    successful = sum(status == 200 for status in statuses)
    errors = total - successful
    success_rate = successful / total * 100
    avg_ms = mean(response_times_ms)
    p95_ms = ordered_times[int(0.95 * (total - 1))]
    max_ms = ordered_times[-1]
    rps = total / total_seconds if total_seconds else 0.0

    summary = {
        "endpoint": case["path"],
        "method": case["method"],
        "concurrency": MAX_WORKERS,
        "total_requests": total,
        "successful_requests": successful,
        "failed_requests": errors,
        "success_rate_percent": round(success_rate, 2),
        "avg_response_ms": round(avg_ms, 2),
        "p95_response_ms": round(p95_ms, 2),
        "max_response_ms": round(max_ms, 2),
        "actual_rps": round(rps, 2),
        "total_duration_seconds": round(total_seconds, 3),
        "errors_by_type": {str(key): value for key, value in Counter(s for s in statuses if s != 200).items()},
        "response_times_ms": [round(value, 2) for value in response_times_ms],
    }

    allure.attach(
        json.dumps(summary, ensure_ascii=False, indent=2),
        name="Load Test Metrics",
        attachment_type=allure.attachment_type.TEXT,
    )

    assert success_rate >= SUCCESS_RATE_THRESHOLD, json.dumps(summary, ensure_ascii=False)
    assert avg_ms < AVG_RESPONSE_TIME_LIMIT_MS, json.dumps(summary, ensure_ascii=False)


@allure.feature("Load Testing")
@allure.story("/calc/annuity-loan")
@allure.title("Нагрузка: Аннуитетный кредит (30 запросов / 10 потоков)")
def test_load_annuity_loan(base_url, endpoint_cases):
    _run_load(base_url, endpoint_cases["annuity-loan"])


@allure.feature("Load Testing")
@allure.story("/calc/diff-loan")
@allure.title("Нагрузка: Дифференцированный кредит (30 запросов / 10 потоков)")
def test_load_diff_loan(base_url, endpoint_cases):
    _run_load(base_url, endpoint_cases["diff-loan"])


@allure.feature("Load Testing")
@allure.story("/calc/compound-interest")
@allure.title("Нагрузка: Сложные проценты (30 запросов / 10 потоков)")
def test_load_compound_interest(base_url, endpoint_cases):
    _run_load(base_url, endpoint_cases["compound-interest"])


@allure.feature("Load Testing")
@allure.story("/calc/roi")
@allure.title("Нагрузка: Окупаемость инвестиций (30 запросов / 10 потоков)")
def test_load_roi(base_url, endpoint_cases):
    _run_load(base_url, endpoint_cases["roi"])


@allure.feature("Load Testing")
@allure.story("/calc/npv")
@allure.title("Нагрузка: Чистая приведённая стоимость NPV (30 запросов / 10 потоков)")
def test_load_npv(base_url, endpoint_cases):
    _run_load(base_url, endpoint_cases["npv"])


@allure.feature("Load Testing")
@allure.story("/calc/break-even")
@allure.title("Нагрузка: Точка безубыточности (30 запросов / 10 потоков)")
def test_load_break_even(base_url, endpoint_cases):
    _run_load(base_url, endpoint_cases["break-even"])


@allure.feature("Load Testing")
@allure.story("/calc/ndfl")
@allure.title("Нагрузка: Прогрессивный НДФЛ (30 запросов / 10 потоков)")
def test_load_ndfl(base_url, endpoint_cases):
    _run_load(base_url, endpoint_cases["ndfl"])


@allure.feature("Load Testing")
@allure.story("/calc/currency-convert")
@allure.title("Нагрузка: Конвертация валюты с комиссией (30 запросов / 10 потоков)")
def test_load_currency_convert(base_url, endpoint_cases):
    _run_load(base_url, endpoint_cases["currency-convert"])


@allure.feature("Load Testing")
@allure.story("/calc/inflation")
@allure.title("Нагрузка: Влияние инфляции (30 запросов / 10 потоков)")
def test_load_inflation(base_url, endpoint_cases):
    _run_load(base_url, endpoint_cases["inflation"])


@allure.feature("Load Testing")
@allure.story("/calc/health-metrics")
@allure.title("Нагрузка: Коэффициент долговой нагрузки ПДН (30 запросов / 10 потоков)")
def test_load_health_metrics(base_url, endpoint_cases):
    _run_load(base_url, endpoint_cases["health-metrics"])
