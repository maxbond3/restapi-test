"""Functional tests for the 10 calculation endpoints of the hosted REST API."""

import math

import allure
import pytest

BIG_TOL = 0.02   # values rounded to 2 decimal places
SMALL_TOL = 1e-3  # values rounded to 4 decimal places


@allure.feature("REST API Endpoints")
@allure.story("/calc/annuity-loan")
@allure.title("Annuity loan: payment, total and overpayment are mathematically correct | Аннуитетный кредит")
def test_annuity_loan(api_client):
    payload = {"principal": 1_000_000, "annual_rate_percent": 12.0, "term_months": 60}

    response = api_client.post("/calc/annuity-loan", json=payload)

    assert response.status_code == 200, response.text
    assert response.elapsed.total_seconds() < 5.0
    data = response.json()

    monthly_rate = payload["annual_rate_percent"] / 100 / 12
    periods = payload["term_months"]
    expected_payment = payload["principal"] * monthly_rate / (1 - (1 + monthly_rate) ** -periods)

    assert data["monthly_payment"] == pytest.approx(expected_payment, abs=BIG_TOL)
    assert data["total_payment"] == pytest.approx(expected_payment * periods, abs=BIG_TOL)
    assert data["overpayment"] == pytest.approx(expected_payment * periods - payload["principal"], abs=BIG_TOL)


@allure.feature("REST API Endpoints")
@allure.story("/calc/diff-loan")
@allure.title("Differentiated loan: first/last payments and total are correct | Дифференцированный кредит")
def test_diff_loan(api_client):
    payload = {"principal": 1_000_000, "annual_rate_percent": 12.0, "term_months": 60}

    response = api_client.post("/calc/diff-loan", json=payload)

    assert response.status_code == 200, response.text
    assert response.elapsed.total_seconds() < 5.0
    data = response.json()

    principal = payload["principal"]
    monthly_rate = payload["annual_rate_percent"] / 100 / 12
    periods = payload["term_months"]
    monthly_principal = principal / periods
    expected_first = monthly_principal + principal * monthly_rate
    expected_last = monthly_principal + monthly_principal * monthly_rate
    expected_total = principal + monthly_rate * principal * (periods + 1) / 2

    assert data["monthly_principal_payment"] == pytest.approx(monthly_principal, abs=BIG_TOL)
    assert data["first_payment"] == pytest.approx(expected_first, abs=BIG_TOL)
    assert data["last_payment"] == pytest.approx(expected_last, abs=BIG_TOL)
    assert data["total_payment"] == pytest.approx(expected_total, abs=BIG_TOL)
    assert data["overpayment"] == pytest.approx(expected_total - principal, abs=BIG_TOL)


@allure.feature("REST API Endpoints")
@allure.story("/calc/compound-interest")
@allure.title("Compound interest: final amount, income and yield are correct | Сложные проценты")
def test_compound_interest(api_client):
    payload = {
        "principal": 100_000,
        "annual_rate_percent": 10.0,
        "years": 5,
        "compounds_per_year": 12,
    }

    response = api_client.post("/calc/compound-interest", json=payload)

    assert response.status_code == 200, response.text
    assert response.elapsed.total_seconds() < 5.0
    data = response.json()

    period_rate = payload["annual_rate_percent"] / 100 / payload["compounds_per_year"]
    periods = payload["years"] * payload["compounds_per_year"]
    expected_final = payload["principal"] * (1 + period_rate) ** periods

    assert data["final_amount"] == pytest.approx(expected_final, abs=BIG_TOL)
    assert data["net_income"] == pytest.approx(expected_final - payload["principal"], abs=BIG_TOL)
    assert data["effective_yield_percent"] == pytest.approx(
        (expected_final / payload["principal"] - 1) * 100, abs=SMALL_TOL
    )


@allure.feature("REST API Endpoints")
@allure.story("/calc/roi")
@allure.title("ROI: percent and net profit are correct | Окупаемость инвестиций")
def test_roi(api_client):
    payload = {"gain_from_investment": 150_000, "cost_of_investment": 100_000}

    response = api_client.post("/calc/roi", json=payload)

    assert response.status_code == 200, response.text
    assert response.elapsed.total_seconds() < 5.0
    data = response.json()

    expected_profit = payload["gain_from_investment"] - payload["cost_of_investment"]
    expected_roi = expected_profit / payload["cost_of_investment"] * 100

    assert data["net_profit"] == pytest.approx(expected_profit, abs=BIG_TOL)
    assert data["roi_percent"] == pytest.approx(expected_roi, abs=BIG_TOL)


@allure.feature("REST API Endpoints")
@allure.story("/calc/npv")
@allure.title("NPV: discounted flows, value and profitability flag are correct | Чистая приведённая стоимость")
def test_npv(api_client):
    payload = {"discount_rate_percent": 10.0, "cash_flows": [-100_000, 30_000, 40_000, 50_000]}

    response = api_client.post("/calc/npv", json=payload)

    assert response.status_code == 200, response.text
    assert response.elapsed.total_seconds() < 5.0
    data = response.json()

    rate = payload["discount_rate_percent"] / 100
    expected_flows = [flow / (1 + rate) ** i for i, flow in enumerate(payload["cash_flows"])]
    expected_npv = sum(expected_flows)

    assert data["npv"] == pytest.approx(expected_npv, abs=SMALL_TOL)
    assert data["is_profitable"] is (expected_npv > 0)
    assert len(data["discounted_flows"]) == len(payload["cash_flows"])
    for i, item in enumerate(data["discounted_flows"]):
        assert item["period"] == i
        assert item["cash_flow"] == pytest.approx(payload["cash_flows"][i], abs=BIG_TOL)
        assert item["discounted_cash_flow"] == pytest.approx(expected_flows[i], abs=SMALL_TOL)


@allure.feature("REST API Endpoints")
@allure.story("/calc/break-even")
@allure.title("Break-even point: units, revenue and margin are correct | Точка безубыточности")
def test_break_even(api_client):
    payload = {"fixed_costs": 500_000, "price_per_unit": 1_000, "variable_cost_per_unit": 600}

    response = api_client.post("/calc/break-even", json=payload)

    assert response.status_code == 200, response.text
    assert response.elapsed.total_seconds() < 5.0
    data = response.json()

    margin = payload["price_per_unit"] - payload["variable_cost_per_unit"]
    expected_units = payload["fixed_costs"] / margin

    assert data["contribution_margin_per_unit"] == pytest.approx(margin, abs=BIG_TOL)
    assert data["break_even_units"] == pytest.approx(expected_units, abs=BIG_TOL)
    assert data["break_even_units_ceil"] == math.ceil(expected_units)
    assert data["break_even_revenue"] == pytest.approx(expected_units * payload["price_per_unit"], abs=BIG_TOL)


@allure.feature("REST API Endpoints")
@allure.story("/calc/ndfl")
@allure.title("Progressive income tax: brackets, total and net income are correct | Прогрессивный НДФЛ")
def test_ndfl(api_client):
    payload = {"annual_income": 3_000_000}

    response = api_client.post("/calc/ndfl", json=payload)

    assert response.status_code == 200, response.text
    assert response.elapsed.total_seconds() < 5.0
    data = response.json()

    income = payload["annual_income"]
    brackets = [(0, 2_400_000, 0.13), (2_400_000, 5_000_000, 0.15)]
    expected_tax = sum((min(income, high) - low) * rate for low, high, rate in brackets if income > low)

    assert data["annual_income"] == pytest.approx(income, abs=BIG_TOL)
    assert data["total_tax"] == pytest.approx(expected_tax, abs=BIG_TOL)
    assert data["net_income"] == pytest.approx(income - expected_tax, abs=BIG_TOL)
    assert data["effective_rate_percent"] == pytest.approx(expected_tax / income * 100, abs=BIG_TOL)

    breakdown = data["breakdown"]
    assert len(breakdown) == len(brackets)
    assert breakdown[0]["rate_percent"] == pytest.approx(13.0, abs=BIG_TOL)
    assert breakdown[0]["taxable_amount"] == pytest.approx(2_400_000, abs=BIG_TOL)
    assert breakdown[0]["tax_amount"] == pytest.approx(312_000, abs=BIG_TOL)
    assert breakdown[1]["rate_percent"] == pytest.approx(15.0, abs=BIG_TOL)
    assert breakdown[1]["taxable_amount"] == pytest.approx(600_000, abs=BIG_TOL)
    assert breakdown[1]["tax_amount"] == pytest.approx(90_000, abs=BIG_TOL)


@allure.feature("REST API Endpoints")
@allure.story("/calc/currency-convert")
@allure.title("Currency conversion: rate and bank fee are applied correctly | Конвертация валюты с комиссией")
def test_currency_convert(api_client):
    payload = {"amount": 1_000, "rate": 90, "fee_percent": 1}

    response = api_client.post("/calc/currency-convert", json=payload)

    assert response.status_code == 200, response.text
    assert response.elapsed.total_seconds() < 5.0
    data = response.json()

    expected_before_fee = payload["amount"] * payload["rate"]
    expected_fee = expected_before_fee * payload["fee_percent"] / 100

    assert data["original_amount"] == pytest.approx(payload["amount"], abs=BIG_TOL)
    assert data["rate"] == pytest.approx(payload["rate"], abs=BIG_TOL)
    assert data["fee_percent"] == pytest.approx(payload["fee_percent"], abs=BIG_TOL)
    assert data["converted_before_fee"] == pytest.approx(expected_before_fee, abs=BIG_TOL)
    assert data["fee_amount"] == pytest.approx(expected_fee, abs=BIG_TOL)
    assert data["converted_after_fee"] == pytest.approx(expected_before_fee - expected_fee, abs=BIG_TOL)


@allure.feature("REST API Endpoints")
@allure.story("/calc/inflation")
@allure.title("Inflation: future purchasing power and loss are correct | Влияние инфляции")
def test_inflation(api_client):
    payload = {"amount": 100_000, "annual_inflation_rate_percent": 5.0, "years": 10}

    response = api_client.post("/calc/inflation", json=payload)

    assert response.status_code == 200, response.text
    assert response.elapsed.total_seconds() < 5.0
    data = response.json()

    factor = (1 + payload["annual_inflation_rate_percent"] / 100) ** payload["years"]
    expected_power = payload["amount"] / factor
    expected_loss = payload["amount"] - expected_power

    assert data["original_amount"] == pytest.approx(payload["amount"], abs=BIG_TOL)
    assert data["years"] == payload["years"]
    assert data["annual_inflation_rate_percent"] == pytest.approx(
        payload["annual_inflation_rate_percent"], abs=BIG_TOL
    )
    assert data["future_purchasing_power"] == pytest.approx(expected_power, abs=BIG_TOL)
    assert data["purchasing_power_loss"] == pytest.approx(expected_loss, abs=BIG_TOL)
    assert data["loss_percent"] == pytest.approx(expected_loss / payload["amount"] * 100, abs=SMALL_TOL)


@allure.feature("REST API Endpoints")
@allure.story("/calc/health-metrics")
@allure.title("Debt burden (PDN): ratio and approval status are correct | Коэффициент долговой нагрузки")
def test_health_metrics(api_client):
    params = {"monthly_income": 200_000, "monthly_payments": 50_000}

    response = api_client.get("/calc/health-metrics", params=params)

    assert response.status_code == 200, response.text
    assert response.elapsed.total_seconds() < 5.0
    data = response.json()

    expected_pdn = params["monthly_payments"] / params["monthly_income"] * 100

    assert data["monthly_income"] == pytest.approx(params["monthly_income"], abs=BIG_TOL)
    assert data["monthly_payments"] == pytest.approx(params["monthly_payments"], abs=BIG_TOL)
    assert data["pdn_percent"] == pytest.approx(expected_pdn, abs=BIG_TOL)
    assert data["status"] == "approved"
    assert data["recommendation"].strip()
