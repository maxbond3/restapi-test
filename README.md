# REST API Test Suite

Standalone pytest suite for the financial calculator API hosted at
`https://dovletmyrat.pythonanywhere.com/`.

- **Functional tests** (`tests/test_endpoints.py`): 10 tests, one per calculation
  endpoint. Verify HTTP 200, mathematical accuracy and response time < 5 s.
- **Load tests** (`tests/test_load.py`): 10 tests, one per endpoint. Each sends
  30 requests through 10 parallel threads and records success rate, average /
  p95 / max response time and actual RPS.
- **Failing tests** (`tests/test_failing.py`): intentionally failing tests kept
  separate from the main suite (wrong expectations / stricter validation checks)
  to demonstrate failure reporting.

All request/response and load metrics are attached to the same Allure report.

## 1. Install dependencies

```bash
pip install -r requirements.txt
```

## 2. Run the tests

Only functional tests:

```bash
pytest tests/test_endpoints.py --alluredir=allure-results
```

Only load tests:

```bash
pytest tests/test_load.py --alluredir=allure-results
```

All 20 tests at once (clears previous results first):

```bash
pytest --alluredir=allure-results --clean-alluredir
```

To use a different server, set the `BASE_URL` environment variable first:

```bash
BASE_URL=https://dovletmyrat.pythonanywhere.com/ pytest --alluredir=allure-results --clean-alluredir
```

## 3. Open the Allure report

```bash
allure serve allure-results
```

(`allure` must be installed separately: https://allurereport.org/docs/install/)

## Notes

- `conftest.py` provides a session-scoped `base_url` (from `BASE_URL`, with the
  hosted URL as default), a shared `httpx.Client`, the `endpoint_cases` fixture
  with the valid payloads shared by both test modules, and an `api_client`
  wrapper that attaches Request URL / Headers / Body and Response Status / Time
  / Body to every functional test in Allure.
- The wrapper retries a timed-out request once (the free PythonAnywhere host can
  stall a reused keep-alive connection); the retry attempt is also recorded in
  the report. Load tests use a fresh connection per request instead.
- Load test assertions: success rate >= 95% and average response time < 3.0 s.
  Thresholds and timeouts are constants at the top of `tests/test_load.py`.
- On Windows, activate the environment first with `.venv\Scripts\activate`
  before running the commands above.
