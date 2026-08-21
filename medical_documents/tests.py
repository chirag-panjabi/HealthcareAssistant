from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from users.models import User
from .models import MedicalDocument


class MedicalDocumentAITests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="testpatient",
            email="patient@example.com",
            password="testpassword123",
            phone="9876543210",
            language_preference="Hindi",
        )
        self.client.force_authenticate(user=self.user)

        self.sample_image = SimpleUploadedFile(
            name="test_prescription.jpg",
            content=b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00`\x00`\x00\x00\xff\xdb",
            content_type="image/jpeg",
        )

        self.document = MedicalDocument.objects.create(
            user=self.user,
            document_name="test_prescription.jpg",
            document_type="image/jpeg",
            file=self.sample_image,
            status="PENDING",
        )

    @patch("medical_documents.views.analyze_medical_document")
    def test_process_document_success(self, mock_analyze):
        mock_analyze.return_value = {
            "raw_text": "Tab Paracetamol 500mg 1-0-1 after food 5 days",
            "simplified_explanation": "You have mild fever. Take 1 Paracetamol tablet in the morning and 1 at night after food for 5 days.",
            "translated_explanation": "आपको हल्का बुखार है। 5 दिनों के लिए सुबह और रात को खाने के बाद 1 पैरासिटामोल गोली लें।",
            "structured_data": {
                "document_category": "Prescription",
                "doctor_or_hospital": "Dr. Sharma",
                "patient_name": "Test Patient",
                "date": "2026-08-16",
                "diagnosis_or_findings": "Mild viral fever",
                "medications": [
                    {
                        "name": "Paracetamol 500mg",
                        "dosage": "1 tablet",
                        "timing": {"morning": True, "afternoon": False, "night": True},
                        "meal_instruction": "after_food",
                        "duration": "5 days",
                        "purpose_or_notes": "For fever and pain",
                    }
                ],
                "doctor_advice": ["Drink warm water", "Rest properly"],
                "precautions_and_warnings": ["Do not take on empty stomach"],
                "follow_up": "After 5 days if fever persists",
            },
            "translated_language": "Hindi",
        }

        url = f"/api/documents/{self.document.id}/process/"
        response = self.client.post(url, {"target_language": "Hindi"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.document.refresh_from_db()
        self.assertEqual(self.document.status, "COMPLETED")
        self.assertIn("पैरासिटामोल", self.document.translated_explanation)
        self.assertEqual(len(self.document.structured_data["medications"]), 1)
        self.assertEqual(self.document.structured_data["medications"][0]["name"], "Paracetamol 500mg")

    @patch("medical_documents.views.analyze_medical_document")
    def test_process_document_failure(self, mock_analyze):
        mock_analyze.side_effect = ValueError("Gemini API key is invalid")

        url = f"/api/documents/{self.document.id}/process/"
        response = self.client.post(url, {"target_language": "Hindi"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.document.refresh_from_db()
        self.assertEqual(self.document.status, "FAILED")
        self.assertIn("invalid", self.document.error_message)

    @patch("medical_documents.views.translate_explanation_text")
    def test_translate_document_success(self, mock_translate):
        # Set document as already completed with simplified English text
        self.document.status = "COMPLETED"
        self.document.simplified_explanation = "Take 1 tablet after food."
        self.document.translated_explanation = "खाने के बाद 1 गोली लें।"
        self.document.translated_language = "Hindi"
        self.document.save()

        mock_translate.return_value = "जेवणानंतर १ गोळी घ्या."

        url = f"/api/documents/{self.document.id}/translate/"
        response = self.client.post(url, {"target_language": "Marathi"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.document.refresh_from_db()
        self.assertEqual(self.document.translated_language, "Marathi")
        self.assertEqual(self.document.translated_explanation, "जेवणानंतर १ गोळी घ्या.")

    @patch("medical_documents.views.answer_health_query")
    def test_health_assistant_query_success(self, mock_query):
        mock_query.return_value = {
            "urgency_level": "MILD",
            "urgency_badge": "🟢 Mild Care",
            "urgency_reason": "Simple common cold symptoms",
            "direct_answer": "Take warm water and rest.",
            "action_steps": ["Drink fluids", "Rest for 2 days"],
            "home_care_and_diet": ["Avoid cold items"],
            "when_to_see_doctor": ["If fever exceeds 102F"],
            "spoken_narration": "Take warm water and rest properly.",
        }

        url = "/api/documents/assistant/query/"
        response = self.client.post(
            url,
            {"query": "I have mild cold", "language": "Hindi", "include_prescriptions": True},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["response"]["urgency_level"], "MILD")
        self.assertEqual(response.data["query"], "I have mild cold")

        # Test query with specific selected_document_ids
        self.document.status = "COMPLETED"
        self.document.structured_data = {
            "doctor_or_hospital": "Dr. Sharma",
            "date": "2026-08-16",
            "medications": [{"name": "Paracetamol 500mg"}],
        }
        self.document.save()

        response_selected = self.client.post(
            url,
            {
                "query": "What is this medicine?",
                "language": "Hindi",
                "include_prescriptions": True,
                "selected_document_ids": [self.document.id],
            },
            format="json",
        )
        self.assertEqual(response_selected.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response_selected.data["linked_documents"]), 1)
        self.assertEqual(response_selected.data["linked_documents"][0]["id"], self.document.id)

        # Test history retrieval
        history_url = "/api/documents/assistant/history/"
        history_resp = self.client.get(history_url)
        self.assertEqual(history_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(history_resp.data), 2)

        # Test clear history
        clear_url = "/api/documents/assistant/clear/"
        clear_resp = self.client.post(clear_url)
        self.assertEqual(clear_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(self.client.get(history_url).data), 0)

    def test_translate_unanalyzed_document_fails(self):
        # Document is still pending and has no simplified_explanation
        url = f"/api/documents/{self.document.id}/translate/"
        response = self.client.post(url, {"target_language": "Marathi"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("not been analyzed yet", response.data["error"])
