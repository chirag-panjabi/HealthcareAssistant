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

## Milestone 2 (Completed)

### Medical Document Module

### Features
- Upload medical document (JPG, PNG)
- View uploaded documents list
- View single document
- Delete uploaded document

---

## Milestone 3 (Completed)

### Gemini Multimodal Vision & Local Language Translation

### Features
- Multimodal OCR & handwriting extraction using Google Gemini API (`gemini-2.5-flash`)
- Plain-language clinical simplification for everyday patients
- Structured medicine schedule extraction (Morning, Afternoon, Night, Before/After food, Duration, Notes)
- Translation of explanations into local and rural languages (Hindi, Marathi, Gujarati, Bengali, Telugu, Tamil, Kannada, Malayalam, Punjabi, Bhojpuri, Odia, Assamese, Urdu, etc.)
- Dynamic language switcher with on-the-fly translation

### APIs
POST /api/documents/<id>/process/
- Triggers Gemini vision analysis and returns structured JSON + translated explanation.

POST /api/documents/<id>/translate/
- Translates existing explanation into a requested target language on-demand.

---

# Future Modules

## Voice Output (TTS)
Generate speech in patient's preferred language (Read aloud for elders / pharmacy counter).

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
