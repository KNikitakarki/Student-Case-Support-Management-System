# 2. Project plan and risk assessment

This document sets out how the project is run: when each part is done, what is used to build it, and what could go wrong.

## 2.1 Approach

The project follows the Secure Software Development Lifecycle (SSDLC). Each stage produces a document or part of the code:

| Stage | Output |
|---|---|
| Requirements | [1-requirements.md](1-requirements.md) |
| Planning | This document |
| Design | [3-design.md](3-design.md) |
| Implementation | The Flask app in `app/` |
| Testing | Tests in `tests/` and [4-testing.md](4-testing.md) |
| Deployment | [5-deployment.md](5-deployment.md) |
| Evaluation | [6-evaluation.md](6-evaluation.md) and [7-traceability.md](7-traceability.md) |

Security is part of every stage, not added at the end. Tests are written alongside each feature.

## 2.2 Milestones

| Day | Date | Milestone | SSDLC stages |
|---|---|---|---|
| 1 | Thu 3 Dec 2026 | Project set up, requirements written, basic app running, design started | Requirements, Planning, Design |
| 2 | Fri 4 Dec 2026 | Design and threat model finished, databases built, secure login working | Design, Implementation, Testing |
| 3 | Sat 5 Dec 2026 | Student, staff and admin pages working and tested, final look | Implementation, Testing |
| 4 | Sun 6 Dec 2026 | End-to-end tests, security scans, all documents finished, submitted | Testing, Deployment, Evaluation |
| – | Mon 7 Dec 2026 | Deadline. Kept free in case anything goes wrong | – |

## 2.3 Resources

| Type | What is used |
|---|---|
| Hardware | One laptop (macOS) |
| Language and framework | Python 3.12, Flask 3 |
| Database | SQLite (two separate database files) through Flask-SQLAlchemy |
| Security libraries | argon2-cffi, Flask-Login, Flask-WTF, Flask-Limiter, cryptography |
| Testing | pytest, Playwright |
| Security checks | bandit (checks our code), pip-audit (checks the libraries we use) |
| Version control | Git and GitHub, using GitHub Flow: one branch per piece of work, merged into `main` through a pull request |
| Editor | VS Code |

## 2.4 First look at threats

This is an early list. The full STRIDE threat model is in [3-design.md](3-design.md).

| Area | Early concern |
|---|---|
| Login | Password guessing; stolen sessions |
| Case pages | A student seeing another student's case; staff notes leaking to students |
| Forms | Harmful input (SQL injection, hidden scripts); fake forms from other websites (CSRF) |
| Database | A copied database file exposing sensitive text |
| Admin area | Too much access; admins seeing case details they don't need |
| Records | Changes that nobody can trace |

## 2.5 Project risks

| Risk | Likelihood | Impact | What we do about it |
|---|---|---|---|
| Running out of time | Medium | High | A fixed daily plan. Build the must-have parts first. Keep a list of extras to drop if late |
| Losing work | Low | High | Push to GitHub after every commit |
| Secret keys ending up in git | Low | High | Keys live only in `.env`, which git ignores. Check before every commit |
| A library has a known security problem | Medium | Medium | Pin library versions. Scan them with pip-audit before submitting |
| New tools take longer than expected (e.g. Playwright) | Medium | Medium | Keep tests simple. A full-journey test with Flask's test client is the backup |
| Problems uploading at the last minute | Low | High | Submit a day early (Sunday) and keep Monday free |
