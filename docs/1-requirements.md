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
