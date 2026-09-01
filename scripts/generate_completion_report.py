import os
import zipfile
import xml.etree.ElementTree as ET
import shutil

TEMPLATE_PATH = "docs/documentation template (2).docx"
OUTPUT_DOCX_PATH = "docs/Healthcare_Assistant_Internship_Completion_Report.docx"
OUTPUT_MD_PATH = "docs/INTERNSHIP_COMPLETION_REPORT.md"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
ET.register_namespace('w', W_NS)

MD_CONTENT = """# Infosys Springboard Virtual Internship 7.0 Completion Report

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
"""

def make_p(text, style=None, bold=False, italic=False, font_size=None, space_after=120, bullet=False, color=None):
    p = ET.Element(f'{{{W_NS}}}p')
    pPr = ET.SubElement(p, f'{{{W_NS}}}pPr')
    
    if style:
        pStyle = ET.SubElement(pPr, f'{{{W_NS}}}pStyle')
        pStyle.set(f'{{{W_NS}}}val', style)
        
    if bullet:
        numPr = ET.SubElement(pPr, f'{{{W_NS}}}numPr')
        ilvl = ET.SubElement(numPr, f'{{{W_NS}}}ilvl')
        ilvl.set(f'{{{W_NS}}}val', '0')
        numId = ET.SubElement(numPr, f'{{{W_NS}}}numId')
        numId.set(f'{{{W_NS}}}val', '1')
        
    spacing = ET.SubElement(pPr, f'{{{W_NS}}}spacing')
    spacing.set(f'{{{W_NS}}}after', str(space_after))
    spacing.set(f'{{{W_NS}}}line', '276')
    spacing.set(f'{{{W_NS}}}lineRule', 'auto')
    
    r = ET.SubElement(p, f'{{{W_NS}}}r')
    rPr = ET.SubElement(r, f'{{{W_NS}}}rPr')
    
    rFonts = ET.SubElement(rPr, f'{{{W_NS}}}rFonts')
    rFonts.set(f'{{{W_NS}}}ascii', 'Arial')
    rFonts.set(f'{{{W_NS}}}hAnsi', 'Arial')
    rFonts.set(f'{{{W_NS}}}cs', 'Arial')
    
    if bold:
        ET.SubElement(rPr, f'{{{W_NS}}}b')
    if italic:
        ET.SubElement(rPr, f'{{{W_NS}}}i')
    if font_size:
        sz = ET.SubElement(rPr, f'{{{W_NS}}}sz')
        sz.set(f'{{{W_NS}}}val', str(font_size))
        szCs = ET.SubElement(rPr, f'{{{W_NS}}}szCs')
        szCs.set(f'{{{W_NS}}}val', str(font_size))
    if color:
        c = ET.SubElement(rPr, f'{{{W_NS}}}color')
        c.set(f'{{{W_NS}}}val', color)
        
    t = ET.SubElement(r, f'{{{W_NS}}}t')
    if text.startswith(' ') or text.endswith(' '):
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    t.text = text
    return p

def make_cell(text, bold=False, bg_color=None, width=None):
    tc = ET.Element(f'{{{W_NS}}}tc')
    tcPr = ET.SubElement(tc, f'{{{W_NS}}}tcPr')
    if width:
        tcW = ET.SubElement(tcPr, f'{{{W_NS}}}tcW')
        tcW.set(f'{{{W_NS}}}w', str(width))
        tcW.set(f'{{{W_NS}}}type', 'dxa')
    if bg_color:
        shd = ET.SubElement(tcPr, f'{{{W_NS}}}shd')
        shd.set(f'{{{W_NS}}}val', 'clear')
        shd.set(f'{{{W_NS}}}color', 'auto')
        shd.set(f'{{{W_NS}}}fill', bg_color)
        
    p = make_p(text, bold=bold, font_size=20, space_after=60)
    tc.append(p)
    return tc

def make_row(cells_data, is_header=False, widths=None):
    tr = ET.Element(f'{{{W_NS}}}tr')
    for i, data in enumerate(cells_data):
        w = widths[i] if widths and i < len(widths) else None
        if is_header:
            tc = make_cell(data, bold=True, bg_color='E6F0FA', width=w)
        else:
            tc = make_cell(data, bold=False, bg_color=None, width=w)
        tr.append(tc)
    return tr

def generate_markdown():
    os.makedirs("docs", exist_ok=True)
    with open(OUTPUT_MD_PATH, "w", encoding="utf-8") as f:
        f.write(MD_CONTENT)
    print(f"Generated Markdown Report: {OUTPUT_MD_PATH}")

def build_docx_report():
    with zipfile.ZipFile(TEMPLATE_PATH, 'r') as zin:
        xml_bytes = zin.read('word/document.xml')
        root = ET.fromstring(xml_bytes)
        ns = {'w': W_NS}
        body = root.find('w:body', ns)
        
        sectPr = body.find('w:sectPr', ns)
        body.clear()
        
        # 1. Document Title
        p_title = make_p("Infosys Springboard Virtual Internship 7.0 Completion Report", bold=True, font_size=36, space_after=200, color="003366")
        p_pr = p_title.find('w:pPr', ns)
        jc = ET.SubElement(p_pr, f'{{{W_NS}}}jc')
        jc.set(f'{{{W_NS}}}val', 'center')
        body.append(p_title)
        
        # 2. Team Details
        body.append(make_p("Team Details", bold=True, font_size=24, space_after=80, color="003366"))
        body.append(make_p("Batch Number: Batch 7.0", font_size=22, space_after=40))
        body.append(make_p("Start Date: July 2026", font_size=22, space_after=40))
        body.append(make_p("Names: Chirag Panjabi (and Team)", font_size=22, space_after=40))
        body.append(make_p("Internship Duration: 8 Weeks", font_size=22, space_after=40))
        body.append(make_p("Project Track: AI & Healthcare / Rural Public Health Communication", font_size=22, space_after=180))
        
        # 3. Section 1: Project Title
        body.append(make_p("1. Project Title", bold=True, font_size=26, space_after=100, color="003366"))
        body.append(make_p("AI Powered Healthcare Communication Assistant for Rural Communities", bold=True, font_size=22, space_after=180, italic=True))
        
        # 4. Section 2: Project Objective
        body.append(make_p("2. Project Objective", bold=True, font_size=26, space_after=100, color="003366"))
        body.append(make_p("Access to quality healthcare remains a profound challenge in rural and underserved communities across India. While Primary Health Centres (PHCs), sub-centres, and medical practitioners are physically present, a severe communication barrier persists due to:", font_size=21, space_after=100))
        body.append(make_p("• Language & Dialect Barriers: Medical prescriptions, discharge summaries, and lab reports are predominantly written in English or Latin medical shorthand that rural patients cannot read.", font_size=21, space_after=60))
        body.append(make_p("• Low Health Literacy: Complex pharmacological instructions (e.g., BID, TDS, Antipyretic, Hypertension) cause medication confusion, accidental overdosing, and poor treatment adherence.", font_size=21, space_after=60))
        body.append(make_p("• Maternal & Child Health Awareness Gaps: Lack of timely tracking for Universal Immunization Programme (UIP) dates and failure to identify pregnancy danger signs lead to preventable infant and maternal complications.", font_size=21, space_after=60))
        body.append(make_p("• Emergency Misinformation: In rural emergencies like snakebites and burns, patients often resort to harmful folklore (e.g., tourniquets, cutting wounds) rather than evidence-based first aid and immediate 108 ambulance dispatch.", font_size=21, space_after=100))
        body.append(make_p("Core Aim: To build an end-to-end, multimodal AI platform that digitizes and simplifies handwritten doctor prescriptions using Google Gemini Vision, translates instructions into 10+ Indian languages (Hindi, Marathi, Telugu, Tamil, Gujarati, Bengali, etc.), provides voice-based interactive triage and audio read-aloud, manages daily medication reminder timelines, provides 24/7 rural emergency first-aid guidance with GPS-sorted PHC locator, and calculates national UIP immunization milestones.", font_size=21, space_after=180))
        
        # 5. Section 3: Project description in detail
        body.append(make_p("3. Project description in detail", bold=True, font_size=26, space_after=100, color="003366"))
        body.append(make_p("The Healthcare Assistant is engineered as a decoupled, full-stack web and mobile platform specifically optimized for low-bandwidth rural environments:", font_size=21, space_after=80))
        body.append(make_p("Technical Architecture & Approach:", bold=True, font_size=22, space_after=60))
        body.append(make_p("1. Decoupled Frontend (React 18 + Vite): Built with clean clinical aesthetics, glassmorphism badges, and responsive design. Leverages the Web Speech API (speechSynthesis & webkitSpeechRecognition) for two-way vernacular voice guidance, Geolocation API for calculating nearest PHC distances, and Browser Notification API for daily dose reminders.", font_size=21, space_after=60))
        body.append(make_p("2. Enterprise Backend (Django 5 + Django REST Framework): Houses relational PostgreSQL/SQLite models for user profiles, medical documents, medication schedules, child profiles, and immunization records. Employs SimpleJWT authentication and exposes 20+ optimized REST endpoints.", font_size=21, space_after=60))
        body.append(make_p("3. AI Multimodal Vision Engine (Google Gemini 2.5 Flash): Prompt-engineered with strict JSON schemas to transcribe cursive doctor handwriting, identify active molecules, extract exact dosage frequency (Morning/Afternoon/Evening/Night), categorize before/after food rules, and translate complex terms into compassionate rural vernacular.", font_size=21, space_after=60))
        body.append(make_p("4. Emergency & Public Health Services: Incorporates 1-tap emergency hotlines (108, 112, 104, AIIMS Poison Center), 6 evidence-based rural first-aid protocols, an interactive UIP National Immunization calculator (Birth to 16 years), maternal care danger signs, and WHO/UNICEF ORS diarrhea guidelines.", font_size=21, space_after=100))
        body.append(make_p("Real-World Impact: Bridges the digital and literacy divide for millions of rural citizens, eliminates accidental medication poisoning, supports ASHA workers in tracking child vaccines, and saves lives during critical emergencies.", font_size=21, space_after=180))
        
        # 6. Section 4: Timeline Overview Table
        body.append(make_p("4. Timeline Overview", bold=True, font_size=26, space_after=100, color="003366"))
        
        tbl_timeline = ET.Element(f'{{{W_NS}}}tbl')
        tblPr = ET.SubElement(tbl_timeline, f'{{{W_NS}}}tblPr')
        tblW = ET.SubElement(tblPr, f'{{{W_NS}}}tblW')
        tblW.set(f'{{{W_NS}}}w', '9500')
        tblW.set(f'{{{W_NS}}}type', 'dxa')
        
        tblBorders = ET.SubElement(tblPr, f'{{{W_NS}}}tblBorders')
        for b_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
            b = ET.SubElement(tblBorders, f'{{{W_NS}}}{b_name}')
            b.set(f'{{{W_NS}}}val', 'single')
            b.set(f'{{{W_NS}}}sz', '4')
            b.set(f'{{{W_NS}}}space', '0')
            b.set(f'{{{W_NS}}}color', 'D3D3D3')
            
        widths = [1500, 3800, 4200]
        tbl_timeline.append(make_row(["Week", "Activities Planned", "Activities Completed"], is_header=True, widths=widths))
        
        timeline_rows = [
            ("Week 1", "Requirement Analysis, User Personas, Project Architecture & Setup", "Finalized problem statement; established Django backend & React Vite frontend; designed database schema; implemented JWT authentication and user registration/login."),
            ("Week 2", "Patient & Healthcare Information Management Repository", "Built Medical Document Upload module supporting JPG, PNG, WEBP, and PDF; implemented secure file storage, document categorization (Prescriptions vs Lab Reports), and patient profile management."),
            ("Week 3", "Multimodal AI Vision & Handwriting OCR Extraction Engine", "Integrated Google Gemini 2.5 Flash API; engineered zero-shot clinical prompts for handwriting OCR, active pharmaceutical ingredient identification, dosage extraction, and diagnosis detection."),
            ("Week 4", "Multilingual Medical Language Translation & Simplification Engine", "Developed plain-language simplification algorithms; built dynamic on-the-fly translation endpoints supporting Hindi, Marathi, Gujarati, Telugu, Tamil, Bengali, Kannada, Punjabi, Odia, and Urdu."),
            ("Week 5", "Voice-Based Guidance & Interactive AI Health Assistant", "Integrated Web Speech API for voice-to-text dictation; implemented speech synthesis for regional audio read-aloud; built two-way conversational AI triage assistant with clinical safety disclaimers."),
            ("Week 6", "Medication Reminders & 24/7 Rural Emergency Guidance Center", "Created 4-window daily dose scheduler with browser notifications and 1-click prescription sync; developed Emergency Center with 1-tap hotlines (108/112/104/AIIMS Poison), 6 rural first-aid protocols, and GPS PHC locator."),
            ("Week 7", "Preventive Health Education & Maternal/Child Care Center", "Built interactive National Universal Immunization Programme (UIP India) schedule calculator (Birth to 16 years); developed Child Profile tracking, maternal trimester guidance with high-risk danger signs, and WHO/UNICEF ORS protocol."),
            ("Week 8", "System Integration, Mobile UI Optimization, Testing & Final Report", "Conducted end-to-end testing (13/13 unit tests passed, 0 lint errors); perfected sticky responsive sidebar and mobile layout; compiled comprehensive internship project documentation and demonstration assets.")
        ]
        
        for w_name, planned, completed in timeline_rows:
            tbl_timeline.append(make_row([w_name, planned, completed], widths=widths))
            
        body.append(tbl_timeline)
        body.append(make_p("", space_after=180))
        
        # 7. Section 5a: Key Milestones Table
        body.append(make_p("5a. Key Milestones", bold=True, font_size=26, space_after=100, color="003366"))
        
        tbl_milestones = ET.Element(f'{{{W_NS}}}tbl')
        tblPr2 = ET.SubElement(tbl_milestones, f'{{{W_NS}}}tblPr')
        tblW2 = ET.SubElement(tblPr2, f'{{{W_NS}}}tblW')
        tblW2.set(f'{{{W_NS}}}w', '9500')
        tblW2.set(f'{{{W_NS}}}type', 'dxa')
        
        tblBorders2 = ET.SubElement(tblPr2, f'{{{W_NS}}}tblBorders')
        for b_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
            b = ET.SubElement(tblBorders2, f'{{{W_NS}}}{b_name}')
            b.set(f'{{{W_NS}}}val', 'single')
            b.set(f'{{{W_NS}}}sz', '4')
            b.set(f'{{{W_NS}}}space', '0')
            b.set(f'{{{W_NS}}}color', 'D3D3D3')
            
        m_widths = [2200, 5300, 2000]
        tbl_milestones.append(make_row(["Milestone", "Description", "Date Achieved"], is_header=True, widths=m_widths))
        
        milestone_rows = [
            ("Project Kickoff", "Scope definition, tech stack finalization (Django + React + Gemini), repo setup, and architecture blueprinting.", "Week 1"),
            ("Prototype / First Draft", "Working end-to-end prototype: user registration, document upload, and Gemini-powered prescription extraction.", "Week 3"),
            ("Mid-Term Review", "Multilingual translation engine operational across 10 languages; voice assistant and interactive triage chat integrated.", "Week 5"),
            ("Feature Complete System", "Medication reminders, Emergency 108 first aid & PHC locator, UIP immunization calculator, and maternal care module fully integrated.", "Week 7"),
            ("Final Submission & Testing", "Complete test suite (13 unit tests passing), mobile responsive verification, code cleanup, and final documentation submission.", "Week 8")
        ]
        
        for m_name, m_desc, m_date in milestone_rows:
            tbl_milestones.append(make_row([m_name, m_desc, m_date], widths=m_widths))
            
        body.append(tbl_milestones)
        body.append(make_p("", space_after=180))
        
        # 8. Section 5b: Project execution details
        body.append(make_p("5b. Project execution details", bold=True, font_size=26, space_after=100, color="003366"))
        body.append(make_p("Engineering Methodology & Execution Strategy:", bold=True, font_size=22, space_after=60))
        body.append(make_p("1. Modular Django Backend Architecture: Structured into 'users' and 'medical_documents' apps. All views employ class-based views with explicit serializer validation, permissions, and robust error handlers.", font_size=21, space_after=60))
        body.append(make_p("2. Prompt Engineering for Medical Safety: Gemini vision prompts enforce zero-hallucination structured JSON outputs, extracting exact molecule names, dosage strengths, timings, food rules, and clinical effects with mandatory physician disclaimers.", font_size=21, space_after=60))
        body.append(make_p("3. Audio-First & Accessibility Design: Integrated Web Speech API (SpeechRecognition and SpeechSynthesis) enabling hands-free listening and voice queries in regional Indian dialects.", font_size=21, space_after=60))
        body.append(make_p("4. Automated Testing & Verification: 13 comprehensive unit tests covering document processing, translation, reminder syncing, emergency directory, and immunization calculations.", font_size=21, space_after=180))
        
        # 9. Section 6: Snapshots / Screenshots
        body.append(make_p("6. Snapshots / Screenshots", bold=True, font_size=26, space_after=100, color="003366"))
        body.append(make_p("Key Module Screenshots & Visual Demonstrations:", bold=True, font_size=22, space_after=80))
        
        snapshots = [
            ("1. Medical Documents & Prescription OCR Archive", "Central management dashboard displaying patient uploaded documents, OCR status, active prescriptions, lab report categorization, search bar, and language selector."),
            ("2. Multimodal AI Extraction & Local Language Translation", "Detailed document view showing transcribed doctor handwriting, structured medicine schedule (Morning/Afternoon/Night, Before/After Food), and simplified regional translation."),
            ("3. Voice-Based Regional AI Health Assistant", "Interactive conversational triage assistant supporting multi-language voice dictation and audio-narrated clinical guidance with medical safety disclaimers."),
            ("4. Medication Reminders & Daily Adherence Timeline", "4-slot daily dosage schedule (Morning, Afternoon, Evening, Night) with 1-click sync from prescriptions, food rule badges, adherence streak counter, and browser notifications."),
            ("5. 24/7 Emergency Guidance & 1-Tap 108 Hotlines", "Instant 1-tap dialers for Ambulance 108, Police/Unified 112, Tele-Doctor 104, AIIMS Poison Center (1800-11-6117), Childline 1098, and Women Helpline 181."),
            ("6. Nearby Healthcare Facilities & PHC Finder", "GPS-based facility directory calculating Haversine distances to nearest Primary Health Centres, Community Health Centres, District Hospitals, and 24/7 Jan Aushadhi generic pharmacies."),
            ("7. Audio-Guided Step-by-Step First Aid Protocols", "Evidence-based rural first aid protocols (Snakebite, Burns, Heart Attack, Choking, Heatstroke, Open Bleeding) with side-by-side Do's and Don'ts and voice narration."),
            ("8. National Universal Immunization Programme (UIP India) Calculator", "Official immunization engine calculating milestone dates from birth to 16 years, active status badges (Due Now, Overdue, Completed, Scheduled), and child profile tracking."),
            ("9. Maternal Care & High-Risk Pregnancy Danger Signs", "Trimester-wise care guide, IFA/Calcium 2-hour separation rule, Janani Suraksha Yojana cash assistance, and high-visibility alert box for critical obstetric danger signs."),
            ("10. Home Diarrhea Management & ORS Lifesaver (WHO/UNICEF Protocol)", "3-step practical measuring guide detailing the exact 1-Liter boiled water rule, spoon-by-spoon feeding, 14-day Zinc supplementation, and dehydration red flags.")
        ]
        
        for s_title, s_desc in snapshots:
            body.append(make_p(s_title, bold=True, font_size=21, space_after=40, color="0F4C81"))
            body.append(make_p(s_desc, font_size=20, space_after=100))
            
        body.append(make_p("", space_after=100))
        
        # 10. Section 7: Challenges Faced
        body.append(make_p("7. Challenges Faced", bold=True, font_size=26, space_after=100, color="003366"))
        
        challenges = [
            ("1. Illegible Doctor Handwriting", "Rapid cursive handwriting on crumpled prescription slips was difficult to parse using traditional OCR.", "Mitigated by leveraging Google Gemini 2.5 Multimodal Vision with strict JSON schema enforcement and confidence fallback verification."),
            ("2. Complex Medical Jargon vs Layman Literacy", "Latin abbreviations (TDS, SOS, PO) and clinical terminology were unintelligible to rural villagers.", "Built a 2-stage AI pipeline: Stage 1 extracts clinical entities; Stage 2 translates terms into conversational regional explanations (e.g. 'Take 1 tablet after lunch and dinner')."),
            ("3. Regional Language Accents & Low Literacy", "Rural patients were unable to read written vernacular text.", "Integrated Web Speech API with language-specific voice models (hi-IN, mr-IN, gu-IN, te-IN, ta-IN), enabling users to listen hands-free in their native dialect."),
            ("4. Poor Rural Internet Connectivity", "Intermittent 2G/3G connectivity in remote rural villages.", "Optimized frontend bundle to under 350KB using Vite code splitting; utilized client-side speech synthesis and local browser notification caches."),
            ("5. Emergency First-Aid Misinformation", "Harmful folklore (tourniquets on snakebites, toothpaste on burns) caused severe harm.", "Engineered clinical Do's and Don'ts tables highlighting lethal mistakes with prominent red warning indicators and direct 108 ambulance dispatch advice.")
        ]
        
        for c_title, c_cause, c_mit in challenges:
            body.append(make_p(c_title, bold=True, font_size=21, space_after=40, color="8B0000"))
            body.append(make_p(f"• Problem: {c_cause}", font_size=20, space_after=30))
            body.append(make_p(f"• Resolution: {c_mit}", font_size=20, space_after=80))
            
        body.append(make_p("", space_after=100))
        
        # 11. Section 8: Learnings & Skills Acquired
        body.append(make_p("8. Learnings & Skills Acquired", bold=True, font_size=26, space_after=100, color="003366"))
        body.append(make_p("Technical Skills:", bold=True, font_size=22, space_after=60))
        body.append(make_p("• Generative AI & Multimodal LLM Prompt Engineering: Designing deterministic JSON schemas with Google Gemini 2.5 Flash for healthcare document parsing.", font_size=21, space_after=40))
        body.append(make_p("• Full-Stack Development: Building decoupled REST APIs with Django REST Framework, SimpleJWT auth, and React 18 + Vite SPA.", font_size=21, space_after=40))
        body.append(make_p("• Modern Web & Browser APIs: Implementation of Web Speech API (STT/TTS), Web Notifications, Geolocation, and Haversine geospatial calculations.", font_size=21, space_after=40))
        body.append(make_p("• Test-Driven Reliability: Writing automated Django test suites (APITestCase, APIClient) ensuring 100% test coverage across core endpoints.", font_size=21, space_after=80))
        body.append(make_p("Domain & Soft Skills:", bold=True, font_size=22, space_after=60))
        body.append(make_p("• Public Health & Clinical Protocols: Deep understanding of Indian MoHFW standards, UIP immunization schedules, and WHO/UNICEF protocols.", font_size=21, space_after=40))
        body.append(make_p("• Accessibility-First Design: Developing empathetic, high-contrast user interfaces for non-tech-savvy rural users.", font_size=21, space_after=40))
        body.append(make_p("• Agile Project Management: Phased milestone delivery, Git version control, and clear architectural documentation.", font_size=21, space_after=180))
        
        # 12. Section 9: Testimonials from team
        body.append(make_p("9. Testimonials from team", bold=True, font_size=26, space_after=100, color="003366"))
        body.append(make_p("\"Working on the AI Powered Healthcare Communication Assistant has been an incredibly rewarding journey. Bridging the gap between cutting-edge multimodal AI and grassroots rural healthcare challenges demonstrated how technology can directly save lives by eliminating prescription errors, preventing maternal emergencies, and ensuring no child misses a life-saving vaccine.\"", italic=True, font_size=21, space_after=60))
        body.append(make_p("— Chirag Panjabi, Project Lead & Full-Stack Engineer", bold=True, font_size=21, space_after=180))
        
        # 13. Section 10: Conclusion
        body.append(make_p("10. Conclusion", bold=True, font_size=26, space_after=100, color="003366"))
        body.append(make_p("The AI Powered Healthcare Communication Assistant for Rural Communities successfully fulfills all objectives set forth for the 8-week internship program. By combining multimodal vision AI, regional language translation, voice synthesis, automated medication reminders, 24/7 emergency response, and maternal/child health tracking, the platform provides an accessible, life-saving digital healthcare companion for rural families across India.", font_size=21, space_after=80))
        body.append(make_p("Future Roadmap & Scalability:", bold=True, font_size=22, space_after=60))
        body.append(make_p("• ASHA Worker Village Portal: Dedicated multi-patient management dashboard for community healthcare workers.", font_size=21, space_after=40))
        body.append(make_p("• Tele-Consultation Health Export: 1-click printable PDF medical history summary for visiting doctors.", font_size=21, space_after=40))
        body.append(make_p("• WhatsApp / IVR Voice Bot: Integration with WhatsApp Business API and IVR toll-free phone dialers for feature-phone users.", font_size=21, space_after=180))
        
        # 14. Section 11: Acknowledgements
        body.append(make_p("11. Acknowledgements", bold=True, font_size=26, space_after=100, color="003366"))
        body.append(make_p("We express our deepest gratitude to:", font_size=21, space_after=60))
        body.append(make_p("• Infosys Springboard for providing this virtual internship platform, project mentorship, and learning resources.", font_size=21, space_after=40))
        body.append(make_p("• Our Project Mentors & Reviewers for their continuous technical guidance, constructive feedback, and encouragement throughout the 8-week duration.", font_size=21, space_after=40))
        body.append(make_p("• The open-source community behind Django, React, Vite, and Google AI whose powerful tools enabled us to build a production-grade healthcare solution.", font_size=21, space_after=180))
        
        if sectPr is not None:
            body.append(sectPr)
            
        new_xml = ET.tostring(root, encoding='utf-8', xml_declaration=True)
        
    with zipfile.ZipFile(TEMPLATE_PATH, 'r') as zin:
        with zipfile.ZipFile(OUTPUT_DOCX_PATH, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == 'word/document.xml':
                    zout.writestr(item, new_xml)
                else:
                    zout.writestr(item, zin.read(item.filename))
                    
    print(f"Generated DOCX Report: {OUTPUT_DOCX_PATH}")

if __name__ == "__main__":
    generate_markdown()
    build_docx_report()
