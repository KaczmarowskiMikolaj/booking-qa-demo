# Booking QA Automation

[![QA tests](https://github.com/KaczmarowskiMikolaj/booking-qa-demo/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/KaczmarowskiMikolaj/booking-qa-demo/actions/workflows/tests.yml)

An independent QA portfolio project for a local consultation booking app. The
main scenario checks what happens when two visitors choose the same time: the
first booking is saved, the second visitor gets actionable feedback, and the
original booking remains intact. Built with Python, pytest, and Playwright.

**[Manual QA case study](docs/booking-qa.md)** · **[QA review and load test results](docs/quality-review.md)** · **[GitHub Actions](https://github.com/KaczmarowskiMikolaj/booking-qa-demo/actions)**

![The booking form keeps the visitor's name, clears the selected time, and asks them to choose another time after a conflict.](docs/booking-conflict.png)

## Coverage

- API: service pricing, successful booking, input validation, duplicate time slots and unknown endpoints.
- UI: booking confirmation, booked slots, stale-tab conflicts and recovery,
  fully booked and unavailable-service states, and required name validation.
- Concurrency: 64 attempts for one slot and 480 mixed requests with eight workers.
- Each test starts an isolated local server with fresh data.
- GitHub Actions runs the suite on pushes and pull requests and uploads JUnit results and failure artifacts.

## Run on Windows

Install Python 3.12 or newer, then open PowerShell in this folder.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest --browser chromium --tracing retain-on-failure --screenshot only-on-failure --junitxml=reports/junit.xml
```

Run only API tests with `.\.venv\Scripts\python.exe -m pytest -m api`. To inspect the demo manually, run `python demo_app.py` and open http://127.0.0.1:8000. Stop it with Ctrl+C. Bookings reset when the server restarts.

Run one browser scenario with visible, slowed-down actions:

```powershell
.\.venv\Scripts\python.exe -m pytest -vv tests/test_ui.py::test_stale_tab_shows_conflict_and_can_book_another_time --browser chromium --headed --slowmo 1200
```

## Project layout

```text
demo_app.py              Local booking API and web server
index.html               Booking form
tests/conftest.py         Isolated test server fixture
tests/test_api.py         API checks, including parametrized validation
tests/test_ui.py          Playwright browser checks
.github/workflows/       CI configuration
```

## Test evidence

The [quality review](docs/quality-review.md) records the local test results and
the issues reproduced and fixed. Local JUnit reports go in `reports/`.
GitHub Actions publishes the JUnit report and any failure screenshots and traces
as workflow artifacts.

## Scope

The demo stores bookings in memory and uses synthetic data. The concurrency
checks run against the local server. Their timings describe the tested setup
only. See the [review](docs/quality-review.md) for the browser coverage and
remaining limitations.
