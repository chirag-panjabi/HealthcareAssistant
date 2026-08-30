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

    def test_sync_medications_from_document(self):
        self.document.status = "COMPLETED"
        self.document.structured_data = {
            "medications": [
                {
                    "name": "Amoxicillin 500mg",
                    "dosage": "1 cap",
                    "timing": "1-0-1 (morning, night)",
                    "duration": "7 days",
                    "food_rules": "Take after food",
                },
                {
                    "name": "Pantoprazole 40mg",
                    "dosage": "1 tablet",
                    "timing": "1-0-0 (morning)",
                    "duration": "14 days",
                    "food_rules": "Take empty stomach before breakfast",
                },
            ]
        }
        self.document.save()

        url = f"/api/documents/medications/sync/{self.document.id}/"
        response = self.client.post(url, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["synced_count"], 2)

        from .models import MedicationSchedule
        schedules = MedicationSchedule.objects.filter(user=self.user)
        self.assertEqual(schedules.count(), 2)

        amox = schedules.get(medicine_name="Amoxicillin 500mg")
        self.assertTrue(amox.timing_morning)
        self.assertFalse(amox.timing_afternoon)
        self.assertTrue(amox.timing_night)
        self.assertEqual(amox.meal_instruction, "after_food")

        panto = schedules.get(medicine_name="Pantoprazole 40mg")
        self.assertTrue(panto.timing_morning)
        self.assertFalse(panto.timing_afternoon)
        self.assertFalse(panto.timing_night)
        self.assertEqual(panto.meal_instruction, "before_food")

    def test_today_dose_timeline_and_logging(self):
        from .models import MedicationSchedule

        sched = MedicationSchedule.objects.create(
            user=self.user,
            medicine_name="Paracetamol 650mg",
            dosage="1 tab",
            timing_morning=True,
            timing_night=True,
            meal_instruction="after_food",
        )

        timeline_url = "/api/documents/medications/today/"
        resp = self.client.get(timeline_url)

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["summary"]["total_doses"], 2)
        self.assertEqual(resp.data["summary"]["pending_doses"], 2)
        self.assertEqual(len(resp.data["slots"]["morning"]["items"]), 1)
        self.assertEqual(len(resp.data["slots"]["night"]["items"]), 1)

        # Log morning dose as TAKEN
        log_url = "/api/documents/medications/log/"
        log_resp = self.client.post(
            log_url,
            {"schedule_id": sched.id, "slot": "morning", "status": "TAKEN"},
            format="json",
        )
        self.assertEqual(log_resp.status_code, status.HTTP_200_OK)

        # Verify updated summary
        updated_timeline = self.client.get(timeline_url)
        self.assertEqual(updated_timeline.data["summary"]["taken_doses"], 1)
        self.assertEqual(updated_timeline.data["summary"]["adherence_rate"], 50)
        self.assertEqual(updated_timeline.data["slots"]["morning"]["items"][0]["status"], "TAKEN")

    def test_emergency_hotlines_endpoint(self):
        url = "/api/documents/emergency/hotlines/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("hotlines", response.data)
        hotline_numbers = [h["number"] for h in response.data["hotlines"]]
        self.assertIn("108", hotline_numbers)
        self.assertIn("112", hotline_numbers)
        self.assertIn("104", hotline_numbers)

    def test_first_aid_protocols_endpoint(self):
        url = "/api/documents/emergency/first-aid/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("protocols", response.data)
        protocol_ids = [p["id"] for p in response.data["protocols"]]
        self.assertIn("snakebite", protocol_ids)
        self.assertIn("burns", protocol_ids)
        self.assertIn("heart_attack", protocol_ids)
        self.assertIn("choking", protocol_ids)

        snakebite = next(p for p in response.data["protocols"] if p["id"] == "snakebite")
        self.assertIn("dos", snakebite)
        self.assertIn("donts", snakebite)
        self.assertIn("audio_script", snakebite)

    def test_nearby_facilities_endpoint_with_coordinates(self):
        from .models import HealthcareFacility
        HealthcareFacility.objects.create(
            name="Test PHC",
            facility_type="PHC",
            state="Maharashtra",
            district="Pune",
            address="Test Address",
            phone="108",
            latitude=18.5204,
            longitude=73.8567,
        )

        url = "/api/documents/emergency/facilities/?lat=18.5200&lng=73.8560&district=Pune"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["count"], 1)
        first_fac = response.data["facilities"][0]
        self.assertIsNotNone(first_fac.get("distance_km"))

    def test_health_education_guides_endpoint(self):
        url = "/api/documents/education/guides/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("guides", response.data)
        guide_ids = [g["id"] for g in response.data["guides"]]
        self.assertIn("maternal_care", guide_ids)
        self.assertIn("ors_diarrhea", guide_ids)
        self.assertIn("seasonal_prevention", guide_ids)
        self.assertIn("chronic_lifestyle", guide_ids)

        maternal = next(g for g in response.data["guides"] if g["id"] == "maternal_care")
        self.assertIn("danger_signs", maternal)
        self.assertIn("audio_script", maternal)
        self.assertGreaterEqual(len(maternal["danger_signs"]), 3)

    def test_immunization_schedule_calculation(self):
        url = "/api/documents/education/immunization/?dob=2024-01-01"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["dob"], "2024-01-01")
        self.assertIn("schedule", response.data)
        self.assertIn("summary", response.data)
        self.assertGreaterEqual(response.data["summary"]["total_vaccines"], 10)

        # First milestone should be At Birth
        first_milestone = response.data["schedule"][0]
        self.assertEqual(first_milestone["milestone"], "At Birth")
        vac_codes = [v["code"] for v in first_milestone["vaccines"]]
        self.assertIn("BCG", vac_codes)
        self.assertIn("OPV_0", vac_codes)

    def test_child_profile_crud_and_vaccine_toggle(self):
        self.client.force_authenticate(user=self.user)

        # 1. Create Child Profile
        create_res = self.client.post(
            "/api/documents/education/children/",
            {
                "name": "Little Aarav",
                "date_of_birth": "2024-06-15",
                "gender": "M",
                "birth_weight_kg": 3.2,
                "blood_group": "B+",
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        child_id = create_res.data["id"]

        # 2. Toggle vaccine dose to COMPLETED
        toggle_res = self.client.post(
            f"/api/documents/education/children/{child_id}/doses/BCG/",
            {
                "status": "COMPLETED",
                "administered_at": "Chandan Nagar PHC",
                "notes": "Given at birth without adverse reaction",
            },
            format="json",
        )
        self.assertEqual(toggle_res.status_code, status.HTTP_200_OK)
        self.assertEqual(toggle_res.data["record"]["status"], "COMPLETED")

        # 3. Retrieve immunization schedule for this child and check completed count
        sched_res = self.client.get(f"/api/documents/education/immunization/?child_id={child_id}")
        self.assertEqual(sched_res.status_code, status.HTTP_200_OK)
        self.assertEqual(sched_res.data["child_info"]["name"], "Little Aarav")
        self.assertGreaterEqual(sched_res.data["summary"]["completed"], 1)
