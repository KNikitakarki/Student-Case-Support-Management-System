# 7. Traceability

This table follows each security need from the scenario all the way to the code and the tests. It reads left to right: what the scenario says → business goal (BR) → functional requirement (FR) → security or ethical requirement (SR, ER) → threat (T) → control (C) → where it is in the code → which test checks it.

IDs come from [1-requirements.md](1-requirements.md) and [3-design.md](3-design.md). The "Tested by" column is filled in as the tests are written.

| Scenario says | BR | FR | SR / ER | Threat | Control | Where | Tested by |
|---|---|---|---|---|---|---|---|
| "leading to security concerns" | BR2 | FR1 | SR1, SR2, SR3 | T1 password guessing | C1, C2, C3, C4 | `security.py`, `auth.py` | – |
| "leading to security concerns" | BR2 | FR1 | SR4 | T2 stolen session | C5 | `config.py`, `auth.py` | – |
| "leading to security concerns" | BR2, BR5 | FR4, FR8 | SR6 | T3 opening another case | C11 | `case_rules.py` | – |
| "leading to security concerns" | BR2 | FR3 | SR11, SR12 | T4 SQL injection | C7, C8 | `forms.py`, `models.py` | – |
| "leading to security concerns" | BR2 | FR3 – FR14 | SR10 | T5 CSRF | C6 | `__init__.py`, `forms.py` | – |
| "leading to security concerns" | BR2 | FR3, FR10 | SR13 | T6 XSS | C9 | templates, `__init__.py` | – |
| "poor auditing" | BR3 | FR15 | SR14 | T7 denying a change | C16 | `audit.py` | – |
| "poor auditing" | BR3 | FR15 | SR14 | T8 editing the audit file | C16 (partly) | `audit.py` | Left over: see evaluation |
| "leading to security concerns" | BR2 | FR11 | SR7, ER3 | T9 student sees staff notes | C15, C11 | `models.py`, `case_rules.py` | – |
| "leading to security concerns" | BR2 | – | SR8, SR9, ER3 | T10 stolen database file | C13, C14 | `security.py`, `models.py`, `config.py` | – |
| "leading to security concerns" | BR2 | – | SR18 | T11 error pages leak details | C17 | `__init__.py` | – |
| "leading to security concerns" | BR2 | – | SR17 | T12 keys leak through git | C18 | `config.py`, `.gitignore` | – |
| "allows students to submit support requests" | BR5 | FR1 | SR2, SR11 | T13 flooding | C4, C7 | `auth.py`, `config.py` | – |
| "allows students to submit support requests" | BR5 | FR1 | SR2 | T14 deliberate lockout | C3 | `auth.py` | Left over: see evaluation |
| "how administrators manage records, users, and system oversight" | BR6 | FR2 | SR5 | T15 student opens staff or admin pages | C10 | `security.py` | – |
| "how administrators manage records, users, and system oversight" | BR6 | FR12 | SR5 | T16 changing your own role | C12 | `security.py`, `forms.py` | – |
| "how administrators manage records, users, and system oversight" | BR6 | FR13 | SR7 | T17 admin sees case text | C15 | `admin.py`, templates | – |
| "inconsistent case management" | BR4 | FR9 | SR15 | T18 wrong status change | C20 | `case_rules.py` | – |
| "relies on email and spreadsheets" | BR1 | FR3 – FR6, FR16 | ER4, ER6 | – | Privacy page, emergency banner | `main.py`, templates | – |
