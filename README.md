# 🏥 Healthcare Assistant (Chart)

> **AI-Powered Multimodal Medical Document Analysis & Local Language Health Translation**  
> Helping patients and caregivers understand handwritten prescriptions, lab reports, and medical notes in clear, colloquial local languages.

---

## 🌟 Highlights & Key Features

* **👁️ Doctor Handwriting & Prescription OCR**: Utilizes Google Gemini Multimodal Vision to read doctor handwriting, clinical shorthand, abbreviations, and lab test values from images and scans.
* **🌿 Rural & Local Language Translation**: Translates medical jargon into easy-to-understand, patient-friendly explanations in **15+ regional languages** (*Hindi, Marathi, Gujarati, Bengali, Telugu, Tamil, Kannada, Malayalam, Punjabi, Bhojpuri, Odia, Assamese, Urdu, English, Spanish*).
* **💊 Structured Medicine Timetable**: Automatically extracts medicine names, dosages, durations, meal instructions (🍽️ *before/after meals*), and daily schedules (☀️ *Morning*, 🌤️ *Afternoon*, 🌙 *Night*).
* **🩺 Doctor Advice & Safety Callouts**: Highlights doctor care instructions, lifestyle tips, and safety warnings / contraindications.
* **📂 Dedicated Document Hub**: Full-width, responsive document management with zoomable scan previews, category tagging, search, and filter tabs.
* **🔐 Secure Patient Profiles & JWT Auth**: Token-based authentication with user language preferences, profile management, and account deactivation.

---

## 🛠️ Architecture & Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.11, Django 5.2, Django REST Framework |
| **Authentication** | `djangorestframework-simplejwt` (JWT Access & Refresh Tokens) |
| **Database** | PostgreSQL (with `psycopg` 3) |
| **AI / LLM Engine** | Google Gemini API (`google-genai` SDK) |
| **Vision Model** | `gemini-3.7-flash` / `gemini-3.6-flash` (Handwriting OCR & Structured Extraction) |
| **Translation Model** | `gemini-3.5-flash-lite` (Lightweight & Fast Colloquial Translation) |
| **Frontend** | React 19, Vite, React Router 7, Vanilla CSS Design System |

---

## 📋 Prerequisites

Before running the project locally, ensure you have:

* **Python 3.11+** installed
* **Node.js 18+** & **npm** installed
* **PostgreSQL** running locally or a cloud database instance
* **Google Gemini API Key** (from [Google AI Studio](https://aistudio.google.com/))

---

## 🚀 Quickstart & Setup Guide

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/Healthcare_Assistant_team.git
cd Healthcare_Assistant_team
```

---

### 2. Backend Setup (Django)

1. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate    # On Windows: venv\Scripts\activate
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables (`.env`):**  
   Create a `.env` file in the project root:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` with your settings:
   ```env
   # Django Secret Key & Debug
   SECRET_KEY=your-secure-django-secret-key
   DEBUG=True

   # Google Gemini API
   GEMINI_API_KEY=AIzaSy...your-gemini-api-key
   GEMINI_MODEL=gemini-3.7-flash
   GEMINI_VISION_MODEL=gemini-3.7-flash
   GEMINI_TRANSLATION_MODEL=gemini-3.5-flash-lite

   # PostgreSQL Database (default settings connect to local PostgreSQL)
   DB_NAME=healthcare_db
   DB_USER=your_postgres_user
   DB_PASSWORD=your_postgres_password
   DB_HOST=localhost
   DB_PORT=5432
   ```

4. **Apply Database Migrations:**
   ```bash
   python manage.py migrate
   ```

5. **Start Django Development Server:**
   ```bash
   python manage.py runserver
   ```
   Backend API runs at: **`http://localhost:8000`**

---

### 3. Frontend Setup (React + Vite)

1. **Open a new terminal and navigate to `frontend/`:**
   ```bash
   cd frontend
   ```

2. **Install npm dependencies:**
   ```bash
   npm install
   ```

3. **Configure Frontend Environment (`frontend/.env`):**
   ```env
   VITE_API_BASE_URL=http://localhost:8000/api
   VITE_BACKEND_URL=http://localhost:8000
   ```

4. **Start the Frontend Dev Server:**
   ```bash
   npm run dev
   ```
   Frontend app runs at: **`http://localhost:5173`**

---

## 📖 Usage Instructions

### 1. Register & Set Preferred Language
1. Open [http://localhost:5173/register](http://localhost:5173/register) in your browser.
2. Create an account and choose your preferred regional language (*e.g. Hindi, Marathi, Gujarati, Bhojpuri, Bengali, etc.*).

### 2. Upload a Prescription or Report
1. Go to the **Documents** tab (`/documents`).
2. Drag and drop your prescription image (JPEG, PNG, WEBP, or PDF) into the upload box or click **Choose a file** / **+ Upload New Document**.
3. The app will automatically upload the file and open its dedicated analysis page at `/documents/<id>`.

### 3. Generate AI Explanation
1. Click **✨ Generate Plain-Language Explanation**.
2. Gemini will read doctor handwriting, transcribe the prescription, extract all medicines, and present a simplified explanation in your preferred local language.

### 4. Switch Languages On the Fly
1. On the document detail page, use the **Explain in:** dropdown to switch between 15+ Indian and regional languages.
2. The explanation translates in real time using high-speed, cost-effective Gemini models.

### 5. Review Medication Timetable & Safety Instructions
* Check the **💊 Prescribed Medicines** timetable with morning, afternoon, night, and meal instructions.
* Read the **🩺 Doctor's Advice** and **⚠️ Safety Warnings** callout boxes before taking medication.

---

## 🔌 API Endpoints Reference

### 🔐 Authentication (`/api/`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/api/register/` | Register a new user with language preference | No |
| `POST` | `/api/login/` | Obtain JWT access and refresh tokens | No |
| `GET` | `/api/profile/` | Retrieve current user profile details | Yes (JWT) |
| `PATCH` | `/api/profile/` | Update user details or language preference | Yes (JWT) |
| `POST` | `/api/deactivate/` | Soft-deactivate user account | Yes (JWT) |

### 📂 Medical Documents (`/api/documents/`)
| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/api/documents/upload/` | Upload medical document image/PDF | Yes (JWT) |
| `GET` | `/api/documents/` | List all documents belonging to user | Yes (JWT) |
| `GET` | `/api/documents/<id>/` | Retrieve document details & structured data | Yes (JWT) |
| `POST` | `/api/documents/<id>/process/` | Trigger Gemini Multimodal Vision analysis | Yes (JWT) |
| `POST` | `/api/documents/<id>/translate/` | Translate explanation to target language | Yes (JWT) |
| `DELETE`| `/api/documents/<id>/delete/` | Permanently delete a document | Yes (JWT) |

---

## 🧪 Testing & Verification

### Run Backend Unit Tests
```bash
python manage.py test
```

### Build & Lint Frontend
```bash
cd frontend
npm run lint
npm run build
```

---

## 📁 Project Directory Structure

```text
Healthcare_Assistant_team/
├── config/                  # Django project settings and root URLs
│   ├── settings.py          # App configuration, Gemini settings, JWT, CORS
│   ├── urls.py              # Root routing (/api/, /media/)
│   └── wsgi.py
├── users/                   # User authentication and profile management
│   ├── models.py            # Custom User model with language preference
│   ├── serializers.py       # User registration and profile serializers
│   ├── views.py             # Auth and profile view endpoints
│   └── urls.py
├── medical_documents/       # Document handling and Gemini AI services
│   ├── models.py            # MedicalDocument model with structured AI fields
│   ├── services.py          # Gemini Vision & Translation prompt engine
│   ├── serializers.py       # File validation & document serialization
│   ├── views.py             # Upload, detail, process, and translate views
│   ├── urls.py
│   └── tests.py             # Unit tests for AI processing and validation
├── frontend/                # React Single Page Application (Vite)
│   ├── src/
│   │   ├── api/client.js    # API fetch client and media URL resolvers
│   │   ├── components/      # Layout, Sidebar, StampBadge, RequireAuth
│   │   ├── context/         # AuthContext (JWT management)
│   │   ├── pages/           # Documents, DocumentDetail, Login, Register, Profile
│   │   └── styles/app.css   # Clean design system with responsive layouts
│   └── package.json
├── media/                   # Uploaded medical document files
├── requirements.txt         # Python dependencies
├── .env.example             # Template for environment variables
└── README.md                # Project documentation
```

---

## ⚠️ Medical Disclaimer

*Healthcare Assistant is designed as an educational and assistive tool to help patients comprehend medical documentation in their native languages. It is **not** a substitute for professional medical advice, diagnosis, or treatment. Always consult qualified healthcare professionals regarding any medical condition or prescription regimen.*

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
