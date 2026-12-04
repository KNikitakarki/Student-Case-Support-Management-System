# 3. Design

This document shows how the system is built and where security checks happen. It follows the requirements in [1-requirements.md](1-requirements.md).

## 3.1 How the parts fit together

```mermaid
flowchart TB
    browser["Browser"]
    subgraph app["Flask app"]
        pages["Pages<br/>main · auth · student · staff · admin"]
        helpers["Helpers<br/>security · case_rules · audit"]
        models["models.py<br/>database tables"]
    end
    users[("users.db<br/>accounts")]
    cases[("cases.db<br/>cases, messages, notes, audit log")]

    browser -- "requests" --> pages
    pages -- "web pages" --> browser
    pages --> helpers
    pages --> models
    helpers --> models
    models --> users
    models --> cases
```

| Part | Job |
|---|---|
| Pages | One file per area: `main.py` (home, privacy), `auth.py` (login, logout), `student.py`, `staff.py`, `admin.py` |
| Helpers | `security.py` (password hashing, encryption, role checks), `case_rules.py` (who can see a case, allowed status changes), `audit.py` (writes the audit log) |
| `models.py` | Describes every database table. SQLAlchemy turns this into safe database queries |
| `users.db` | User accounts and password hashes only |
| `cases.db` | Cases, messages, staff notes and the audit log |

Keeping login data and case data in **two separate databases** means a leak of one file does not expose everything (SR9).

## 3.2 Use cases

```mermaid
flowchart LR
    student(["Student"])
    staff(["Support staff"])
    admin(["Admin"])

    student --> s1["Submit a request"]
    student --> s2["View own requests"]
    student --> s3["Edit or withdraw a New request"]
    student --> s4["Reply when asked"]

    staff --> t1["View assigned cases"]
    staff --> t2["Change status and priority"]
    staff --> t3["Message the student"]
    staff --> t4["Add private notes"]

    admin --> a1["Manage user accounts"]
    admin --> a2["Assign cases to staff"]
    admin --> a3["Archive closed cases"]
    admin --> a4["Read the audit log"]
```

Every user also logs in and out. Each use case matches a user story in the requirements (S1 – S5, ST1 – ST5, A1 – A5).

## 3.3 Data flow and trust boundaries

A **trust boundary** is a line where data moves from something we don't control to something we do. Everything that crosses a boundary is checked.

```mermaid
flowchart LR
    subgraph z1["Untrusted: the internet"]
        b["Browser"]
    end
    subgraph z2["Trusted: Flask app on the server"]
        gate["Login, role and case checks"]
        work["Student, staff and admin pages"]
        help["Case rules, encryption, audit log"]
        gate --> work --> help
    end
    subgraph z3["Protected: data and secrets"]
        u[("users.db")]
        c[("cases.db")]
        k[["Secret keys in .env"]]
    end

    b -- "1 requests and form data" --> gate
    work -- "2 web pages" --> b
    help -- "3 queries" --> u
    help -- "4 queries and encrypted text" --> c
    k -. "5 keys at start-up" .-> help
```

| Boundary | What crosses it | What is checked |
|---|---|---|
| **TB1** Browser → app | Every request: logins, forms, case numbers in web addresses | Is the user logged in? Do they have the right role? Do they own the case, or are they assigned to it? Is the CSRF token valid? Is the input allowed and not too long? |
| **TB2** App → databases | Saved and loaded data | Queries only go through SQLAlchemy, never built from user text. Sensitive text is encrypted before it is saved |
| **TB3** Between role areas | Students, staff and admins using the same app | The role is checked on every page. Students can't reach staff or admin pages. Admins never see case text |
| **TB4** App → secret keys | Keys read when the app starts | Keys live only in `.env`, never in code or git. The app refuses to start without them |

## 3.4 Database design

```mermaid
erDiagram
    USERS ||--o{ CASES : "submits"
    USERS ||--o{ CASES : "is assigned"
    CASES ||--o{ MESSAGES : "has"
    CASES ||--o{ STAFF_NOTES : "has"
    USERS ||--o{ MESSAGES : "writes"
    USERS ||--o{ STAFF_NOTES : "writes"
    USERS ||--o{ AUDIT_LOG : "is recorded in"

    USERS {
        int id PK
        string student_number
        string full_name
        string email
        string course
        string role "student, staff or admin"
        string password_hash "Argon2"
        bool is_active
        int failed_logins
        datetime locked_until
        datetime created_at
    }
    CASES {
        int id PK
        int student_id "user id"
        string category
        string description "encrypted"
        string status
        string priority "Normal or Urgent"
        int assigned_staff_id "user id"
        datetime created_at
        datetime updated_at
        bool archived
    }
    MESSAGES {
        int id PK
        int case_id FK
        int author_id "user id"
        string text "encrypted"
        datetime created_at
    }
    STAFF_NOTES {
        int id PK
        int case_id FK
        int author_id "user id"
        string text "encrypted"
        datetime created_at
    }
    AUDIT_LOG {
        int id PK
        datetime created_at
        int user_id
        string action
        int case_id
        string details "never case text"
    }
```

- `USERS` lives in `users.db`. All other tables live in `cases.db`.
- SQLite can't link tables across two database files, so links to users (marked "user id") are checked in the code.
- Staff notes have **their own table**, so they can't appear on student pages by mistake (SR7).
- Users are deactivated, never deleted, so the audit log stays complete (SR16).

## 3.5 Case status

```mermaid
stateDiagram-v2
    state "In Progress" as InProgress
    state "Awaiting Student" as AwaitingStudent
    state "Archived (read-only)" as Archived

    [*] --> New : student submits
    New --> [*] : student withdraws
    New --> InProgress : staff starts
    InProgress --> AwaitingStudent : staff asks for information
    AwaitingStudent --> InProgress : student replies
    InProgress --> Closed : staff resolves
    AwaitingStudent --> Closed : staff closes
    Closed --> InProgress : staff reopens
    Closed --> Archived : admin archives
```

Any move not shown here is blocked (SR15). For example, a case can't jump from New straight to Closed.

## 3.6 Who can do what

| Action | Student | Staff | Admin |
|---|---|---|---|
| Submit a request | ✔ | – | – |
| See case text and messages | Own cases | Assigned cases | No (basic details only) |
| Edit or withdraw a request | Own, only while New | – | – |
| Reply on a case | Own, when Awaiting Student | Assigned | – |
| Change status or priority | – | Assigned | – |
| Read or write staff notes | Never | Assigned | – |
| Assign a case to staff | – | – | ✔ |
| Archive a closed case | – | – | ✔ |
| Create, deactivate or change the role of users | – | – | ✔ (not their own account) |
| View the audit log | – | – | ✔ |

There is no public sign-up. Admins create every account.

## 3.7 Security controls

Each control meets one or more security requirements (SR) from the requirements document, and lives in a named file.

| ID | Control | Where | Meets |
|---|---|---|---|
| C1 | Passwords stored as Argon2 hashes; at least 12 characters | `security.py` | SR1 |
| C2 | The same message for a wrong email and a wrong password | `auth.py` | SR3 |
| C3 | Account locked for 15 minutes after 5 failed logins | `auth.py` | SR2 |
| C4 | Login limited to 10 tries a minute from one address (Flask-Limiter) | `auth.py` | SR2 |
| C5 | Safe session cookies (HttpOnly, SameSite, Secure in production); logged out after 30 minutes idle | `config.py`, `auth.py` | SR4 |
| C6 | CSRF token on every form; data changes only through POST (Flask-WTF) | `__init__.py`, `forms.py` | SR10 |
| C7 | Input checked on the server: allowed values, maximum lengths, maximum request size | `forms.py`, `config.py` | SR11 |
| C8 | Database access only through SQLAlchemy, never SQL built from text | `models.py` | SR12 |
| C9 | Jinja2 escapes all user text; a strict Content Security Policy | templates, `__init__.py` | SR13 |
| C10 | A role check on every page; deactivated users are logged out | `security.py`, `__init__.py` | SR5 |
| C11 | A case check on every case page; anyone else gets "not found" | `case_rules.py` | SR6 |
| C12 | The role is read from the database, never from a form | `security.py`, `forms.py` | SR5 |
| C13 | Case text, messages and staff notes encrypted (Fernet) | `security.py`, `models.py` | SR8 |
| C14 | Users and cases kept in separate databases | `config.py`, `models.py` | SR9 |
| C15 | Staff notes in their own table and never shown to students; admins see no case text | `models.py`, `case_rules.py`, templates | SR7 |
| C16 | Audit log of logins, staff case views and every change; no page can edit or delete it | `audit.py` | SR14, SR16 |
| C17 | Security headers, friendly error pages, debug off in production | `__init__.py`, `templates/errors/` | SR18 |
| C18 | Secret keys only in `.env`; the app won't start without them | `config.py`, `__init__.py` | SR17 |
| C19 | Code and library scans (bandit, pip-audit) before release | test report | All |
| C20 | Status changes follow fixed rules | `case_rules.py` | SR15 |
| C21 | Database backups | deployment guide | SR19 |

## 3.8 STRIDE threat model

STRIDE is a checklist of six kinds of threat: **S**poofing (pretending to be someone), **T**ampering (changing data), **R**epudiation (denying an action), **I**nformation disclosure (leaking data), **D**enial of service (stopping the system working) and **E**levation of privilege (getting more access than allowed).

Likelihood and impact are rated Low, Medium or High. "Left over" is the risk that remains after the controls.

| ID | Type | Threat | Boundary | Likelihood | Impact | Controls | Left over |
|---|---|---|---|---|---|---|---|
| T1 | S | Someone guesses a password | TB1 | High | High | C1, C2, C3, C4 | Low |
| T2 | S | Someone uses a stolen or left-open session | TB1 | Medium | High | C5, C17 | Low |
| T3 | T | A student changes the case number in the web address to see or edit another case | TB1, TB3 | High | High | C11, C6 | Low |
| T4 | T | SQL injection through a form | TB2 | Medium | High | C8, C7 | Low |
| T5 | T | A fake form on another website makes a logged-in user change something (CSRF) | TB1 | Medium | Medium | C6 | Low |
| T6 | T | A script hidden in a description runs in a staff member's browser (XSS) | TB1 | Medium | High | C9 | Low |
| T7 | R | A staff member says they didn't make a change | TB2 | Medium | Medium | C16 | Low |
| T8 | R | Someone with server access edits audit records directly in the database file | TB2 | Low | High | C16 (partly) | Medium |
| T9 | I | A student sees staff notes | TB3 | Medium | High | C15, C11 | Low |
| T10 | I | The database file is copied or stolen | TB2 | Low | High | C13, C14, C1 | Low |
| T11 | I | Error pages show internal details | TB1 | Medium | Medium | C17 | Low |
| T12 | I | Secret keys leak through git | TB4 | Medium | High | C18 | Low |
| T13 | D | The login page is flooded with requests | TB1 | Medium | Medium | C4, C7 | Medium |
| T14 | D | An attacker locks out a real user on purpose | TB1 | Medium | Medium | C3 (trade-off) | Medium |
| T15 | E | A student opens staff or admin pages | TB3 | High | High | C10 | Low |
| T16 | E | A user tries to change their own role through a form | TB1, TB3 | Medium | High | C12 | Low |
| T17 | I | An admin sees case details they don't need | TB3 | Medium | Medium | C15 | Low |
| T18 | T | A case jumps to the wrong status (e.g. New straight to Closed) | TB1 | Medium | Low | C20 | Low |

The risks marked Medium (T8, T13, T14) are discussed in the evaluation.

## 3.9 Key design choices

| Choice | Why | Not chosen |
|---|---|---|
| Two SQLite databases (`users.db`, `cases.db`) | A leak of one file doesn't expose everything. SQLite needs no server | One database (everything in one file); MongoDB (allowed, but this data fits tables well) |
| SQLAlchemy for database access | Builds safe queries. Moving to PostgreSQL later is one setting | Hand-written SQL (easy to make an injection mistake) |
| Argon2 for passwords | Recommended today, and slow for attackers to guess | bcrypt (fine, but older); plain SHA-256 (far too fast to guess) |
| Fernet encryption for sensitive text | A well-tested library that also detects tampering | Encrypting the whole database file (needs extra tools such as SQLCipher) |
| "Not found" for other people's cases | Doesn't reveal that the case exists | "Forbidden" (clearer, but confirms the case exists) |
| Admins see no case text | They assign cases but don't need the details (least privilege) | Admins see everything (easier, but more people see sensitive data) |
| Staff notes in their own table | They can't end up on student pages by mistake | A "private" flag on messages (one missed check would leak notes) |
| No file uploads | Not needed, and uploads can carry viruses | Uploads with virus scanning (too much for this project) |
| Deactivate users, never delete them | The audit log stays complete | Deleting users (breaks the history) |
| No public sign-up; admins create accounts | Only real students and staff get in | Open sign-up (anyone could make an account) |
