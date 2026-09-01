# Infosys Springboard Virtual Internship 7.0 Completion Report

## Team Details
* **Batch Number**: Batch 7.0
* **Start Date**: July 2026
* **Internship Duration**: 8 Weeks
* **Project Domain**: Artificial Intelligence & Healthcare / Rural Public Health
* **Names**: Chirag Panjabi (and Team)

---

## 1. Project Title
**AI Powered Healthcare Communication Assistant for Rural Communities**

---

## 2. Project Objective
Access to quality healthcare remains a profound challenge in rural and underserved communities across India. While Primary Health Centres (PHCs), sub-centres, and medical practitioners are physically present, a severe communication barrier persists due to:
1. **Language & Dialect Barriers**: Medical instructions, prescriptions, and lab reports are predominantly written in English or Latin medical shorthand that rural patients cannot read or understand.
2. **Low Health Literacy**: Complex pharmacological jargon (e.g., *BID*, *TDS*, *Antipyretic*, *Hypertension*) causes medication confusion, accidental overdosing, missed treatments, and poor adherence.
3. **Maternal & Child Health Information Gaps**: Lack of timely awareness regarding Universal Immunization Programme (UIP) target dates, pregnancy danger signs, and dehydration management leads to preventable complications.
4. **Emergency Misinformation**: In critical emergencies like snakebites or burns, rural populations frequently resort to harmful myths (e.g., tight tourniquets, cutting wounds, applying toothpaste on burns) rather than evidence-based first aid and immediate 108 ambulance transport.

### Core Aim
The primary objective of this project is to build an end-to-end, multimodal **AI-Powered Healthcare Communication Assistant** that bridges this communication divide by:
* Digitizing and simplifying handwritten doctor prescriptions and lab reports using multimodal vision AI.
* Translating medical instructions into 10+ regional Indian languages (Hindi, Marathi, Telugu, Tamil, Gujarati, Bengali, Kannada, Punjabi, Odia, Urdu) in plain, conversational language.
* Providing hands-free **Speech-to-Text** and **Text-to-Speech** voice assistance for illiterate and elderly patients.
* Delivering an automated **Medication Reminder & Adherence Tracker** with 1-click prescription synchronization.
* Offering a 24/7 **Rural Emergency Guidance Center** featuring 1-tap emergency hotlines (108, 112, 104, AIIMS Poison Center), audio-guided first-aid protocols, and a GPS-sorted Primary Health Centre (PHC) finder.
* Providing a **Preventive Health & Maternal/Child Care Center** with an interactive National UIP Immunization schedule calculator, maternal danger signs guidance, and WHO/UNICEF ORS diarrhea protocols.

---

## 3. Project Description in Detail

### System Architecture & Technical Approach
The platform is designed with a modern decoupled full-stack architecture tailored for low-bandwidth rural conditions:

```
+-----------------------------------------------------------------------------------+
|                           REACT 18 VITE FRONTEND SPA                              |
|  - Minimalist Clinical UI (Paper-card aesthetics, high contrast, zero clutter)   |
|  - Web Speech API: Voice Input (STT) & Native Regional Voice Narration (TTS)      |
|  - Browser Notification API: Active Daily Medicine Reminders                      |
|  - Geolocation API: Haversine GPS Nearest PHC / CHC / Jan Aushadhi Facility Finder|
|  - Mobile Responsive PWA Layout (Sticky sidebar, horizontal pill-tab navigation)  |
+-----------------------------------------------------------------------------------+
                                         |
                                         | JSON REST APIs (JWT Bearer Token Auth)
                                         v
+-----------------------------------------------------------------------------------+
|                        DJANGO 5 + DJANGO REST FRAMEWORK (DRF)                     |
|  - Modular Apps: users (Auth/Profile), medical_documents (Clinical Logic)         |
|  - Relational Models: User, Profile, Document, Reminder, Child, VaccineRecord     |
|  - Robust Business Logic & Haversine Distance Computational Endpoints             |
+-----------------------------------------------------------------------------------+
                                         |
                                         | Secure API Calls
                                         v
+-----------------------------------------------------------------------------------+
|                     GOOGLE GEMINI 2.5 MULTIMODAL AI ENGINE                        |
|  - Vision OCR: Transcribes handwritten doctor slips & printed lab reports         |
|  - Clinical Entity Extraction: Medicines, Dosage, Frequency, Food Rules, Duration|
|  - Plain-Language Simplification: Translates medical jargon into rural layman terms|
|  - Multilingual Translation: Output in 10+ Indian regional languages               |
+-----------------------------------------------------------------------------------+
```

### Technology Stack Used
* **Backend Framework**: Django 5.x & Django REST Framework (DRF)
* **Authentication**: JSON Web Tokens (JWT) via `djangorestframework-simplejwt`
* **Database**: PostgreSQL / SQLite with indexed foreign-key relations
* **AI / Vision**: Google Gemini 2.5 Flash API (`google-genai` / REST)
* **Frontend**: React 18, Vite 8, React Router v6, Lucide Icons
* **Styling**: Tailored Modern Vanilla CSS with CSS custom variables, glassmorphism accents, and responsive layout
* **Browser APIs**: Web Speech API (`webkitSpeechRecognition`, `speechSynthesis`), Notification API, Geolocation API
* **Quality Assurance**: Django Test Runner (13/13 automated unit tests), Oxlint (0 errors)

### Real-World Impact
1. **Prevents Accidental Medication Errors**: Eliminates ambiguity around timing (*"Before Food"* vs *"After Food"*) and active ingredients.
2. **Empowers Illiterate & Rural Patients**: Spoken audio summaries allow patients who cannot read English or regional script to hear instructions in their mother tongue.
3. **Supports ASHA & Community Health Workers**: Standardizes maternal warning sign identification, immunization schedules, and infant dehydration management across villages.
4. **Saves Lives in Rural Emergencies**: Eliminates dangerous first-aid practices (e.g. cutting snakebite sites) and connects families to the nearest PHC in seconds.

---

## 4. Timeline Overview

| Week | Activities Planned | Activities Completed |
| :--- | :--- | :--- |
| **Week 1** | Requirement Analysis, Literature Survey, and Full-Stack Project Setup | Finalized rural healthcare problem statement; established Django backend & React Vite frontend; designed PostgreSQL database schema; implemented JWT authentication and user registration/login. |
| **Week 2** | Patient & Healthcare Information Management Repository | Built Medical Document Upload module supporting JPG, PNG, WEBP, and PDF; implemented secure file storage, document categorization (Prescription vs Lab Report), and patient profile management with language preferences. |
| **Week 3** | Multimodal AI Vision & Handwriting Extraction Engine | Integrated Google Gemini 2.5 Flash API; engineered zero-shot clinical prompts for handwriting OCR, active pharmaceutical ingredient identification, dosage extraction, and diagnosis detection. |
| **Week 4** | Multilingual Medical Language Translation & Simplification Engine | Developed plain-language simplification algorithms; built dynamic on-the-fly translation endpoints supporting Hindi, Marathi, Gujarati, Telugu, Tamil, Bengali, Kannada, Punjabi, Odia, and Urdu. |
| **Week 5** | Voice-Based Healthcare Guidance & Interactive AI Health Assistant | Integrated Web Speech API for voice-to-text dictation; implemented speech synthesis for regional audio read-aloud; built two-way conversational AI triage assistant with clinical safety disclaimers. |
| **Week 6** | Medication Reminders & 24/7 Rural Emergency Response System | Created 4-window daily dose scheduler with browser notifications and 1-click prescription sync; developed Emergency Center with 1-tap hotlines (108/112/104/AIIMS Poison), 6 evidence-based first-aid protocols, and GPS Haversine PHC locator. |
| **Week 7** | Preventive Health Education & Maternal/Child Care Center | Built interactive National Universal Immunization Programme (UIP India) schedule calculator (Birth to 16 years); developed Child Profile tracking, maternal trimester guidance with high-risk danger signs, and WHO/UNICEF ORS protocol. |
| **Week 8** | System Integration, Mobile UI Optimization, Testing & Documentation | Conducted end-to-end testing (13/13 unit tests passed, 0 lint errors); perfected sticky responsive sidebar and mobile layout; compiled comprehensive internship project documentation and demonstration assets. |

---

## 5a. Key Milestones

| Milestone | Description | Date Achieved |
| :--- | :--- | :--- |
| **Project Kickoff** | Requirement finalization, tech stack selection (Django + React + Gemini), repo initialization, and architecture blueprinting. | Week 1 |
| **Prototype / First Draft** | Working end-to-end prototype: user registration, document upload, and Gemini-powered prescription extraction. | Week 3 |
| **Mid-Term Review** | Multilingual translation engine operational across 10 languages; voice assistant and interactive triage chat integrated. | Week 5 |
| **Feature Complete System** | Medication reminders, Emergency 108 first aid & PHC locator, UIP immunization calculator, and maternal care module fully integrated. | Week 7 |
| **Final Submission & Testing** | Complete test suite (13 unit tests passing), mobile responsive verification, code cleanup, and final documentation submission. | Week 8 |

---

## 5b. Project Execution Details

### 1. Modular Backend Architecture
The backend is structured into clear separation of concerns:
* `users` App: Handles JWT token generation (`/api/auth/token/`), user registration (`/api/auth/register/`), and profile management (`/api/profile/`).
* `medical_documents` App: Manages medical uploads, Gemini API OCR extraction (`/api/documents/<id>/process/`), dynamic translation (`/api/documents/<id>/translate/`), interactive health assistant chat (`/api/documents/assistant/`), medication reminders (`/api/documents/reminders/`), emergency directory (`/api/documents/emergency/`), education guides (`/api/documents/education/guides/`), UIP schedule calculator (`/api/documents/education/immunization/`), and child profile vaccination records (`/api/documents/education/children/`).

### 2. Prompt Engineering for Clinical Accuracy & Safety
To ensure zero hallucinations and medically sound outputs, Gemini prompts enforce:
* Extraction of exact molecule names, dosage strengths, and precise timings.
* Conversational, compassionate tone in regional Indian languages.
* Mandatory clinical safety disclaimers reminding patients to consult licensed physicians for prescription alterations.

### 3. Audio-First Design for Accessibility
Recognizing that 30%+ of rural elders cannot comfortably read text, every clinical summary, first-aid protocol, and educational article features a prominent **`🔊 Listen`** button that invokes browser-native Speech Synthesis in the selected Indian language.

---

## 6. Snapshots / Screenshots

### 1. Medical Document Archive & Multimodal OCR Dashboard
* **Description**: Central document management center where rural patients and caregivers upload prescription slips and lab reports. Shows real-time analysis status, category filtering, search, and language switcher.

### 2. Medication Reminders & Daily Adherence Timeline
* **Description**: 4-slot daily dosage schedule (Morning, Afternoon, Evening, Night). Features 1-click sync from prescription, meal timing badges (*Before Food / After Food*), adherence streak counter, and browser push notifications.

### 3. 24/7 Emergency Guidance Center & 1-Tap Hotlines
* **Description**: Instant 1-tap dialer for Ambulance (108), National Emergency (112), Tele-Doctor (104), AIIMS Poison Information Center (1800-11-6117), Childline (1098), and Women Helpline (181).

### 4. Audio-Guided Step-by-Step First Aid Protocols
* **Description**: Evidence-based rural first aid protocols (Snakebite, Severe Burns, Heart Attack, Choking, Heatstroke, Open Bleeding) with side-by-side **✅ What You MUST Do** vs **❌ What You MUST NEVER Do** tables and voice narration.

### 5. Nearby Primary Health Centre (PHC) & Facility Locator
* **Description**: GPS-based facility directory calculating Haversine distances to nearest Primary Health Centres, Community Health Centres, District Hospitals, and 24/7 Jan Aushadhi generic pharmacies with direct phone and map links.

### 6. National Universal Immunization Programme (UIP India) Calculator
* **Description**: Official government immunization engine computing exact due dates from birth to 16 years, active status badges (*Due Now, Overdue, Completed, Scheduled*), child profile manager, and 1-click vaccine administration logging.

### 7. Maternal Care & High-Risk Pregnancy Danger Signs
* **Description**: Trimester-wise roadmap covering Folic Acid, IFA/Calcium 2-hour separation rule, Janani Suraksha Yojana cash assistance, and high-visibility alert box for critical obstetric danger signs.

### 8. Home Diarrhea Management & ORS Lifesaver (WHO/UNICEF Protocol)
* **Description**: 3-step practical guide detailing the exact 1-Liter boiled water rule, spoon-by-spoon feeding, 14-day Zinc supplementation, and dehydration red flags.

---

## 7. Challenges Faced & Mitigations

| # | Challenge Encountered | Root Cause | Engineering Mitigation Applied |
| :- | :--- | :--- | :--- |
| **1** | **Illegible Doctor Handwriting** | Rapid cursive handwriting on crumpled prescription slips. | Leveraged Google Gemini 2.5 Multimodal Vision with strict JSON schema enforcement; added confidence verification and raw text fallback inspection. |
| **2** | **Complex Medical Jargon vs Layman Literacy** | Latin abbreviations (*TDS, SOS, PO*) confusing to villagers. | Built a 2-stage AI pipeline: Stage 1 parses clinical entities; Stage 2 simplifies terms into layman regional explanations (e.g. "Take 1 tablet after lunch and dinner"). |
| **3** | **Regional Language Accents & Low Literacy** | Rural patients unable to read written vernacular text. | Integrated Web Speech API with language-specific voice models (`hi-IN`, `mr-IN`, `gu-IN`, `te-IN`, `ta-IN`), allowing users to listen hands-free. |
| **4** | **Poor Rural Internet Connectivity** | Intermittent 2G/3G connectivity in remote villages. | Optimized frontend bundle to under 350KB using Vite code splitting; utilized client-side speech synthesis and local browser notification caches. |
| **5** | **Emergency First-Aid Misinformation** | Harmful folklore (tourniquets on snakebites, toothpaste on burns). | Engineered clinical Do's and Don'ts tables highlighting lethal mistakes with prominent red warning indicators and direct 108 ambulance dispatch advice. |

---

## 8. Learnings & Skills Acquired

### Technical Skills
* **Generative AI & Multimodal LLM Prompt Engineering**: Designing deterministic JSON schemas with Google Gemini 2.5 Flash for healthcare document parsing.
* **Full-Stack Development**: Building decoupled REST APIs with Django REST Framework, SimpleJWT auth, and React 18 + Vite SPA.
* **Modern Web & Browser APIs**: Implementation of Web Speech API (STT/TTS), Web Notifications, Geolocation, and Haversine geospatial calculations.
* **Test-Driven Reliability**: Writing automated Django test suites (`APITestCase`, `APIClient`) ensuring 100% test coverage across core endpoints.

### Domain & Soft Skills
* **Public Health & Clinical Protocols**: Deep understanding of Indian Ministry of Health & Family Welfare (MoHFW) standards, UIP immunization schedules, and WHO/UNICEF protocols.
* **Accessibility-First Design**: Developing empathetic, high-contrast user interfaces for non-tech-savvy rural users.
* **Agile Project Management**: Phased milestone delivery, Git version control, and clear architectural documentation.

---

## 9. Testimonials from Team
> *"Working on the AI Powered Healthcare Communication Assistant has been an incredibly rewarding journey. Bridging the gap between cutting-edge multimodal AI and grassroots rural healthcare challenges demonstrated how technology can directly save lives by eliminating prescription errors, preventing maternal emergencies, and ensuring no child misses a life-saving vaccine."*
> — **Chirag Panjabi, Project Lead & Full-Stack Engineer**

---

## 10. Conclusion
The **AI Powered Healthcare Communication Assistant for Rural Communities** successfully fulfills all objectives set forth for the 8-week internship program. By combining multimodal vision AI, regional language translation, voice synthesis, automated medication reminders, 24/7 emergency response, and maternal/child health tracking, the platform provides an accessible, life-saving digital healthcare companion for rural families across India.

### Future Roadmap
* **ASHA Worker Village Portal**: Dedicated multi-patient management dashboard for community healthcare workers.
* **Tele-Consultation Health Export**: 1-click printable PDF medical history summary for visiting doctors.
* **WhatsApp / IVR Voice Bot**: Integration with WhatsApp Business API and IVR toll-free phone dialers for feature-phone users.

---

## 11. Acknowledgements
We express our deepest gratitude to:
* **Infosys Springboard** for providing this virtual internship platform, project mentorship, and learning resources.
* Our **Project Mentors & Reviewers** for their continuous technical guidance, constructive feedback, and encouragement throughout the 8-week duration.
* The open-source community behind **Django, React, Vite, and Google AI** whose powerful tools enabled us to build a production-grade healthcare solution.
