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
