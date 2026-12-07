# Student Support Case Management System

A secure web app for a university Student Support Service. Students send support requests, and staff manage them safely in one place.

Built with Python and Flask for COM7033 Secure Software Development (Assessment 1).

## What it is for

Today the Student Support Service runs on email and spreadsheets. Sensitive details sit in inboxes, nobody can tell who changed a case, and each case is handled differently. This app replaces that:

- **Students** ask for help online and follow their request.
- **Support staff** work on the cases given to them, message the student and keep private notes.
- **Admins** manage accounts, give each case to the right staff member, archive old cases and check the audit log.

Every case follows the same status rules (New → In Progress → Awaiting Student → Closed, and staff can reopen a closed case). Sensitive text is encrypted, and every important action is recorded.

| | Student | Staff | Admin |
|---|---|---|---|
| Send a request | ✔ | | |
| Read case text and messages | Own requests | Assigned cases | No (basic details only) |
| Edit or withdraw a request | Own, while New | | |
| Reply on a case | When staff ask | Assigned cases | |
| Change status or priority | | Assigned cases | |
| Private staff notes | Never | Assigned cases | |
| Assign cases, archive closed cases | | | ✔ |
| Manage user accounts, read the audit log | | | ✔ |

## Run it on your computer

You need **Python 3.12** and git.

**1. Get the code and install the libraries**

```bash
git clone https://github.com/KNikitakarki/Student-Case-Support-Management-System.git
cd Student-Case-Support-Management-System
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

On Windows, use `.venv\Scripts\activate` instead of `source .venv/bin/activate`.

**2. Make your settings file**

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Open `.env` and paste the first result after `SECRET_KEY=` and the second after `FERNET_KEY=`. Never share or commit `.env`.

**3. Create the databases and the demo data, then start the app**

```bash
flask --app wsgi init-db
flask --app wsgi seed-demo
flask --app wsgi run
```

Open http://127.0.0.1:5000 and log in with one of the demo accounts below. Stop the app with Ctrl + C.

On a Mac, port 5000 may be taken by AirPlay Receiver. If the app won't start, or the page shows "403 Forbidden", run `flask --app wsgi run --port 5001` and open http://127.0.0.1:5001 instead.

### Demo accounts

All the demo people and cases are invented. Every demo account uses the password **`DemoPass-2026!`**. This password is for trying the app on your own computer only: `seed-demo` refuses to run on a live server.

| Role | Email | Has |
|---|---|---|
| Student | amy.student@example.com | Requests #1 – #3 |
| Student | ben.student@example.com | Requests #4 – #6 (staff are waiting for a reply on #4) |
| Staff | sam.staff@example.com | Cases #4 and #5 |
| Staff | priya.staff@example.com | Cases #3 and #6 |
| Admin | admin@example.com | #1 and #2 are waiting to be assigned; #6 is Closed and can be archived |

## Run the tests

```bash
playwright install chromium
pytest
```

`playwright install chromium` is needed only once: it downloads the browser for the end-to-end tests. There are 123 tests: unit tests, integration tests and end-to-end tests (a full case journey, and three tests in a real browser). The details and results are in [docs/4-testing.md](docs/4-testing.md).

The security checks:

```bash
pytest --cov=app
bandit -r app
pip-audit -r requirements.txt
```

## Security

The full list of threats and controls is in [docs/3-design.md](docs/3-design.md). The main controls:

| Control | What it stops |
|---|---|
| Passwords stored as Argon2 hashes, at least 12 characters | Stolen passwords from a copied database |
| The same message for a wrong email or password; account locked for 15 minutes after 5 wrong passwords; at most 10 login tries a minute | Password guessing |
| Session cookie hidden from scripts and other websites; logged out after 30 minutes idle; HTTPS-only cookies in production | Stolen sessions |
| A role check on every page that needs a login | Students opening staff or admin pages |
| A case check on every case page: other people's cases show "not found" | Students or staff opening cases that aren't theirs |
| CSRF token on every form; changes only by POST | Fake forms on other websites |
| Form input checked on the server; request size limited to 64 KB | Harmful or oversized input |
| Database access only through SQLAlchemy | SQL injection |
| Jinja2 shows user text as plain text; strict Content Security Policy | Hidden scripts (XSS) |
| Case text, messages and staff notes encrypted (Fernet) | Reading a stolen database file |
| User accounts and cases in two separate databases | One leak exposing everything |
| Staff notes kept apart and never shown to students; admins never see case text | People seeing more than they need |
| An audit log of logins, staff case views and every change; no page can edit it | People denying what they did |
| Secret keys only in `.env`; the app won't start without them | Keys leaking through git |

**Third-party security libraries, and why we use them**

| Library | Why |
|---|---|
| argon2-cffi | Argon2 is a recommended way to store passwords, and slow for attackers to guess |
| Flask-Login | Well-tested login sessions, instead of writing our own |
| Flask-WTF | CSRF tokens and form checks on every form |
| Flask-Limiter | Limits how fast anyone can try to log in |
| cryptography (Fernet) | Well-tested encryption that also notices if the text was changed |
| SQLAlchemy (Flask-SQLAlchemy) | Builds safe database queries; moving to PostgreSQL later is a settings change |
| bandit, pip-audit | Scan our code and our libraries for known problems |

To put the app on a real server (HTTPS, gunicorn, nginx, backups), see the [deployment guide](docs/5-deployment.md).

## How the work was done

We followed the Secure Software Development Lifecycle: requirements → plan → design → build → test → deploy → evaluate. Each stage has a document (below).

**Branching strategy: GitHub Flow.**
- `main` always works and passes its tests.
- Each piece of work has its own branch, named by type: `docs/…`, `feature/…`, `test/…` or `chore/…`.
- Each branch is merged into `main` through a pull request, and the merge commit keeps the branch visible in the history.
- Tags mark milestones: `v0.1.0` when login worked, `v1.0.0` for the finished version.

## Documents

| Document | What it covers |
|---|---|
| [1. Requirements](docs/1-requirements.md) | Business goals, user stories for each role, data sensitivity, security and ethical requirements |
| [2. Project plan](docs/2-project-plan.md) | Milestones, tools, first look at threats, project risks |
| [3. Design](docs/3-design.md) | Diagrams, trust boundaries, database design, security controls, STRIDE threat model, design choices |
| [4. Testing](docs/4-testing.md) | Test cases, STRIDE coverage, scan results, known gaps |
| [5. Deployment](docs/5-deployment.md) | Running it safely on a real server |
| [6. Evaluation](docs/6-evaluation.md) | How well the threats are handled, risks that remain, trade-offs, ethics, next steps |
| [7. Traceability](docs/7-traceability.md) | Each need traced from the scenario to the code and the tests |

## Folder layout

```
app/                 the Flask app
  __init__.py        creates the app and connects everything
  config.py          settings, read from .env
  extensions.py      shared parts: database, login, CSRF, login limits
  models.py          the database tables
  forms.py           all forms
  security.py        password hashing, encryption, role check
  case_rules.py      who can see a case; allowed status changes
  audit.py           writes the audit log
  commands.py        flask init-db, create-admin and seed-demo
  main.py            home and privacy pages
  auth.py            login and logout
  student.py         student pages
  staff.py           staff pages
  admin.py           admin pages
  templates/         page templates
  static/            style.css and Bootstrap
tests/               unit and integration tests
  e2e/               browser tests (Playwright)
docs/                the documents above
wsgi.py              starts the app
```

## Credits

- [Bootstrap 5.3.9](https://getbootstrap.com/) (MIT licence) is saved in `app/static/bootstrap/`.
- The Python libraries and their versions are listed in `requirements.txt` and `requirements-dev.txt`.
