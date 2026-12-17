"""Shared pytest fixtures and Allure reporting helpers for the REST API test suite."""

import json
import os

import allure
import httpx
import pytest

DEFAULT_BASE_URL = "https://dovletmyrat.pythonanywhere.com/"


@pytest.fixture(scope="session")
def base_url() -> str:
    """Base URL of the tested API, overridable with the BASE_URL env variable."""
    return os.getenv("BASE_URL", DEFAULT_BASE_URL).rstrip("/") + "/"


@pytest.fixture(scope="session")
def endpoint_cases():
    """Valid request data identical to tests/test_endpoints.py, reused by load tests.

    Keys match the endpoint names; each case describes the HTTP method, path and
    either a JSON ``body`` (POST) or query ``params`` (GET).
    """
    return {
        "annuity-loan": {
            "method": "POST",
            "path": "/calc/annuity-loan",
            "body": {"principal": 1_000_000, "annual_rate_percent": 12.0, "term_months": 60},
        },
        "diff-loan": {
            "method": "POST",
            "path": "/calc/diff-loan",
            "body": {"principal": 1_000_000, "annual_rate_percent": 12.0, "term_months": 60},
        },
        "compound-interest": {
            "method": "POST",
            "path": "/calc/compound-interest",
            "body": {
                "principal": 100_000,
                "annual_rate_percent": 10.0,
                "years": 5,
                "compounds_per_year": 12,
            },
        },
        "roi": {
            "method": "POST",
            "path": "/calc/roi",
            "body": {"gain_from_investment": 150_000, "cost_of_investment": 100_000},
        },
        "npv": {
            "method": "POST",
            "path": "/calc/npv",
            "body": {
                "discount_rate_percent": 10.0,
                "cash_flows": [-100_000, 30_000, 40_000, 50_000],
            },
        },
        "break-even": {
            "method": "POST",
            "path": "/calc/break-even",
            "body": {"fixed_costs": 500_000, "price_per_unit": 1_000, "variable_cost_per_unit": 600},
        },
        "ndfl": {
            "method": "POST",
            "path": "/calc/ndfl",
            "body": {"annual_income": 3_000_000},
        },
        "currency-convert": {
            "method": "POST",
            "path": "/calc/currency-convert",
            "body": {"amount": 1_000, "rate": 90, "fee_percent": 1},
        },
        "inflation": {
            "method": "POST",
            "path": "/calc/inflation",
            "body": {"amount": 100_000, "annual_inflation_rate_percent": 5.0, "years": 10},
        },
        "health-metrics": {
            "method": "GET",
            "path": "/calc/health-metrics",
            "params": {"monthly_income": 200_000, "monthly_payments": 50_000},
        },
    }


@pytest.fixture(scope="session")
def client(base_url: str):
    """One shared httpx.Client for the whole test session."""
    with httpx.Client(base_url=base_url, timeout=10.0) as http_client:
        yield http_client


def attach_request_response(response: httpx.Response, name: str = "API") -> None:
    """Attach formatted request and response details to the current Allure test.

    Includes: request URL, headers and body; response status, elapsed time and body.
    Called automatically by ApiClient for every HTTP call made in a test.
    """
    request = response.request

    allure.attach(str(request.url), name=f"{name} Request URL", attachment_type=allure.attachment_type.TEXT)

    headers = "\n".join(f"{key}: {value}" for key, value in request.headers.items())
    allure.attach(headers, name=f"{name} Request Headers", attachment_type=allure.attachment_type.TEXT)

    request_content = request.content or b""
    request_body = request_content.decode("utf-8", errors="replace") if request_content else "<no body>"
    allure.attach(request_body, name=f"{name} Request Payload", attachment_type=allure.attachment_type.JSON)

    elapsed = response.elapsed.total_seconds() if response.elapsed is not None else None
    status_line = f"Status: {response.status_code} {response.reason_phrase}"
    if elapsed is not None:
        status_line += f"\nResponse time: {elapsed:.4f} s"
    allure.attach(status_line, name=f"{name} Response Status/Time", attachment_type=allure.attachment_type.TEXT)

    try:
        response_body = json.dumps(response.json(), ensure_ascii=False, indent=2)
    except ValueError:
        response_body = response.text or "<empty>"
    allure.attach(response_body, name=f"{name} Response JSON", attachment_type=allure.attachment_type.JSON)


class ApiClient:
    """Thin wrapper around the shared httpx.Client that reports every call to Allure.

    A single retry on timeout makes the suite resilient to transient stalls on
    reused keep-alive connections from the free PythonAnywhere host.
    """

    MAX_ATTEMPTS = 2

    def __init__(self, client: httpx.Client) -> None:
        self._client = client

    def _request(self, method: str, url: str, **kwargs) -> httpx.Response:
        last_error = None
        for attempt in range(1, self.MAX_ATTEMPTS + 1):
            try:
                response = self._client.request(method, url, **kwargs)
            except httpx.TimeoutException as exc:
                last_error = exc
                allure.attach(
                    f"Attempt {attempt}/{self.MAX_ATTEMPTS} failed: "
                    f"{type(exc).__name__}: {exc}. Retrying.",
                    name=f"{method.upper()} Retry Notice",
                    attachment_type=allure.attachment_type.TEXT,
                )
                continue
            attach_request_response(response, name=method.upper())
            return response
        raise last_error

    def post(self, url: str, *, json=None, **kwargs) -> httpx.Response:
        return self._request("POST", url, json=json, **kwargs)

    def get(self, url: str, *, params=None, **kwargs) -> httpx.Response:
        return self._request("GET", url, params=params, **kwargs)


@pytest.fixture
def api_client(client: httpx.Client) -> ApiClient:
    """Client whose requests are automatically attached to the Allure report."""
    return ApiClient(client)
