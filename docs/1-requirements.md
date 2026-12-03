# 1. Requirements

This document explains what the Student Support Case Management System must do, and who it is for.

## 1.1 The problem

The university's Student Support Service helps students with wellbeing, academic, financial, disability and accommodation issues. Today it uses email and spreadsheets. This causes three problems:

- **Security:** sensitive details sit in inboxes and shared files.
- **No audit trail:** nobody can tell who changed a case, or when.
- **Inconsistency:** each case is handled differently.

The new system lets students send support requests online, and lets staff manage those cases safely in one place.

## 1.2 Business goals

| ID | Goal | From the scenario |
|---|---|---|
| BR1 | Replace email and spreadsheets with one system for support requests. | "relies on email and spreadsheets" |
| BR2 | Keep students' personal and sensitive information safe. | "leading to security concerns" |
| BR3 | Record who did what, and when, on every case. | "poor auditing" |
| BR4 | Handle every case the same way, from request to closure. | "inconsistent case management" |
| BR5 | Help students ask for support easily and follow its progress. | "allows students to submit support requests" |
| BR6 | Let managers oversee user accounts and cases. | "how administrators manage records, users, and system oversight" |

## 1.3 Stakeholders

| Who | What they need |
|---|---|
| Students | Ask for help easily and privately. See what is happening with their request. |
| Support staff | See the cases they are responsible for. Update them. Keep private notes. |
| Administrators (service managers) | Manage user accounts. Give each case to the right staff member. Check the audit log. |
| Data protection officer | Personal data is handled lawfully and kept safe. |
| IT team | A system that is easy to set up, back up and keep updated. |

## 1.4 User stories

**Students**

| ID | As a student, I want to… | So that… |
|---|---|---|
| S1 | submit a support request online | I can get help without sending emails |
| S2 | see my requests and their status | I know what is happening |
| S3 | change or withdraw a request before anyone starts on it | I can fix mistakes or cancel |
| S4 | reply when staff ask me for more information | my case can move forward |
| S5 | know who can see my information | I feel safe asking for help |

**Support staff**

| ID | As a staff member, I want to… | So that… |
|---|---|---|
| ST1 | see the cases assigned to me, filtered by status | I know what to work on |
| ST2 | read a student's request and messages | I understand the problem |
| ST3 | change a case's status and priority | progress is clear to everyone |
| ST4 | message the student | I can ask for more information |
| ST5 | add private notes the student cannot see | I can record my work honestly |

**Administrators**

| ID | As an admin, I want to… | So that… |
|---|---|---|
| A1 | create user accounts and give each one a role | the right people get the right access |
| A2 | deactivate accounts of people who have left | old accounts can't be misused |
| A3 | assign new cases to staff without reading private details | cases reach the right person, and privacy is kept |
| A4 | archive closed cases | lists stay short and old cases are read-only |
| A5 | see a log of important actions | I can check who did what |

## 1.5 Functional requirements

| ID | The system must… | From | Done when |
|---|---|---|---|
| FR1 | let users log in with email and password, and log out | BR2 | the right password opens the user's home page; logging out ends the session |
| FR2 | show each user only the pages for their role | BR2, BR6 | a student cannot open staff or admin pages |
| FR3 | let a student submit a request with a category, a description and an "urgent" option | S1, BR1, BR5 | the request appears in the student's list with status New |
| FR4 | show a student their own requests and each one's status | S2, BR5 | the list shows only that student's requests |
| FR5 | let a student edit or withdraw a request while it is New | S3 | after New, the edit and withdraw options are gone |
| FR6 | let a student reply to a case that is Awaiting Student | S4 | the reply is saved and the status goes back to In Progress |
| FR7 | show staff the cases assigned to them, with a status filter | ST1 | staff see only their own cases |
| FR8 | let staff open a case and read its messages and notes | ST2 | the case page shows the request, messages and notes |
| FR9 | let staff change status and priority, following fixed status rules | ST3, BR4 | a blocked change (e.g. New → Closed) is refused |
| FR10 | let staff send messages to the student | ST4 | the student sees the message on their case |
| FR11 | let staff add private notes | ST5 | notes never appear on student pages |
| FR12 | let admins create users, set roles, and activate or deactivate accounts | A1, A2, BR6 | a deactivated user cannot log in |
| FR13 | let admins assign New cases to staff, showing only basic case details | A3, BR4 | the assign page shows no description |
| FR14 | let admins archive closed cases | A4 | archived cases are read-only and hidden from lists |
| FR15 | record important actions in an audit log that admins can read | A5, BR3 | each create, update, delete and login adds a log entry |
| FR16 | show a privacy page, and an emergency contacts banner on the request form | S5 | both are visible to students |

**Case statuses** (from the scenario): New → In Progress → Awaiting Student → In Progress → Closed. Staff can reopen a closed case.

## 1.6 Who can do what with the data

| Data | Create | View | Update | Delete or archive |
|---|---|---|---|---|
| Support request | Student | Student (own), staff (assigned), admin (basic details only) | Student (while New); staff (status, priority) | Student withdraws (while New); admin archives (when Closed) |
| Messages | Student, staff | Student (own case), staff (assigned) | – | – |
| Staff notes | Staff | Staff (assigned) | – | – |
| User accounts | Admin | Admin | Admin | Admin deactivates (never deletes) |
| Audit log | The system | Admin | – | – |

## 1.7 How sensitive the data is

| Level | Meaning |
|---|---|
| **Secret** | Nobody should be able to read it, not even admins. |
| **Highly sensitive** | Can reveal health, disability, money or personal problems. UK GDPR treats health data as "special category" data. |
| **Confidential** | Personal data that identifies a student. |
| **Internal** | Harmless on its own. Fine for anyone involved in the case. |

| Data | Level | Who may see it | Why |
|---|---|---|---|
| Student ID | Confidential | The student, assigned staff, admins | Identifies a person |
| Student name | Confidential | The student, assigned staff, admins | Personal data |
| Email \* | Confidential | The user, admins | Personal data, used to log in |
| Course | Confidential | The student, assigned staff, admins | Personal data |
| Support request ID | Internal | Anyone who can see the case | Means nothing on its own |
| Support category | Highly sensitive | The student, assigned staff, admins | "Disability" or "Wellbeing" hints at health. Admins see it only to pick the right staff member |
| Request description | Highly sensitive | The student, assigned staff | May describe health, disability, money or family problems. **Encrypted** |
| Messages \* | Highly sensitive | The student, assigned staff | Same as the description. **Encrypted** |
| Internal staff notes | Highly sensitive | Assigned staff only | Staff opinions and private details. Never shown to the student. **Encrypted** |
| Priority (Normal / Urgent) \* | Confidential | The student, staff, admins | "Urgent" can mean a student is at risk |
| Case status, submission date, last updated date | Internal | The student, assigned staff, admins | Needed to follow progress |
| Assigned support | Internal | The student, staff, admins | The student should know who is helping them |
| Role, active or inactive \* | Internal | Admins | Controls who can do what |
| Password \* | Secret | Nobody: only a hash is stored | A stolen hash can't easily be turned back into the password |
| Audit log entries \* | Confidential | Admins only | Shows who did what. Never contains case text |

\* Added by us. Not in the scenario's list.

## 1.8 Security requirements

Each security requirement comes from a business goal (BR), a functional requirement (FR) or a row in the table above. The last column shows what it protects: **C**onfidentiality (only the right people see data), **I**ntegrity (data is correct and not changed wrongly) or **A**vailability (the system keeps working).

| ID | The system must… | Comes from | C / I / A |
|---|---|---|---|
| SR1 | store passwords only as strong hashes (Argon2), and require at least 12 characters | FR1, BR2, password row | C |
| SR2 | lock an account for 15 minutes after 5 failed logins, and limit how fast anyone can try to log in | FR1, BR2 | C, A |
| SR3 | show the same message for a wrong email and a wrong password | FR1 | C |
| SR4 | end a session after 30 minutes without activity, and protect the session cookie | FR1, BR2 | C |
| SR5 | check the user's role on every page | FR2, BR6 | C, I |
| SR6 | check on every case page that the user owns the case or is assigned to it, and show "not found" if not | FR4, FR8, description row | C, I |
| SR7 | never show staff notes to students, and never show case text to admins | FR11, FR13, staff notes row | C |
| SR8 | encrypt descriptions, messages and staff notes in the database | BR2, description, messages and staff notes rows | C |
| SR9 | keep login data in a separate database from case data | BR2, password row | C |
| SR10 | protect every form against CSRF (a fake form on another website acting as the user), and change data only through POST requests | FR3, FR5, FR6, FR9 – FR14 | I |
| SR11 | check all form input on the server: allowed values, maximum lengths, maximum request size | FR3, FR5, FR6, FR10, FR11 | I, A |
| SR12 | never build database queries from user text (stops SQL injection) | Every FR that saves data | I, C |
| SR13 | show user text safely, so hidden scripts can't run (stops XSS) | Description and messages rows | I, C |
| SR14 | write every login, staff case view, create, update and delete to an audit log, with no page to edit or delete it | BR3, FR15 | I |
| SR15 | allow only the status changes in the status rules | BR4, FR9 | I |
| SR16 | deactivate users instead of deleting them, so the audit log stays complete | BR3, FR12 | I |
| SR17 | keep secret keys out of the code and out of git | BR2 | C |
| SR18 | show friendly error pages without internal details | BR2 | C |
| SR19 | allow the databases to be backed up and restored (see the deployment guide) | BR1, BR5 | A |

## 1.9 Ethical and legal requirements

The system follows UK GDPR and the Data Protection Act 2018.

| ID | Requirement | Why |
|---|---|---|
| ER1 | Collect only the data the service needs (for example, no home address or date of birth). | Data minimisation |
| ER2 | Use the data only for student support. | Purpose limitation |
| ER3 | Give health and disability details extra protection (SR7, SR8). | They are special category data |
| ER4 | Explain on a privacy page what is stored, why, who can see it and how long it is kept. | Transparency |
| ER5 | Don't keep cases for ever: archived cases follow the university's retention policy. | Storage limitation |
| ER6 | Show a banner on the request form saying this is not an emergency service, with emergency contacts. | Student safety |
| ER7 | Make pages usable by everyone: labelled fields, readable colours, keyboard use. | Universities must make their websites accessible (Public Sector Bodies Accessibility Regulations 2018) |
| ER8 | Staff open only the cases assigned to them, and the audit log makes this checkable. | Confidentiality and accountability |
| ER9 | Students can see their case status and who is handling it. | Fairness and transparency |

## 1.10 Out of scope and assumptions

**Out of scope**

| Feature | Why not |
|---|---|
| Login with university accounts (single sign-on) | Needs the university's own systems. Admins create accounts instead. |
| Email or text alerts | Not needed to manage cases, and they would send sensitive data outside the system. |
| File uploads | Not needed, and uploaded files can carry viruses. |
| A mobile app | The website works on phones. |

**Assumptions**

- There is one university and one support service.
- Admins create all accounts. In real use, they would come from the student records system.
- The university sets how long archived cases are kept.
- In real use, the system runs over HTTPS (see the deployment guide).
