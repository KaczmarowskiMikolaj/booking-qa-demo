# Booking QA quality review

The review covers the local demo, its HTTP API, the booking UI, and the test suite.

## Findings and changes

| Finding | Change |
|---|---|
| An open form could still offer an unavailable time after a successful booking. | Refresh availability after success as well as after HTTP 409. Preserve the confirmed result if the refresh fails. |
| Two server instances in the same process shared booking records. | Give each server its own booking records and lock. |
| Initial concurrent tests timed out while opening connections. | Set an explicit connection backlog and keep HTTP response writes outside the booking lock. Rerun the same scenarios without increasing the client timeout. |

## Verified locally on Windows

| Check | Result |
|---|---|
| Full pytest run using Playwright Chromium | 29 passed, one dependency warning |
| UI suite using Microsoft Edge | 9 passed, one dependency warning |
| 64 booking attempts with 8 workers against the same time | One HTTP 201, 63 HTTP 409, one stored record |
| 480 mixed requests with 8 workers | 240 HTTP 200, three HTTP 201, 237 HTTP 409, one stored record per slot |
| Independent reruns of both load scenarios | Passed three times |

The suite also covers malformed JSON, time availability responses, invalid form
input, connection failure and retry, and keyboard navigation at a 320 px viewport.

```powershell
python -m pytest -v --browser chromium --junitxml=reports/booking-review.xml
python -m pytest -q -s -m stress
python -m pytest -q -m ui --browser chromium --browser-channel msedge
```

These are short loopback load tests. They do not measure production capacity.
Firefox, Safari, physical mobile devices, and assistive technologies were not
validated in this review. Edge and bundled Chromium share their browser engine.
The application still keeps bookings in memory. A lost response after a
successful booking may leave the visitor unsure whether the original request
succeeded. CI remains configured for a future remote run.
