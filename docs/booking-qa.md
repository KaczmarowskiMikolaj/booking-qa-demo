# BQA-001 — Book an available consultation slot

## Requirement

A visitor can book an available consultation slot by supplying a name and a time.
The form displays `Booking confirmed` when the request succeeds.

## Manual check

| Item | Value |
|---|---|
| Environment | Local booking demo in Chromium on Windows |
| Preconditions | Fresh demo instance. The booking list returned `[]`. |
| Test input | Name `Alex`, slot `10:00` |
| Expected | The form displays `Booking confirmed`. |
| Observed | The form displayed `Booking confirmed`. A separate GET request to `/api/bookings` returned a record for Alex at 10:00. |
| Result | Pass |

1. Open the booking form.
2. Fill in **Your name** with `Alex`.
3. Select `10:00` under **Time**.
4. Click **Book**.
5. Observe the status message below the form.

## Automated check

The [Playwright test](../tests/test_ui.py) repeats the browser steps and asserts
the exact status text. The pytest fixture starts a fresh local server before
the test and stops it afterward. The UI test checks the confirmation message.
The separate API observation above verifies the stored record for the manually
executed scenario.

From the project directory on Windows, with dependencies and Chromium installed:

```powershell
.\.venv\Scripts\python.exe -m pytest -vv tests/test_ui.py::test_booking_confirmation --browser chromium --headed --slowmo 1200
```

# BQA-002 — Recover when a selected time becomes unavailable

Start with a freshly restarted demo. Open the form in two tabs on the same
server. Use the same slot in both tabs.

1. In tab B, enter `Sam` and select `10:00`. Leave the form open.
2. In tab A, book `10:00` as `Alex`. Expect `Booking confirmed`.
3. Without reloading tab B, click **Book**. Expect
   `This time was just booked. Please choose another time.`.
4. Verify that `10:00 (booked)` is disabled, that the selected time is cleared,
   and that the name still says `Sam`. The booking list should still contain
   only Alex at `10:00`.
5. Select `11:00` in tab B and click **Book**. Expect `Booking confirmed`.

The [automated scenario](../tests/test_ui.py) uses two tabs and also checks
the stored booking via HTTP. The server rejects the stale request with
HTTP 409. Continuous availability polling is outside this scope.

# BQA-003 — Show booked times when opening the form

1. On a fresh demo, book `09:00` in tab A.
2. Open the form in a new tab.
3. Expand **Time**. Expect `09:00 (booked)` to be visible and disabled.
   Expect `10:00` to be selected by default and booking to remain possible.
4. Book the remaining slots and open or reload the form. Expect
   `No times available.` and disabled **Time** and **Book** controls.

Playwright verifies the booked option, the first available default, and the
fully booked state. A separate automated case simulates an availability
service failure and verifies that the form keeps booking disabled.

The BQA-002 and BQA-003 steps above are manual checklists. Automated results
do not count as a separate manual execution.
