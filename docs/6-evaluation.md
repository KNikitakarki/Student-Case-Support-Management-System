# 6. Evaluation

This document looks back at the finished app. It asks how well the security controls deal with the threats, what risks are left, what we gave up for security, and what should come next.

## 6.1 How well each threat is handled

"Fully" means the controls stop the threat in the way we expect it to happen, and tests show it. "Partly" means some risk is left, explained in 6.2. The test cases (TC) are in [4-testing.md](4-testing.md).

| Threat | How well | Evidence | Comment |
|---|---|---|---|
| T1 Password guessing | Fully | TC2 – TC5 | Hashing, lockout and the login limit work together. Stolen or reused passwords are still a risk (no two-factor login) |
| T2 Stolen session | Partly | TC6, TC20 | Cookies are hidden from scripts, sent only over HTTPS, and end after 30 idle minutes. But a copied cookie keeps working until then (see 6.2) |
| T3 Opening another case | Fully | TC9, TC10, TC33 | Checked on every case page; other cases show "not found". Tested with the test client and in a real browser |
| T4 SQL injection | Fully | TC15 | No SQL is built from text anywhere; SQLAlchemy sends values separately |
| T5 CSRF | Fully | TC14 | Every form has a token; SameSite cookies add a second layer |
| T6 XSS | Fully | TC16 | Jinja2 escapes all user text, no page uses `\|safe`, and the CSP blocks inline scripts |
| T7 Denying a change | Fully | TC25, TC27, TC30 | Every change has an audit entry with who, what and when |
| T8 Editing the audit file | Partly | – | No page can change the log, but someone with access to the server can edit the database file |
| T9 Students seeing staff notes | Fully | TC13 | Notes are in their own table, and no student page reads it |
| T10 Stolen database file | Fully | TC18, TC19 | Text is encrypted and passwords are hashed. Names, emails and categories are not encrypted (see 6.2) |
| T11 Error details | Fully | TC17, TC20 | Friendly error pages; debug is off in production |
| T12 Keys leaking through git | Fully | TC20 | `.env` is ignored by git, and the app won't start without its keys. On the server, the keys are a plain file (see 6.2) |
| T13 Flooding the login page | Partly | TC4, TC15 | Login is limited to 10 tries a minute from one address. Other pages have no limit, and the counts are kept in memory (see 6.2) |
| T14 Locking out a real user | Partly | TC3 | Anyone who knows an email can lock that account for 15 minutes. This is the price of the lockout (see 6.3) |
| T15 Opening other roles' pages | Fully | TC7, TC8 | A role check on every page |
| T16 Changing your own role | Fully | TC12 | The role comes from the database; admins can't change their own |
| T17 Admin seeing case text | Mostly | TC11 | Admins never see the text, but they see the category (for example "Disability"), which they need to pick the right staff member |
| T18 Wrong status change | Fully | TC24 | Only the moves in the status rules are allowed |

**Overall:** 13 of the 18 threats are fully handled, 1 mostly, and 4 partly. None is left without a control.

## 6.2 Risks that remain

| Risk | Why it remains | How it could be fixed |
|---|---|---|
| **T8: the audit log can be edited in the database file** | The log is a normal table in `cases.db`. The app never changes it, but a server administrator or an attacker on the server could | Copy each entry to a separate log server that the app can only add to, or link each entry to the one before it with a hash, so a change shows |
| **T13: only the login page is limited** | The other pages need a login first, so they are harder to flood. The login counts are kept in memory, so they reset when the app restarts, and each gunicorn worker counts on its own | Keep the counts in Redis, add limits to the forms, and use nginx's own rate limits |
| **T14: an attacker can lock out a real user** | The lockout is per account, not per attacker | Combine it with a CAPTCHA after a few failures, or slow down only the attacker's address |
| **T2: a stolen cookie works until it expires** | Flask keeps the session in a signed cookie, not on the server, so logging out can't cancel a copy someone already has. Flask-Login's "strong" mode helps: a cookie used from a different address or browser is thrown away | Keep sessions on the server so they can be cancelled; ask for the password again before admin actions |
| **The encryption key sits on the same server as the data** | `FERNET_KEY` is in `.env`, next to the databases. Someone who gets full control of the server gets both | A key vault (for example the university's key store), so the key never sits in a file |
| **Some personal data is not encrypted** | Names, emails, courses, categories and dates are stored as plain text, because the app needs to sort, filter and log in with them | Encrypt the whole database file (SQLCipher) or the disk, on top of the text encryption |
| **Users can't change their own password** | The admin sets the first password, so the admin knows it, and there's no "forgot password" | Ask users to choose a new password at first login, and add a safe reset |
| **No two-factor login** | Out of scope for this project | Use the university's single sign-on, which already has two-factor login |
| **Links between the two databases are checked in code** | SQLite can't link tables across two files, so the database itself doesn't stop a case pointing at a user who doesn't exist | Users are never deleted, so this can't happen through the app. With PostgreSQL, both could be one server with separate schemas |

## 6.3 Trade-offs

Each security choice cost something in ease of use or speed. This is why we accepted each cost.

| Choice | What we gain | What it costs | Why we chose it |
|---|---|---|---|
| **Lock an account after 5 wrong passwords** | Guessing becomes very slow | A real user can be locked out, by mistake or on purpose (T14) | 15 minutes is short, and the message says what happened. Password guessing is more likely than deliberate lockouts |
| **Log out after 30 minutes without activity** | A left-open session can't be used for long | Staff writing a long note may be logged out and lose it | 30 minutes is common for sensitive systems. A warning before timeout would help |
| **Argon2 password hashing** | Very slow to crack if the database is stolen | Each login takes about 20 ms and 64 MB of memory on our laptop | Only logins pay this cost, and it's too small for users to notice |
| **Encrypt case text, messages and notes** | A stolen database file shows no case details | The text can't be searched, and the database is larger (a 5,000-character request takes about 6,800 characters) | Decrypting a request takes well under a millisecond, so pages aren't slower. Staff find cases by number, status and category instead |
| **Admins don't see case text** | Fewer people see sensitive details (least privilege) | Admins assign by category only, so a case may reach the wrong person | Staff can still message the student and ask an admin to move the case |
| **"Not found" instead of "forbidden"** | Doesn't reveal that someone else's case exists | A user following an old link gets a less helpful message | The message is friendly and offers a way back to the home page |
| **A strict Content Security Policy** | Blocks injected scripts, even if a mistake let one through | No inline scripts or styles, so every style lives in a CSS file | The app uses no JavaScript at all, so this cost almost nothing |
| **No file uploads** | No viruses or harmful files | Students can't attach letters or evidence | Students can describe documents and hand them in another way |
| **Deactivate users, never delete them** | The audit log stays complete | Personal data stays longer than it might | The university's retention policy should decide when old accounts are removed (ER5) |
| **SQLite** | No database server to set up or secure | One write at a time, and no links across the two files | Fine for one support service. Because we used SQLAlchemy, moving to PostgreSQL is a settings change |

## 6.4 Ethics and law

- **Special category data.** Health and disability details are "special category" data under UK GDPR (Article 9). They need a clear legal reason and extra protection. We give them the strongest controls in the app: encryption, case checks, staff notes kept apart, and admins who can't see the text.
- **A data protection impact assessment (DPIA)** is needed before the service goes live. UK GDPR (Article 35) asks for one when processing is likely to be high risk, which includes large amounts of special category data. Our STRIDE table and data sensitivity table are a good start for it.
- **Being open about data use.** The privacy page says what we store, why, who can see it, how long we keep it and what rights students have (ER4). Students can always see their case status and who is handling it (ER9).
- **Balance of power.** Staff decide what happens to a student's request, and students can't see staff notes. Students can still ask for all their data under UK GDPR (a subject access request), and that can include staff notes. So staff must write notes that are factual and fair. The audit log also lets the service check that staff only open the cases given to them (ER8).
- **Only the data we need.** We don't collect home addresses, dates of birth or phone numbers (ER1), and there are no file uploads.
- **Student safety.** The app is not an emergency service, so every request form shows a banner with emergency numbers (ER6).
- **Access for everyone.** Labelled fields, a "skip to main content" link, keyboard use and readable colours (ER7). A full accessibility check with a screen reader is still needed.
- **Honest demo data.** All demo people and cases are invented, so no real student's data was used to build or test the app.

## 6.5 Secure coding standards

We checked the app against the **OWASP Top 10 (2021)**, a widely used list of the most common web security risks.

| OWASP risk | How the app deals with it |
|---|---|
| A01 Broken access control | Role check on every page; case check on every case page; "not found" for other people's cases |
| A02 Cryptographic failures | Argon2 for passwords; Fernet for sensitive text; HTTPS-only cookies and HSTS in production |
| A03 Injection | SQLAlchemy only, never SQL built from text; Jinja2 escaping; CSP |
| A04 Insecure design | Threat model and trust boundaries done before the code; status rules in one place |
| A05 Security misconfiguration | Debug off and demo data blocked in production; security headers; keys outside the code |
| A06 Vulnerable and outdated components | Pinned library versions; pip-audit found no known problems |
| A07 Identification and authentication failures | Same message for any failed login; lockout; login limit; session timeout |
| A09 Security logging and monitoring failures | Audit log of logins, failed logins, lockouts, staff case views and every change |

A08 (software and data integrity) and A10 (server-side request forgery) mostly don't apply: the app installs nothing at run time and never fetches other websites.

## 6.6 What could come next

1. **Single sign-on with two-factor login**, using the university's own accounts. This also removes admin-set passwords.
2. **PostgreSQL** instead of SQLite, once more staff use it at the same time.
3. **A safer audit log:** copied to a separate log server that the app can only add to (T8).
4. **Shared login limits in Redis**, and limits on the forms too (T13).
5. **A key vault** for `FERNET_KEY` and `SECRET_KEY`.
6. **Email alerts** that only say "your case has been updated", never the case details.
7. **Monitoring:** alerts for many failed logins or locked accounts.
8. **A penetration test** by someone outside the project, and a screen-reader accessibility check.
9. **A data export for subject access requests**, and automatic deletion of archived cases after the retention period.

## 6.7 Looking back at the SSDLC

**What went well**
- **Threats first, code second.** The STRIDE table and trust boundaries were finished before the security code. So every control had a reason, and each feature branch already knew which checks it needed.
- **Tests with every feature.** Each feature branch included its own tests, so problems showed up the same day. Breaking the code on purpose in a copy showed the tests really catch mistakes.
- **Traceability as we went.** Filling in the traceability table during the build was much easier than doing it at the end, and it showed two missing tests (the start-up key check and the request-size limit), which we then added.
- **Scans before release.** bandit found two low-risk warnings. Fixing them led to a real improvement: demo data can no longer be added on a live system, and there is a safe `create-admin` command instead.

**What was hard**
- **Two databases** meant no links between users and cases inside the database, so those checks had to go in the code.
- **Testing logged-in pages** needed care: keeping one app context open for a whole test leaked the logged-in user from one request to the next, so the tests now open a context only when they need one.
- **Deployment came late.** Writing the deployment guide showed that, behind nginx, the app would see every visitor as nginx, so the login limit would count everyone together. We fixed it before release, but deployment should be part of the design from the start.

**What we would do differently:** plan the live set-up (HTTPS, proxy, keys, backups) during design, add a "change password" page from the start, and write the browser tests earlier, alongside each page.

## References

- Data Protection Act 2018, c. 12. https://www.legislation.gov.uk/ukpga/2018/12/contents
- OWASP Foundation. (2021). *OWASP Top 10:2021*. https://owasp.org/Top10/
- OWASP Foundation. (n.d.). *Password storage cheat sheet*. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- Regulation (EU) 2016/679 (UK GDPR), as retained in UK law. https://www.legislation.gov.uk/eur/2016/679/contents
- Shostack, A. (2014). *Threat modeling: Designing for security*. Wiley.
