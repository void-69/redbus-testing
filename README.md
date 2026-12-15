# redBus Bus Ticket Booking – Automation & Testing Project

## Project Overview

This project explores and tests a bus-ticket booking workflow on [redBus](https://www.redbus.in/) using Python and Selenium. The demonstrated route is **Majestic (Kempegowda Bus Station), Bengaluru → Tumakuru**.

The workflow covered in the supplied screenshots is:

1. Open redBus and search for buses between Bengaluru and Tumakuru.
2. Review the available buses and open a bus's seat layout.
3. Select an available seat.
4. Choose a boarding point and a dropping point.
5. Inspect the passenger-information stage without submitting passenger details or making a payment.

The supplied screenshots show a selected seat and the boarding/drop-point selection screen. The scripts in this folder are browser-inspection helpers that identify visible page elements and help explore seat, boarding, and cancellation-policy UI elements.

## Objectives

- Explore the redBus bus-search and booking user interface.
- Identify page elements used for seat and boarding/drop-point selection.
- Verify the visible seat-selection and boarding/drop-point workflow on the live site.
- Exercise booking concurrency and cancellation/refund logic in a separate local booking model (where the corresponding project files are available).
- Organize functional, concurrency, and decision-table testing evidence.

## Technology Stack

- **Python** – scripting and test implementation.
- **Selenium** – browser automation and UI inspection.
- **Flask** – local application dependency for the booking model/application.
- **pytest** – test execution.
- **Microsoft Excel** – requirement coverage and submission checklist.

## Project Files

### Files included in this upload

| File | Purpose |
|---|---|
| `discover_locators.py` | Opens redBus and prints visible inputs, buttons, options, and seat/boarding-related elements. It pauses so the user can navigate between screens. |
| `discover_seats.py` | Opens the Majestic → Tumakuru search results, attempts to open the first bus's seat panel, and dumps seat/boarding-related DOM information before and after manual selection. |
| `discover_policy.py` | Opens the seat panel and helps locate cancellation/refund policy UI and related text. It instructs the user not to proceed to passenger details or payment. |
| `requirements.txt` | Python dependencies: Flask, Selenium, and pytest. |
| `requirements_coverage.xlsx` | Requirement coverage, pre-submission checklist, and optional improvements. |
| `*.webp` | Screenshots documenting search, seat selection, boarding/drop-point selection, and related UI exploration. |

### Additional files referenced by the coverage workbook

The workbook refers to `booking.py`, `app.py`, `test_booking.py`, `test_redbus_live.py`, and `test_selenium.py`. These files were **not included in the supplied upload**. Restore them to the project before expecting the full local application/test suite described in the workbook to run.

A suggested complete project layout is:

```text
redbus-booking-testing/
├── app.py                    # Local Flask application (referenced, not supplied)
├── booking.py                # Local booking model (referenced, not supplied)
├── test_booking.py           # Local functional/concurrency tests (referenced, not supplied)
├── test_redbus_live.py       # Live-site tests (referenced, not supplied)
├── test_selenium.py          # Selenium tests (referenced, not supplied)
├── discover_locators.py
├── discover_seats.py
├── discover_policy.py
├── requirements.txt
├── requirements_coverage.xlsx
└── README.md
```

## Setup

### 1. Prerequisites

- Python 3.9 or later is recommended.
- Google Chrome installed.
- A compatible ChromeDriver available to Selenium. Recent Selenium versions can often manage the driver automatically, subject to the local environment and network access.

### 2. Create and activate a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Running the Browser-Inspection Scripts

Run these scripts from the project directory in a graphical desktop session. They open Chrome and require manual interaction at the prompts.

### Inspect visible page locators

```bash
python discover_locators.py
```

The script prints visible inputs, buttons, options, and elements whose IDs/classes/text suggest seat or boarding functionality. Navigate to the next redBus screen in the opened browser and press Enter to capture another dump. Enter `q` to quit.

### Inspect seat and boarding-point elements

```bash
python discover_seats.py
```

The script builds a search URL for Majestic (Kempegowda Bus Station), Bengaluru → Tumakuru using the next calendar day, attempts to open the first bus's seat panel, and prints relevant DOM information. Follow its prompts to select one available seat and open the boarding-point list. Do not continue to passenger details or payment during this inspection.

### Locate cancellation/refund policy information

```bash
python discover_policy.py
```

The script opens the same route's results and attempts to open the first bus's seat panel. Use the browser to open a cancellation/refund policy view, then press Enter so the script can dump matching UI labels and policy-related text. Enter `q` to quit. Do not proceed to passenger details or payment.

> **Note:** redBus is a live third-party website. Its page structure, labels, availability, prices, route data, and selectors can change. The scripts are exploratory helpers, not guaranteed production-stable automation. Use them only for permitted testing and do not submit real bookings or payments as part of this project exercise.

## Test Scope and Requirement Coverage

The supplied `requirements_coverage.xlsx` records the following status:

| Requirement | Coverage recorded in workbook | Scope / limitation |
|---|---|---|
| Seat selection | Live Selenium test and local booking tests | Marked as verified on the real redBus site; the uploaded screenshots also show a selected seat. Referenced test files were not supplied. |
| Boarding-point selection | Live Selenium test and local booking tests | Marked as verified on the real site; the uploaded screenshots show the boarding/drop-point stage. Referenced test files were not supplied. |
| Simultaneous booking of the same seat | 50-thread test; exactly one booking succeeds | Local booking model only, not a real redBus booking. |
| Cancellation charges and refund calculation | Refund slabs, boundary values, and invalid cases | Local booking model only. The workbook explicitly says the 90%, 75%, 50%, 25%, and 0% refund slabs are project assumptions, **not redBus policy**. |
| Functional, concurrency, and decision-table testing | Combined local and live tests | Functional UI coverage is recorded for the live site and local model; concurrency/decision-table coverage is local-model testing. |

The workbook notes that **22/22 local tests passed in its last recorded run**. This is a historical result from the workbook, not a test run performed while preparing this README.

### Important testing limitations

- The real-site checks described in the workbook stop before login, passenger submission, ticket issuance, and payment.
- Concurrency and refund calculations are tested against the project's local booking model, not redBus's production booking system.
- The two-browser UI check described in the workbook is a stale-page conflict check: it submits two previously opened pages one after another. It should not be presented as a truly simultaneous concurrency test. The 50-thread local test is the concurrency evidence recorded in the workbook.
- Selenium is the automation tool recorded for this project. Appium and Katalon were not used.
- The live site's actual cancellation/refund terms must be read from the relevant operator/booking policy at the time of travel. Do not present the local model's assumed refund slabs as official redBus terms.

## Suggested Test Execution (after restoring missing files)

Once the referenced application and test files have been restored, review their contents and run the project-specific tests. The workbook references the following test modules:

```bash
pytest -v test_booking.py
pytest -v test_redbus_live.py
pytest -v test_selenium.py
```

These commands are documented from the workbook's file references; they cannot run until those files are present and configured. If the local Flask app is required by the Selenium tests, start it in a separate terminal using the run instructions in `app.py` and confirm the test URL. The workbook checklist specifically mentions checking for `http://127.0.0.1:5000` in the Selenium test configuration.

## Before Submission

Use the `Before You Submit` sheet in `requirements_coverage.xlsx` to track these open items:

1. Clearly state that concurrency and refund calculations are local-model tests, not tests of real redBus transactions.
2. Restore the missing `booking.py` and `app.py` files, along with the test modules needed to execute the reported suite.
3. Describe the two-browser scenario as a stale-page conflict check, not a simultaneous concurrency test.
4. State that Selenium was used; Appium and Katalon were not.

The workbook also suggests optional improvements: a fuller decision table, a concurrent cancel-and-book test, and a Word report containing test cases, decision tables, results, and limitations.

## Disclaimer

This is an educational software-testing project. It is not affiliated with, endorsed by, or operated by redBus. Live-site UI observations are limited to the screenshots and scripts supplied with this project. Do not use the local booking model's assumed refund rules as official redBus policy.
