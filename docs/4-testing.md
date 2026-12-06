# 4. Testing

This document explains how the app was tested, what the tests check and what they found. The tests are in the `tests/` folder.

## 4.1 How we test

The tests use **pytest**. Each test checks one thing, and its name says what that is (for example `test_student_cannot_open_another_students_case`). Every test starts with fresh, empty test databases in memory and adds the demo data it needs, so tests never affect each other.

We wrote the tests alongside each feature, in the same branch, and all tests passed before every commit. To check that the tests really catch problems, we broke the code on purpose in a copy (for example, we removed the check that a student owns a case) and made sure a test failed.

| Kind of test | What it means | Files | Tests |
|---|---|---|---|
| **Unit** | Checks one function or setting on its own, without opening a page | `test_security.py`, `test_case_rules.py`, `test_models.py`, `test_commands.py`, `test_config.py` | 40 |
| **Integration** | Sends real requests to the app with Flask's test client, so the pages, forms, checks and databases are all tested together | `test_home.py`, `test_auth.py`, `test_student.py`, `test_staff.py`, `test_admin.py` | 79 |
| **End-to-end** | Follows a whole task from start to finish, the way real users do it | `test_full_journey.py` (test client, three roles), `e2e/test_browser.py` (a real Chrome browser, using Playwright) | 4 |
| **Total** | | | **123** |

Other checks:
- **bandit** scans our code for common security mistakes.
- **pip-audit** checks the libraries we use for known security problems.
- **pytest-cov** measures how much of the code the tests run.

## 4.2 How to run the tests

```bash
source .venv/bin/activate
playwright install chromium
pytest
pytest --cov=app
```

`playwright install chromium` is needed only once. It downloads the browser for the end-to-end tests.

## 4.3 Test cases

Each test case below groups the tests that check one thing. The "Covers" column links it to the functional requirements (FR), security requirements (SR) and ethical requirements (ER) in [1-requirements.md](1-requirements.md) and the threats (T) in [3-design.md](3-design.md). [7-traceability.md](7-traceability.md) names the exact tests for each threat.

**Logging in**

| ID | What we check | Covers | Type | File | Expected result | Actual |
|---|---|---|---|---|---|---|
| TC1 | The right password opens the user's own dashboard; logging out only works with a POST request | FR1 | Integration | `test_auth.py` | Each role lands on its own page; `GET /logout` gives 405 | Pass |
| TC2 | A wrong password and an unknown email get the same message | SR3, T1 | Integration | `test_auth.py` | Same message for both | Pass |
| TC3 | An account locks after 5 wrong passwords, and opens again once the lock time has passed | SR2, T1, T14 | Integration | `test_auth.py` | Locked, even with the right password; the right password works again after the lock time | Pass |
| TC4 | More than 10 login tries in a minute are blocked | SR2, T1, T13 | Integration | `test_auth.py` | The 11th try gets 429 "Too many tries" | Pass |
| TC5 | Passwords are stored as Argon2 hashes; short passwords are refused | SR1, T1, T10 | Unit, integration | `test_security.py`, `test_admin.py` | The hash is not the password; under 12 characters is refused | Pass |
| TC6 | The session cookie is protected; sessions end after 30 minutes; private pages are not saved by the browser | SR4, T2 | Integration | `test_auth.py` | `HttpOnly` and `SameSite=Lax` on the cookie; 30-minute limit; `Cache-Control: no-store` | Pass |

**Who can see what**

| ID | What we check | Covers | Type | File | Expected result | Actual |
|---|---|---|---|---|---|---|
| TC7 | Logged-out users are sent to login; students can't open staff or admin pages; staff can't open admin pages | FR2, SR5, T15 | Integration | `test_auth.py`, `test_student.py`, `test_staff.py`, `test_admin.py` | Redirect to login, or 403 | Pass |
| TC8 | Deactivated users are logged out straight away and can't log in again | FR12, SR5 | Integration | `test_auth.py`, `test_admin.py` | Sent to the login page; login fails | Pass |
| TC9 | Students see and change only their own requests | FR4, SR6, T3 | Unit, integration, browser | `test_case_rules.py`, `test_student.py`, `e2e/test_browser.py` | Anyone else's request gives 404 "not found" | Pass |
| TC10 | Staff see and change only the cases assigned to them | FR7, SR6, T3 | Unit, integration | `test_case_rules.py`, `test_staff.py` | Other cases give 404 | Pass |
| TC11 | Admins never see case text; the user list shows no password hashes | FR13, SR7, T17 | Unit, integration | `test_case_rules.py`, `test_admin.py` | No case text on the admin pages; student and staff case pages give 403 | Pass |
| TC12 | Admins can't change their own role or deactivate themselves; made-up roles are refused | FR12, SR5, T16 | Integration | `test_admin.py` | Nothing changes | Pass |
| TC13 | Staff notes never appear on student pages | FR11, SR7, T9 | Integration, end-to-end | `test_student.py`, `test_staff.py`, `test_full_journey.py` | The note text is not on the page | Pass |

**Forms and input**

| ID | What we check | Covers | Type | File | Expected result | Actual |
|---|---|---|---|---|---|---|
| TC14 | A form without its CSRF token is refused | SR10, T5 | Integration | `test_auth.py` | 400 | Pass |
| TC15 | Only allowed values and lengths are accepted: made-up categories, statuses and roles, too-short descriptions and requests over 64 KB are refused | SR11, SR12, T4, T13 | Integration | `test_student.py`, `test_staff.py`, `test_admin.py`, `test_config.py` | Nothing saved; 413 for a request that is too big | Pass |
| TC16 | A script typed into a request is shown as plain text; security headers are set; the browser loads the main student pages without blocked files | SR13, T6 | Integration, browser | `test_student.py`, `test_auth.py`, `e2e/test_browser.py` | `<script>` is shown as text; CSP and other headers present; no browser errors | Pass |
| TC17 | Error pages are friendly and show no internal details | SR18, T11 | Integration | `test_auth.py`, `test_student.py` | A plain message, no error details | Pass |

**Keeping data safe**

| ID | What we check | Covers | Type | File | Expected result | Actual |
|---|---|---|---|---|---|---|
| TC18 | Descriptions, replies and staff notes are encrypted in the database | SR8, T10 | Unit, integration | `test_security.py`, `test_student.py`, `test_staff.py`, `test_commands.py` | The saved text is unreadable and decrypts back | Pass |
| TC19 | User accounts are saved in their own database | SR9, T10 | Unit | `test_models.py` | The user table belongs to the separate `users` database | Pass |
| TC20 | The app won't start without its secret keys; production turns debug and demo data off, sends cookies only over HTTPS and reads each visitor's real address from nginx | SR17, SR4, SR18, SR2, T12, T2, T13 | Unit | `test_config.py`, `test_commands.py` | Start-up stops with a clear message; production settings are safe | Pass |

**Working with cases**

| ID | What we check | Covers | Type | File | Expected result | Actual |
|---|---|---|---|---|---|---|
| TC21 | A student can send a request; it starts as New and is logged | FR3 | Integration, browser | `test_student.py`, `test_models.py`, `e2e/test_browser.py` | Shown in "My requests" as New | Pass |
| TC22 | A student can edit or withdraw a request only while it is New; withdrawing asks first and keeps the audit entry | FR5 | Integration | `test_student.py` | Changes saved while New, refused after | Pass |
| TC23 | A student can reply only when staff ask; the case goes back to In Progress | FR6 | Integration, browser | `test_student.py`, `e2e/test_browser.py` | The staff member sees the reply | Pass |
| TC24 | Status changes follow the rules: every allowed move works and every other move is blocked | FR9, SR15, T18 | Unit, integration | `test_case_rules.py`, `test_staff.py` | Blocked moves are refused | Pass |
| TC25 | Staff can change status and priority, send messages and add notes, and each change is logged | FR8 – FR11, SR14, T7 | Integration | `test_staff.py` | Saved and logged | Pass |
| TC26 | Admins can create users, assign cases only to staff (never to a student) and archive Closed cases only; archived cases are read-only and leave every list | FR12 – FR14 | Integration | `test_admin.py`, `test_staff.py` | As described | Pass |
| TC27 | The audit log records logins, logouts, staff case views and every change, and shows the newest first | FR15, SR14, T7 | Integration | `test_auth.py`, `test_staff.py`, `test_admin.py` | Every action has an entry | Pass |
| TC28 | The privacy page loads, the shared page layout links to it (checked on the login page), and the request form shows the emergency banner | FR16, ER4, ER6 | Integration, browser | `test_home.py`, `e2e/test_browser.py` | Shown | Pass |
| TC29 | The set-up commands create the databases, the demo data and a first admin | SR1 | Unit | `test_commands.py` | Data added once; passwords hashed; demo data refused in production | Pass |

**Whole journeys (end-to-end)**

| ID | What we check | Covers | Type | File | Expected result | Actual |
|---|---|---|---|---|---|---|
| TC30 | A request goes all the way: the student sends it → the admin assigns it → staff ask a question → the student replies → staff close it → the admin archives it | FR3 – FR15, T7, T9 | End-to-end | `test_full_journey.py` | Right status at each stage; the audit log has every step in order | Pass |
| TC31 | In a real browser, a student sends a request and sees it in their list | FR3, FR4, FR16 | End-to-end (browser) | `e2e/test_browser.py` | The new request shows as New; no browser errors | Pass |
| TC32 | In a real browser, a student's reply reaches the staff member | FR6, FR10 | End-to-end (browser) | `e2e/test_browser.py` | The staff member sees the reply | Pass |
| TC33 | In a real browser, a student can't open another student's request | SR6, T3 | End-to-end (browser) | `e2e/test_browser.py` | "We couldn't find that page", and none of the other student's text | Pass |

## 4.4 What the scenario asked us to test

| The scenario asks for | Test cases |
|---|---|
| Create, read, update and delete (CRUD) | Create: TC21 · Read: TC9, TC10 · Update: TC22, TC24, TC25 · Delete (withdraw) and archive: TC22, TC26 |
| Authentication (logging in) | TC1 – TC8 |
| STRIDE threat testing | See the next table |

## 4.5 STRIDE coverage

STRIDE is explained in [3-design.md](3-design.md).

| STRIDE | Threats | Test cases |
|---|---|---|
| **S**poofing | T1 password guessing, T2 stolen session | TC2 – TC6, TC20 |
| **T**ampering | T3 changing the case number, T4 SQL injection, T5 CSRF, T6 XSS, T18 wrong status change | TC9, TC10, TC14 – TC16, TC24, TC33 |
| **R**epudiation | T7 denying a change, T8 editing the audit file | TC25, TC27, TC30. T8 can't be tested from inside the app (see the evaluation) |
| **I**nformation disclosure | T9 staff notes, T10 stolen database file, T11 error details, T12 leaked keys, T17 admin sees case text | TC11, TC13, TC17 – TC20 |
| **D**enial of service | T13 flooding the login page, T14 locking out a real user | TC3, TC4, TC15, TC20 |
| **E**levation of privilege | T15 opening other roles' pages, T16 changing your own role | TC7, TC8, TC12 |

## 4.6 Scans and coverage

The scans were run with the versions pinned in `requirements-dev.txt`.

| Scan | Command | First result | What we did | Final result |
|---|---|---|---|---|
| **bandit** 1.9.4 (our code) | `bandit -r app` | 2 low-severity warnings about passwords written in the code (B105): the demo password in `commands.py` and the fixed test key in `config.py` | The test key is now a new random key each time the tests run. The demo password is needed for demos and is printed in the README, so it stays, but `flask seed-demo` now refuses to run in production. That line is marked `# nosec B105`, so bandit knows it was checked. Because demo data can't be used on a live system, we added `flask create-admin` to make the first admin safely (the password is typed in hidden, never on the command line) | No issues found (788 lines scanned, 1 warning marked as checked) |
| **pip-audit** 2.10.1 (libraries) | `pip-audit -r requirements.txt` | No known vulnerabilities found | Nothing needed | No known vulnerabilities found |
| **Coverage** (pytest-cov 7.1.0) | `pytest --cov=app` | 97% of the code's lines were run by the tests. No test ran the start-up key check, the production HTTPS header, the edit page's first load or the admin user list | Added tests for each of these, and one for the request-size limit, which had no test either | **99%** (689 lines, 9 not run) |

## 4.7 Results

All **123 tests pass**, in about 15 seconds. pytest also prints 1 warning: it comes from a plugin that Playwright uses, not from our code.

## 4.8 Known gaps

- **A few lines have no test** (the 1% left): the messages shown when a reply, message or note is empty, a duplicate student number, a duplicate email in `create-admin`, a logged-in user opening the login page, and unknown user or case numbers on admin pages. These are simple messages and "not found" pages.
- **T8** (someone with access to the server editing the audit log in the database file) can't be stopped or tested from inside the app. See the evaluation.
- **Keys in git (T12):** the tests check that the app refuses to start without its keys. That `.env` is never committed was checked by hand before every commit, and `.gitignore` lists it.
- **Speed and load:** there are no load tests, so we don't know how many users the app can handle at once.
- **Outside testing:** nobody outside the project has tried to break in (a penetration test). This is suggested in the evaluation.
- **Browsers:** the browser tests use Chrome only.
