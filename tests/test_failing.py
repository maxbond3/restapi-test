"""Intentionally failing tests to demonstrate/report issues in the API or expectations.

These tests are expected to fail and are kept separate from the main passing suite.
"""

import allure
import pytest


@allure.feature("REST API Endpoints (Failing)")
@allure.story("/calc/annuity-loan")
@allure.title("FAILING: annuity loan monthly payment should match incorrect expected value")
def test_annuity_loan_failing_wrong_expectation(api_client):
    payload = {"principal": 1_000_000, "annual_rate_percent": 12.0, "term_months": 60}

    response = api_client.post("/calc/annuity-loan", json=payload)

    assert response.status_code == 200, response.text
    data = response.json()

    # Intentionally wrong expected value to produce a failing test.
    assert data["monthly_payment"] == pytest.approx(20_000.0, abs=0.02)


@allure.feature("REST API Endpoints (Failing)")
@allure.story("/calc/currency-convert")
@allure.title("FAILING: currency conversion should reject negative amount with 400")
def test_currency_convert_failing_negative_amount(api_client):
    payload = {"amount": -1000, "rate": 90, "fee_percent": 1}

    response = api_client.post("/calc/currency-convert", json=payload)

    # Intentionally strict expectation: API may currently accept invalid input.
    assert response.status_code == 400, response.text


@allure.feature("REST API Endpoints (Failing)")
@allure.story("/calc/health-metrics")
@allure.title("FAILING: health metrics should return an unexpected status for high debt burden")
def test_health_metrics_failing_status(api_client):
    params = {"monthly_income": 100_000, "monthly_payments": 90_000}

    response = api_client.get("/calc/health-metrics", params=params)

    assert response.status_code == 200, response.text
    data = response.json()

    # Intentionally wrong expectation to produce a failing test.
    assert data["status"] == "approved"
