# Healthcare Assistant - Project Design

> **Purpose**
>
> This document serves as the single source of truth for the backend design of the Healthcare Assistant project.
> It will be continuously updated as new requirements are discovered or existing requirements change.
>
> **Rule:** No Django implementation should be done until the relevant section of this document is reasonably finalized.

---

# Project Information

## Project Name

Healthcare Assistant

## Tech Stack

Backend
- Django
- Django REST Framework (Planned)
- PostgreSQL

Language
- Python

Version Control
- Git

Status
- 🚧 Under Development

---

# Project Overview

## Goal

> TBD

## Problem Statement

> TBD

## Scope

### Included

- Patient Registration
- Login
- Profile Management
- Language Preference
- Medical Document Upload
- CRUD APIs

### Excluded

> TBD

---

# Functional Requirements

## Confirmed Requirements

- [ ] Patient Registration
- [ ] Login
- [ ] Authentication
- [ ] Profile Management
- [ ] Medical Document Upload
- [ ] CRUD APIs
- [ ] Language Preference

## Pending Confirmation

- [ ] Doctor Module
- [ ] Appointment Module
- [ ] Admin Dashboard
- [ ] Notifications
- [ ] Email Verification
- [ ] Password Reset

---

# Non-Functional Requirements

Performance
- TBD

Security
- TBD

Scalability
- TBD

Availability
- TBD

---

# User Roles

## Confirmed

None yet.

## Possible Roles

- Patient
- Doctor
- Admin

Status

🚧 Pending Confirmation

---

# Entity Identification

This section lists every real-world object that the application stores.

| Entity | Status | Notes |
|---------|--------|------|
| User | Pending | |
| Patient | Pending | |
| Doctor | Pending | |
| MedicalDocument | Pending | |
| LanguagePreference | Pending | |
| Appointment | Pending | |

---

# Database Design

---

## Entity: User

### Purpose

TBD

### Fields

| Field | Type | Required | Unique | Notes |
|--------|------|----------|--------|------|

### Relationships

None

### Questions

-

---

## Entity: Patient

### Purpose

TBD

### Fields

| Field | Type | Required | Unique | Notes |
|--------|------|----------|--------|------|

### Relationships

None

### Questions

-

---

## Entity: MedicalDocument

### Purpose

TBD

### Fields

| Field | Type | Required | Unique | Notes |
|--------|------|----------|--------|------|

### Relationships

None

### Questions

-

---

# Relationship Design

Status

🚧 Draft

Diagram

TBD

---

# Business Rules

## Confirmed

None

## Pending

- Can one patient upload multiple documents?
- Can one patient have multiple profiles?
- Is phone number unique?
- Is email mandatory?
- Allowed document formats?
- Maximum upload size?

---

# Authentication Design

Status

🚧 Pending

Authentication Method

TBD

Authorization

TBD

---

# API Design

Status

🚧 Not Started

| Endpoint | Method | Status |
|----------|--------|--------|

---

# Folder Structure

Current

```text
HealthcareAssistant/
│
├── config/
├── my_app/
├── docs/
│   └── PROJECT_DESIGN.md
├── manage.py
└── requirements.txt
```

Future

```text
HealthcareAssistant/
│
├── config/
├── accounts/
├── patients/
├── documents/
├── common/
├── docs/
│   └── PROJECT_DESIGN.md
├── manage.py
└── requirements.txt
```

---

# Design Decisions

| Date | Decision | Reason |
|------|----------|--------|
| 2026-07-28 | Use Django | Team decision |
| 2026-07-28 | Use PostgreSQL | Team decision |
| 2026-07-28 | Use pip | Team consistency |

---

# Questions for Mentor

- TBD

---

# TODO

## High Priority

- [ ] Gather complete project requirements
- [ ] Identify all entities
- [ ] Design relationships
- [ ] Finalize database schema

## Medium Priority

- [ ] Design APIs
- [ ] Authentication flow
- [ ] Folder restructuring

## Low Priority

- [ ] Deployment planning
- [ ] Performance optimization

---

# Change Log

## 2026-07-28

- Initial project design document created.
