# Healthcare Assistant - Project Design

## Project Overview

Healthcare Assistant is a Django REST Framework application that allows patients to securely manage their medical information and use AI to understand their medical documents in their preferred language.

---

# Technology Stack

- Backend: Django
- API Framework: Django REST Framework
- Database: PostgreSQL
- Authentication: JWT
- API Testing: Postman
- Version Control: Git

---

# Current Progress

## Milestone 1 (Completed)

### User Module

### Features

- User Registration
- Login
- JWT Authentication
- View Profile
- Update Profile
- Deactivate Account

### User Model

Fields

- first_name
- last_name
- dob
- gender
- email
- phone
- language_preference
- profile_picture

### APIs

POST /api/register/

POST /api/login/

GET /api/profile/

PATCH /api/profile/

POST /api/deactivate/

---

# Milestone 2

## Medical Document Module

### Objective

Allow authenticated patients to upload and manage medical documents.

Initially only image uploads are supported.

---

## Features

- Upload document
- View uploaded documents
- View one document
- Delete document (Future)

---

## MedicalDocument Table

Fields

- id
- user (ForeignKey → User)
- document_name
- document_type
- file
- uploaded_at

---

## Relationship

User

↓

MedicalDocument

One User

↓

Many Medical Documents

Each Medical Document belongs to exactly one User.

---

## Planned APIs

POST /api/documents/

Upload document

---

GET /api/documents/

List all uploaded documents of logged-in user

---

GET /api/documents/<id>/

Retrieve one uploaded document

---

DELETE /api/documents/<id>/

Delete uploaded document (Future)

---

# Future Modules

## OCR

Extract text from uploaded image.

---

## AI Processing

- Clean extracted text
- Understand prescription
- Generate structured output

---

## Translation

Translate extracted text into patient's preferred language.

---

## Voice Output

Generate speech in preferred language.

---

# Overall Application Flow

Patient

↓

Register

↓

Login

↓

JWT Authentication

↓

Upload Medical Document

↓

Store Image

↓

OCR

↓

AI Processing

↓

Translation

↓

Voice Output
