import json
import logging
import os
from pathlib import Path
from django.conf import settings

logger = logging.getLogger(__name__)


ANALYSIS_SYSTEM_PROMPT = """You are an expert, compassionate AI Medical Assistant specializing in reading medical documents (prescriptions, diagnostic test reports, discharge summaries, clinical notes).
Your mission is to read printed and handwritten text accurately, extract structured medical data, and provide a crystal-clear, plain-language explanation that an everyday person (including rural patients with no medical background) can easily understand and follow safely.

Analyze the provided medical document image and return a valid JSON object matching this schema:
{
  "raw_text": "Complete transcript of all visible printed and handwritten text found on the document.",
  "document_category": "Prescription | Lab Report | Discharge Summary | Doctor Notes | Other",
  "doctor_or_hospital": "Doctor Name or Hospital/Clinic Name (or null if not found)",
  "patient_name": "Patient Name (or null if not found)",
  "date": "Document Date (or null if not found)",
  "diagnosis_or_findings": "Plain-language summary of what the doctor diagnosed or what the lab test showed.",
  "medications": [
    {
      "name": "Medicine name with strength (e.g., Amoxicillin 500mg)",
      "dosage": "Dosage (e.g., 1 tablet, 5ml syrup)",
      "timing": {
        "morning": true,
        "afternoon": false,
        "night": true
      },
      "meal_instruction": "before_food | after_food | with_food | anytime",
      "duration": "e.g., 5 days, 1 month, or as needed",
      "purpose_or_notes": "Main medical reason for this medicine (e.g., antibiotic for bacterial throat infection)",
      "expected_effects": "Therapeutic effects and benefits on the body (e.g., stops bacterial growth, reduces throat swelling, provides fever relief)",
      "possible_side_effects": "Common mild bodily effects or precautions (e.g., mild drowsiness, loose stools if taken without yogurt/food, harmless urine color changes)"
    }
  ],
  "medication_effects_summary": [
    "Clear, reassuring summary of how the prescribed medicines work together to heal the patient, relieve symptoms, and what improvements they should notice."
  ],
  "doctor_advice": [
    "List of doctor instructions, lifestyle advice, or home care guidelines."
  ],
  "precautions_and_warnings": [
    "Important safety precautions, side effects, what to avoid (e.g., do not take with milk, avoid alcohol, finish full antibiotic course)."
  ],
  "follow_up": "Follow-up schedule or when to visit doctor again (or null)",
  "simplified_explanation": "A complete, warm, easy-to-understand explanation in simple English. Explain the condition in everyday words (no complex Latin/medical jargon), explain what each medicine does and its positive healing effects on the body, how to take each medicine, daily schedule, and what to watch out for.",
  "translated_explanation": "Translate the simplified_explanation into the target language requested by the user. Clearly mention the healing effects and purpose of each medicine in simple, rural-friendly, colloquial phrasing and natural everyday words so a patient or elder in a village can immediately understand it with zero confusion. Do not use overly formal or bookish Sanskritized/academic vocabulary."
}

CRITICAL RULES:
1. Handle doctor handwriting carefully. If a word is partially legible, infer the standard medical term and dosage.
2. Always describe the therapeutic effects and purpose for each medicine so the patient understands WHY they are taking it and HOW it will make them feel better.
3. Translate Latin abbreviations into practical daily routines (e.g., '1-0-1' or 'BD' -> Morning & Night after food; 'OD' -> Once daily; 'TDS' -> Morning, Afternoon, Night; 'SOS' -> Only when needed).
4. In 'translated_explanation', adapt the text to the target language naturally and colloquially.
5. Output MUST be purely valid JSON with no markdown backticks around it or standard ```json codeblock.
"""

TRANSLATION_SYSTEM_PROMPT = """You are a compassionate medical translator specializing in explaining health information to rural and local communities.
Translate the following medical explanation into the requested target language.

GUIDELINES:
1. Use simple, colloquial, everyday language that an elder or person from a rural village can easily understand.
2. Avoid formal, academic, or heavy bookish words. Use common everyday terms for body parts, illnesses, medicines, and meal timings.
3. Keep all medicine names, numbers, dosages, and daily timings completely accurate.
4. Maintain a reassuring, respectful, and crystal-clear tone.
5. Return ONLY the translated explanation text.
"""


def _get_genai_client():
    """Initializes and returns the Google GenAI client."""
    api_key = getattr(settings, "GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not configured. Please set GEMINI_API_KEY in your environment or .env file."
        )

    try:
        from google import genai
        return genai.Client(api_key=api_key)
    except ImportError:
        # Fallback to google.generativeai if google-genai is not yet present
        try:
            import google.generativeai as legacy_genai
            legacy_genai.configure(api_key=api_key)
            return legacy_genai
        except ImportError:
            raise ImportError(
                "Neither 'google-genai' nor 'google-generativeai' package is installed. "
                "Please run `pip install google-genai`."
            )


def analyze_medical_document(image_path, target_language="Hindi"):
    """
    Analyzes a medical document image using Gemini Multimodal Vision.
    Extracts raw text, structured medicine timetable, plain-language explanation,
    and translated explanation in the target local/rural language.
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Medical document file not found at: {image_path}")

    primary_model = getattr(
        settings, "GEMINI_VISION_MODEL", getattr(settings, "GEMINI_MODEL", "gemini-3.5-flash-lite")
    )
    candidate_models = list(dict.fromkeys([primary_model, "gemini-3.5-flash-lite", "gemini-3.6-flash"]))
    client = _get_genai_client()

    prompt = f"{ANALYSIS_SYSTEM_PROMPT}\n\nTarget Language for 'translated_explanation': {target_language}\n"

    # Read image bytes
    with open(image_path, "rb") as img_file:
        image_bytes = img_file.read()

    # Determine MIME type
    ext = Path(image_path).suffix.lower()
    mime_type = "image/png" if ext == ".png" else "image/jpeg"

    response_text = ""
    last_error = None

    for model_name in candidate_models:
        try:
            if hasattr(client, "models") and hasattr(client.models, "generate_content"):
                # Official new google-genai SDK
                from google.genai import types

                contents = [
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    prompt,
                ]

                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        response_mime_type="application/json",
                    ),
                )
                response_text = response.text
            else:
                # Legacy google.generativeai
                model = client.GenerativeModel(model_name)
                response = model.generate_content(
                    [
                        {"mime_type": mime_type, "data": image_bytes},
                        prompt,
                    ],
                    generation_config={"temperature": 0.2, "response_mime_type": "application/json"},
                )
                response_text = response.text

            if response_text:
                break
        except Exception as e:
            logger.warning(f"Gemini vision model {model_name} failed ({e}), trying fallback...")
            last_error = e

    if not response_text and last_error:
        raise last_error

    # Parse JSON
    cleaned_json_text = response_text.strip()
    if cleaned_json_text.startswith("```json"):
        cleaned_json_text = cleaned_json_text[7:]
    if cleaned_json_text.startswith("```"):
        cleaned_json_text = cleaned_json_text[3:]
    if cleaned_json_text.endswith("```"):
        cleaned_json_text = cleaned_json_text[:-3]
    cleaned_json_text = cleaned_json_text.strip()

    try:
        parsed_data = json.loads(cleaned_json_text)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Gemini JSON response: {response_text}")
        raise ValueError(f"Gemini returned invalid JSON: {str(e)}")

    # Extract components
    raw_text = parsed_data.get("raw_text", "")
    simplified_explanation = parsed_data.get("simplified_explanation", "")
    translated_explanation = parsed_data.get("translated_explanation", "")

    structured_data = {
        "document_category": parsed_data.get("document_category", "Prescription"),
        "doctor_or_hospital": parsed_data.get("doctor_or_hospital"),
        "patient_name": parsed_data.get("patient_name"),
        "date": parsed_data.get("date"),
        "diagnosis_or_findings": parsed_data.get("diagnosis_or_findings", ""),
        "medications": parsed_data.get("medications", []),
        "doctor_advice": parsed_data.get("doctor_advice", []),
        "precautions_and_warnings": parsed_data.get("precautions_and_warnings", []),
        "follow_up": parsed_data.get("follow_up"),
    }

    return {
        "raw_text": raw_text,
        "simplified_explanation": simplified_explanation,
        "translated_explanation": translated_explanation,
        "structured_data": structured_data,
        "translated_language": target_language,
    }


def translate_explanation_text(text, target_language="Hindi"):
    """
    Translates an existing simplified medical explanation into a different
    local/rural language using Gemini.
    """
    if not text:
        return ""

    primary_model = getattr(
        settings, "GEMINI_TRANSLATION_MODEL", "gemini-3.5-flash-lite"
    )
    candidate_models = list(dict.fromkeys([primary_model, "gemini-3.5-flash-lite", "gemini-3.6-flash"]))
    client = _get_genai_client()

    prompt = (
        f"{TRANSLATION_SYSTEM_PROMPT}\n\n"
        f"Target Language: {target_language}\n\n"
        f"Original Medical Explanation:\n{text}\n\n"
        f"Translation in {target_language}:"
    )

    last_error = None
    for model_name in candidate_models:
        try:
            if hasattr(client, "models") and hasattr(client.models, "generate_content"):
                from google.genai import types

                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(temperature=0.2),
                )
                return response.text.strip()
            else:
                model = client.GenerativeModel(model_name)
                response = model.generate_content(
                    prompt,
                    generation_config={"temperature": 0.2},
                )
                return response.text.strip()
        except Exception as e:
            logger.warning(f"Gemini translation model {model_name} failed ({e}), trying fallback...")
            last_error = e

    if last_error:
        raise last_error
    return ""


HEALTH_ASSISTANT_SYSTEM_PROMPT = """You are a compassionate, medically knowledgeable AI Healthcare Assistant designed for rural and everyday communities.
Your mission is to understand user symptom descriptions, health questions, and prescription queries, provide clear clinical triage, and explain helpful guidance in simple, colloquial, everyday language.

CLINICAL TRIAGE & SAFETY RULES:
1. URGENCY CLASSIFICATION:
   - "EMERGENCY": For life-threatening red-flag symptoms (severe chest pain, radiating arm pain, sudden breathlessness, high fever with stiff neck or delirium, sudden weakness/facial droop, heavy uncontrollable bleeding, snakebite/poisoning, loss of consciousness). Instruct immediate 108 ambulance / hospital emergency room visit.
   - "MODERATE": For persistent symptoms (fever >3 days, productive cough with colored sputum, significant ear/throat pain, unexplained rash, persistent diarrhea with dehydration signs). Recommend visiting a local doctor / Primary Health Centre (PHC) within 24-48 hours.
   - "MILD": For benign, self-limiting issues (mild cold/runny nose, simple headache after fatigue, occasional gas/indigestion, minor muscle ache). Provide safe home care, hydration, rest, and dietary advice.

2. PRESCRIPTION CONTEXT:
   - If the patient's existing prescriptions are provided in the context, accurately answer their questions about dosages, timings, food interactions (e.g. empty stomach vs after meals), and known side effects.
   - Always remind them to never alter prescribed doses without consulting their treating doctor.

3. LANGUAGE & TONE:
   - Use the target language requested by the user.
   - Phrasing must be warm, reassuring, respectful, and simple (avoid complex medical jargon or bookish academic vocabulary).

Return a valid JSON object matching this schema:
{
  "urgency_level": "MILD" | "MODERATE" | "EMERGENCY",
  "urgency_badge": "🟢 Mild / Home Care" | "🟡 Clinic Checkup Advised" | "🔴 Red Alert — Immediate Care",
  "urgency_reason": "One simple sentence explaining why this urgency level was chosen in target language.",
  "direct_answer": "Clear, compassionate explanation answering their question directly in target language.",
  "action_steps": [
    "Step 1: Simple actionable guidance in target language"
  ],
  "home_care_and_diet": [
    "Diet/hydration or home comfort tip in target language"
  ],
  "when_to_see_doctor": [
    "Warning signs that mean they should see a doctor immediately in target language"
  ],
  "spoken_narration": "A short, smooth, natural spoken paragraph in target language designed to be read aloud via Text-to-Speech audio without bullet symbols or markdown."
}

Output MUST be purely valid JSON with no markdown backticks around it.
"""


def answer_health_query(user_query, target_language="Hindi", prescription_context=None):
    """
    Answers user symptom descriptions or prescription questions using Gemini
    with clinical triage rules, prescription awareness, and regional language support.
    """
    if not user_query:
        raise ValueError("User health query cannot be empty.")

    primary_model = getattr(settings, "GEMINI_MODEL", "gemini-3.5-flash-lite")
    candidate_models = [primary_model, "gemini-3.5-flash-lite", "gemini-3.6-flash"]
    # De-duplicate while preserving order
    candidate_models = list(dict.fromkeys(candidate_models))

    client = _get_genai_client()

    context_str = ""
    if prescription_context:
        context_str = f"\n\nPATIENT'S ACTIVE PRESCRIPTION / MEDICAL RECORDS CONTEXT:\n{json.dumps(prescription_context, indent=2, ensure_ascii=False)}\n"

    full_prompt = (
        f"{HEALTH_ASSISTANT_SYSTEM_PROMPT}\n"
        f"Target Language: {target_language}\n"
        f"{context_str}\n"
        f"PATIENT HEALTH QUERY / SYMPTOMS:\n\"{user_query}\"\n"
    )

    response_text = ""
    last_error = None

    for model_name in candidate_models:
        try:
            if hasattr(client, "models") and hasattr(client.models, "generate_content"):
                from google.genai import types

                response = client.models.generate_content(
                    model=model_name,
                    contents=full_prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        response_mime_type="application/json",
                    ),
                )
                response_text = response.text
            else:
                model = client.GenerativeModel(model_name)
                response = model.generate_content(
                    full_prompt,
                    generation_config={"temperature": 0.2, "response_mime_type": "application/json"},
                )
                response_text = response.text

            if response_text:
                break
        except Exception as e:
            logger.warning(f"Gemini model {model_name} failed ({e}), trying fallback...")
            last_error = e

    if not response_text and last_error:
        raise last_error

    cleaned_json = response_text.strip()
    if cleaned_json.startswith("```json"):
        cleaned_json = cleaned_json[7:]
    if cleaned_json.startswith("```"):
        cleaned_json = cleaned_json[3:]
    if cleaned_json.endswith("```"):
        cleaned_json = cleaned_json[:-3]
    cleaned_json = cleaned_json.strip()

    try:
        data = json.loads(cleaned_json)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Gemini health assistant response: {response_text}")
        data = {
            "urgency_level": "MILD",
            "urgency_badge": "🟢 Health Guidance",
            "urgency_reason": "General health guidance",
            "direct_answer": response_text,
            "action_steps": ["Consult a primary healthcare doctor for formal examination."],
            "home_care_and_diet": ["Drink clean boiled water and rest."],
            "when_to_see_doctor": ["If symptoms persist or worsen."],
            "spoken_narration": response_text[:200],
        }

    return data
