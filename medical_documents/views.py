from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import MedicalDocument
from .serializers import (
    MedicalDocumentSerializer,
    ProcessDocumentRequestSerializer,
    TranslateDocumentRequestSerializer,
)
from .services import (
    analyze_medical_document,
    answer_health_query,
    translate_explanation_text,
)


class MedicalDocumentUploadView(generics.CreateAPIView):

    queryset = MedicalDocument.objects.all()

    serializer_class = MedicalDocumentSerializer

    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        import mimetypes

        uploaded_file = self.request.FILES.get("file")
        if not uploaded_file:
            raise serializers.ValidationError({"file": "No file was uploaded."})

        content_type = getattr(uploaded_file, "content_type", "") or ""
        if not content_type or content_type == "application/octet-stream":
            content_type = mimetypes.guess_type(uploaded_file.name)[0] or "image/jpeg"

        serializer.save(
            user=self.request.user,
            document_name=uploaded_file.name,
            document_type=content_type[:100],
            document_category="Prescription",
        )


class MedicalDocumentListView(generics.ListAPIView):
    serializer_class = MedicalDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MedicalDocument.objects.filter(user=self.request.user).order_by("-uploaded_at")


class MedicalDocumentDetailView(generics.RetrieveAPIView):
    serializer_class = MedicalDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MedicalDocument.objects.filter(user=self.request.user)


class MedicalDocumentDeleteView(generics.DestroyAPIView):
    serializer_class = MedicalDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MedicalDocument.objects.filter(user=self.request.user)


class ProcessDocumentView(APIView):
    """
    Triggers Gemini Multimodal Vision analysis on the uploaded medical document.
    Extracts text, generates plain-language explanations, parses structured medicines,
    and translates into the patient's preferred local/rural language.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            document = MedicalDocument.objects.get(pk=pk, user=request.user)
        except MedicalDocument.DoesNotExist:
            return Response(
                {"error": "Document not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ProcessDocumentRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        target_lang = (
            serializer.validated_data.get("target_language")
            or getattr(request.user, "language_preference", "Hindi")
            or "Hindi"
        )

        document.status = "PROCESSING"
        document.error_message = None
        document.save(update_fields=["status", "error_message"])

        try:
            result = analyze_medical_document(
                image_path=document.file.path,
                target_language=target_lang,
            )

            document.status = "COMPLETED"
            document.raw_text = result["raw_text"]
            document.simplified_explanation = result["simplified_explanation"]
            document.structured_data = result["structured_data"]
            document.document_category = result["structured_data"].get("document_category") or "Prescription"
            document.translated_explanation = result["translated_explanation"]
            document.translated_language = result["translated_language"]
            document.processed_at = timezone.now()
            document.error_message = None
            document.save()

            return Response(
                MedicalDocumentSerializer(document).data,
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            document.status = "FAILED"
            document.error_message = str(e)
            document.save(update_fields=["status", "error_message"])
            return Response(
                {
                    "error": "Failed to analyze document.",
                    "detail": str(e),
                    "document": MedicalDocumentSerializer(document).data,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


class TranslateDocumentView(APIView):
    """
    Translates an existing simplified medical explanation into a requested local/rural language.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            document = MedicalDocument.objects.get(pk=pk, user=request.user)
        except MedicalDocument.DoesNotExist:
            return Response(
                {"error": "Document not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TranslateDocumentRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target_lang = serializer.validated_data["target_language"]

        # If document has not been processed yet, process it first
        if not document.simplified_explanation:
            return Response(
                {
                    "error": "Document has not been analyzed yet. Please process the document first."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            translated_text = translate_explanation_text(
                text=document.simplified_explanation,
                target_language=target_lang,
            )

            document.translated_explanation = translated_text
            document.translated_language = target_lang
            document.save(update_fields=["translated_explanation", "translated_language"])

            return Response(
                MedicalDocumentSerializer(document).data,
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            return Response(
                {
                    "error": "Failed to translate explanation.",
                    "detail": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


class HealthAssistantQueryView(APIView):
    """
    Accepts patient symptoms or health questions, enriches with their active prescriptions
    if enabled, queries Gemini with clinical triage guardrails, and returns structured guidance.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        from .models import HealthChatMessage, HealthChatSession
        from .serializers import HealthAssistantQueryRequestSerializer

        serializer = HealthAssistantQueryRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        query_text = serializer.validated_data["query"]
        target_language = serializer.validated_data.get("language", "Hindi")
        include_prescriptions = serializer.validated_data.get("include_prescriptions", True)
        selected_doc_ids = serializer.validated_data.get("selected_document_ids", [])

        # Retrieve or create session for user
        session, _ = HealthChatSession.objects.get_or_create(
            user=request.user,
            defaults={"language": target_language, "title": "Health Assistant Chat"},
        )

        # Gather patient prescription context if requested
        prescription_context = []
        linked_docs_meta = []
        if include_prescriptions:
            docs_query = MedicalDocument.objects.filter(
                user=request.user, status="COMPLETED"
            )
            if selected_doc_ids:
                docs_query = docs_query.filter(id__in=selected_doc_ids)

            user_docs = docs_query.order_by("-uploaded_at")[:5]
            for doc in user_docs:
                struct = doc.structured_data or {}
                linked_docs_meta.append({
                    "id": doc.id,
                    "document_name": doc.document_name,
                    "doctor": struct.get("doctor_or_hospital"),
                    "date": struct.get("date"),
                    "med_count": len(struct.get("medications", [])),
                })
                prescription_context.append({
                    "document_id": doc.id,
                    "document_name": doc.document_name,
                    "doctor": struct.get("doctor_or_hospital"),
                    "diagnosis": struct.get("diagnosis_or_findings"),
                    "medications": struct.get("medications", []),
                    "advice": struct.get("doctor_advice", []),
                })

        try:
            ai_response = answer_health_query(
                user_query=query_text,
                target_language=target_language,
                prescription_context=prescription_context if prescription_context else None,
            )

            # Record message in database
            msg = HealthChatMessage.objects.create(
                session=session,
                sender="assistant",
                query_text=query_text,
                response_data=ai_response,
            )

            return Response(
                {
                    "message_id": msg.id,
                    "query": query_text,
                    "language": target_language,
                    "response": ai_response,
                    "linked_documents": linked_docs_meta,
                    "created_at": msg.created_at,
                },
                status=status.HTTP_200_OK,
            )
        except Exception as e:
            return Response(
                {"error": "Failed to get response from Health Assistant.", "detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class HealthAssistantHistoryView(APIView):
    """
    Returns the message history of the user's Health Assistant conversation.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from .models import HealthChatMessage, HealthChatSession

        session = HealthChatSession.objects.filter(user=request.user).first()
        if not session:
            return Response([], status=status.HTTP_200_OK)

        messages = session.messages.all().order_by("created_at")
        results = [
            {
                "id": m.id,
                "sender": m.sender,
                "query": m.query_text,
                "response": m.response_data,
                "created_at": m.created_at,
            }
            for m in messages
        ]
        return Response(results, status=status.HTTP_200_OK)


class HealthAssistantClearView(APIView):
    """
    Clears the user's Health Assistant conversation history.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        from .models import HealthChatSession

        HealthChatSession.objects.filter(user=request.user).delete()
        return Response({"message": "Health Assistant history cleared."}, status=status.HTTP_200_OK)


def _parse_medication_timings(timing_val):
    if isinstance(timing_val, dict):
        m = bool(timing_val.get("morning"))
        a = bool(timing_val.get("afternoon"))
        n = bool(timing_val.get("night"))
        if not (m or a or n):
            m, n = True, True
        return m, a, n

    if isinstance(timing_val, (list, tuple)):
        timing_str = " ".join(str(x) for x in timing_val)
    else:
        timing_str = str(timing_val or "")

    t = timing_str.lower().strip()
    m, a, n = False, False, False

    if "1-0-1" in t or "1 - 0 - 1" in t:
        return True, False, True
    if "1-1-1" in t or "1 - 1 - 1" in t:
        return True, True, True
    if "1-0-0" in t or "1 - 0 - 0" in t:
        return True, False, False
    if "0-0-1" in t or "0 - 0 - 1" in t:
        return False, False, True
    if "0-1-0" in t or "0 - 1 - 0" in t:
        return False, True, False

    if any(k in t for k in ["morning", "सुबह", "सकाळी", "सवार", "breakfast", "am"]):
        m = True
    if any(k in t for k in ["afternoon", "दोपहर", "दुपारी", "बपोर", "lunch", "noon"]):
        a = True
    if any(k in t for k in ["night", "रात", "रात्री", "रात्रे", "bed", "dinner", "pm"]):
        n = True

    if "tds" in t or "tid" in t or "thrice" in t:
        m, a, n = True, True, True
    elif "bd" in t or "bid" in t or "twice" in t:
        m, n = True, True
    elif "od" in t or "once" in t:
        m = True

    # Default if nothing matched
    if not (m or a or n):
        m, n = True, True

    return m, a, n


def _parse_meal_instruction(food_val):
    if isinstance(food_val, (list, tuple)):
        food_str = " ".join(str(x) for x in food_val)
    else:
        food_str = str(food_val or "")

    f = food_str.lower().strip()
    if any(k in f for k in ["before", "empty", "खाली", "आधी", "પહેલા", "before_food"]):
        return "before_food"
    if any(k in f for k in ["with", "during", "साथ", "with_food"]):
        return "with_food"
    if "anytime" in f:
        return "anytime"
    return "after_food"


class SyncMedicationsFromDocumentView(APIView):
    """
    Auto-generates active MedicationSchedule records from a completed MedicalDocument's structured_data.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, doc_id):
        from .models import MedicationSchedule

        try:
            doc = MedicalDocument.objects.get(id=doc_id, user=request.user)
        except MedicalDocument.DoesNotExist:
            return Response(
                {"error": "Prescription document not found or access denied."},
                status=status.HTTP_404_NOT_FOUND,
            )

        structured = doc.structured_data or {}
        medications = (
            structured.get("medications")
            or structured.get("structured_data", {}).get("medications", [])
            or []
        )

        if not medications:
            return Response(
                {"message": "No structured medications found in this document to sync.", "synced_count": 0},
                status=status.HTTP_200_OK,
            )

        synced_records = []
        for med in medications:
            if not isinstance(med, dict):
                continue

            name = med.get("name") or med.get("medicine_name")
            if not name:
                continue

            dosage = str(med.get("dosage") or "1 dose")
            timing_val = med.get("timing")
            duration = str(med.get("duration") or "5 days")
            food_rules = (
                med.get("meal_instruction")
                or med.get("food_rules")
                or med.get("instructions")
                or med.get("purpose_or_notes")
                or ""
            )
            if isinstance(food_rules, list):
                food_rules = ", ".join(str(x) for x in food_rules)
            else:
                food_rules = str(food_rules)

            m_flag, a_flag, n_flag = _parse_medication_timings(timing_val)
            meal_instr = _parse_meal_instruction(food_rules)

            # Avoid exact duplicate for the same user and document
            schedule, _ = MedicationSchedule.objects.update_or_create(
                user=request.user,
                document=doc,
                medicine_name=name,
                defaults={
                    "dosage": dosage,
                    "meal_instruction": meal_instr,
                    "duration": duration,
                    "timing_morning": m_flag,
                    "timing_afternoon": a_flag,
                    "timing_night": n_flag,
                    "purpose_or_notes": food_rules or f"Prescribed in {doc.document_name}",
                    "is_active": True,
                },
            )
            synced_records.append(schedule)

        return Response(
            {
                "message": f"Successfully synced {len(synced_records)} medication schedule(s) from {doc.document_name}.",
                "synced_count": len(synced_records),
            },
            status=status.HTTP_201_CREATED,
        )


class TodayDoseTimelineView(APIView):
    """
    Returns today's dose timeline grouped into Morning, Afternoon, and Night slots,
    with adherence calculation, streaks, and upcoming next dose.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from django.utils import timezone
        from .models import DoseLog, MedicationSchedule

        today = timezone.localdate()
        schedules = MedicationSchedule.objects.filter(
            user=request.user, is_active=True
        )

        logs = DoseLog.objects.filter(user=request.user, date=today)
        log_map = {(log.schedule_id, log.slot): log for log in logs}

        def build_slot_items(slot_name, time_str, flag_attr):
            items = []
            for s in schedules:
                if getattr(s, flag_attr, False):
                    log = log_map.get((s.id, slot_name))
                    items.append({
                        "schedule_id": s.id,
                        "medicine_name": s.medicine_name,
                        "dosage": s.dosage,
                        "meal_instruction": s.meal_instruction,
                        "duration": s.duration,
                        "slot": slot_name,
                        "scheduled_time": time_str,
                        "status": log.status if log else "PENDING",
                        "taken_at": log.taken_at if log else None,
                        "notes": log.notes if log else s.purpose_or_notes,
                        "document_name": s.document.document_name if s.document else None,
                    })
            return items

        morning_items = build_slot_items("morning", "08:00 AM", "timing_morning")
        afternoon_items = build_slot_items("afternoon", "01:30 PM", "timing_afternoon")
        night_items = build_slot_items("night", "08:30 PM", "timing_night")

        all_items = morning_items + afternoon_items + night_items
        total_doses = len(all_items)
        taken_doses = sum(1 for item in all_items if item["status"] == "TAKEN")
        skipped_doses = sum(1 for item in all_items if item["status"] == "SKIPPED")
        pending_doses = sum(1 for item in all_items if item["status"] == "PENDING")

        adherence_rate = (
            round((taken_doses / total_doses) * 100) if total_doses > 0 else 100
        )

        # Calculate simple consecutive day streak
        streak_days = 1 if taken_doses > 0 else 0
        current_check_date = today - timezone.timedelta(days=1)
        for _ in range(30):
            past_logs = DoseLog.objects.filter(
                user=request.user, date=current_check_date, status="TAKEN"
            )
            if past_logs.exists():
                streak_days += 1
                current_check_date -= timezone.timedelta(days=1)
            else:
                break

        # Calculate next upcoming dose based on current hour
        current_hour = timezone.localtime().hour
        next_dose = None
        if current_hour < 11:
            pending_in_slot = [i for i in morning_items if i["status"] == "PENDING"]
            if pending_in_slot:
                next_dose = {
                    "slot_label": "Morning",
                    "time": "08:00 AM",
                    "medicines": [i["medicine_name"] for i in pending_in_slot],
                }
        elif current_hour < 16:
            pending_in_slot = [i for i in afternoon_items if i["status"] == "PENDING"]
            if pending_in_slot:
                next_dose = {
                    "slot_label": "Afternoon",
                    "time": "01:30 PM",
                    "medicines": [i["medicine_name"] for i in pending_in_slot],
                }
        if not next_dose and current_hour < 23:
            pending_in_slot = [i for i in night_items if i["status"] == "PENDING"]
            if pending_in_slot:
                next_dose = {
                    "slot_label": "Night",
                    "time": "08:30 PM",
                    "medicines": [i["medicine_name"] for i in pending_in_slot],
                }

        return Response({
            "date": today.isoformat(),
            "summary": {
                "total_doses": total_doses,
                "taken_doses": taken_doses,
                "skipped_doses": skipped_doses,
                "pending_doses": pending_doses,
                "adherence_rate": adherence_rate,
                "streak_days": streak_days,
                "next_dose": next_dose,
            },
            "slots": {
                "morning": {
                    "label": "Morning (सुबह / सकाळी)",
                    "time": "08:00 AM",
                    "icon": "☀️",
                    "items": morning_items,
                },
                "afternoon": {
                    "label": "Afternoon (दोपहर / दुपारी)",
                    "time": "01:30 PM",
                    "icon": "🌤️",
                    "items": afternoon_items,
                },
                "night": {
                    "label": "Night (रात / रात्री)",
                    "time": "08:30 PM",
                    "icon": "🌙",
                    "items": night_items,
                },
            },
        }, status=status.HTTP_200_OK)


class LogDoseStatusView(APIView):
    """
    Logs or updates the status of a specific dose (TAKEN, SKIPPED, PENDING).
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        from django.utils import timezone
        from .models import DoseLog, MedicationSchedule
        from .serializers import LogDoseRequestSerializer

        serializer = LogDoseRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        schedule_id = data["schedule_id"]
        slot = data["slot"]
        stat = data["status"]
        date = data.get("date") or timezone.localdate()
        notes = data.get("notes", "")

        try:
            schedule = MedicationSchedule.objects.get(id=schedule_id, user=request.user)
        except MedicationSchedule.DoesNotExist:
            return Response(
                {"error": "Medication schedule not found or access denied."},
                status=status.HTTP_404_NOT_FOUND,
            )

        taken_at = timezone.now() if stat == "TAKEN" else None

        log, _ = DoseLog.objects.update_or_create(
            schedule=schedule,
            user=request.user,
            date=date,
            slot=slot,
            defaults={
                "status": stat,
                "taken_at": taken_at,
                "notes": notes,
            },
        )

        return Response(
            {
                "message": f"Dose marked as {stat}.",
                "log": {
                    "id": log.id,
                    "schedule_id": schedule.id,
                    "slot": slot,
                    "status": log.status,
                    "taken_at": log.taken_at,
                },
            },
            status=status.HTTP_200_OK,
        )


class MedicationScheduleListCreateView(APIView):
    """
    Lists all medication schedules or creates a manual reminder.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from .models import MedicationSchedule
        from .serializers import MedicationScheduleSerializer

        schedules = MedicationSchedule.objects.filter(user=request.user)
        serializer = MedicationScheduleSerializer(schedules, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        from .serializers import MedicationScheduleSerializer

        serializer = MedicationScheduleSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MedicationScheduleDetailView(APIView):
    """
    Retrieves, updates, or deletes a specific medication schedule.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk, user):
        from .models import MedicationSchedule
        try:
            return MedicationSchedule.objects.get(pk=pk, user=user)
        except MedicationSchedule.DoesNotExist:
            return None

    def get(self, request, pk):
        from .serializers import MedicationScheduleSerializer

        sched = self.get_object(pk, request.user)
        if not sched:
            return Response({"error": "Schedule not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = MedicationScheduleSerializer(sched)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        sched = self.get_object(pk, request.user)
        if not sched:
            return Response({"error": "Schedule not found."}, status=status.HTTP_404_NOT_FOUND)
        sched.delete()
        return Response({"message": "Medication schedule removed."}, status=status.HTTP_200_OK)


class EmergencyHotlinesView(APIView):
    """
    Returns verified national and state medical emergency hotlines.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        hotlines = [
            {
                "number": "108",
                "label": "National Ambulance & Emergency",
                "hindi_label": "108 एम्बुलेंस व आपातकालीन सेवा",
                "tel": "tel:108",
                "category": "AMBULANCE",
                "badge": "24/7 FREE",
                "description": "Toll-free emergency medical response service across Indian states with on-board EMT support.",
                "color": "#dc2626",
            },
            {
                "number": "112",
                "label": "All-in-One Emergency Helpline",
                "hindi_label": "112 राष्ट्रीय आपातकालीन नंबर",
                "tel": "tel:112",
                "category": "DISPATCH",
                "badge": "PAN-INDIA",
                "description": "Unified national emergency number for immediate Police, Fire, and Ambulance dispatch.",
                "color": "#b91c1c",
            },
            {
                "number": "104",
                "label": "Health Advice & Tele-Doctor Helpline",
                "hindi_label": "104 स्वास्थ्य सलाह व डॉक्टर परामर्श",
                "tel": "tel:104",
                "category": "ADVICE",
                "badge": "TELE-HEALTH",
                "description": "Free clinical guidance, first-aid advice, and medical consultation from registered nurses & doctors.",
                "color": "#059669",
            },
            {
                "number": "1800-11-6117",
                "label": "Poison Information Centre (AIIMS)",
                "hindi_label": "विषाक्तता सूचना केंद्र (AIIMS दिल्ली)",
                "tel": "tel:1800116117",
                "category": "POISON",
                "badge": "AIIMS DELHI",
                "description": "National toxicity helpline for accidental poisoning, chemical ingestion, pesticides, and snakebites.",
                "color": "#7c3aed",
            },
            {
                "number": "1098",
                "label": "Childline Emergency Support",
                "hindi_label": "1098 चाइल्डलाइन बाल सहायता",
                "tel": "tel:1098",
                "category": "CHILD",
                "badge": "CHILDREN",
                "description": "24/7 emergency care and protection helpline for children in distress or urgent medical situations.",
                "color": "#d97706",
            },
            {
                "number": "181",
                "label": "Women's Emergency & Safety Helpline",
                "hindi_label": "181 महिला सुरक्षा व आपातकालीन नंबर",
                "tel": "tel:181",
                "category": "WOMEN",
                "badge": "24/7 SUPPORT",
                "description": "Emergency support, medical aid, and crisis intervention for women across all Indian states.",
                "color": "#db2777",
            },
        ]
        return Response({"hotlines": hotlines}, status=status.HTTP_200_OK)


class FirstAidProtocolsView(APIView):
    """
    Returns clinical step-by-step first aid guides with audio narrations for rural hazards.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        protocols = [
            {
                "id": "snakebite",
                "title": "Snakebite Emergency Protocol",
                "hindi_title": "सर्पदंश (सांप का काटना) प्राथमिक उपचार",
                "icon": "🐍",
                "urgency": "CRITICAL - Call 108 Immediately",
                "summary": "Immediate immobilization and rapid transport to an Anti-Snake Venom (ASV) centre. Do not attempt dangerous folk remedies.",
                "steps": [
                    "Reassure the victim and keep them completely calm and still. Movement accelerates venom absorption into blood.",
                    "Immobilize the bitten limb using a splint or firm cardboard and crepe bandage, keeping it still like a broken bone.",
                    "Remove rings, anklets, bracelets, watches, and tight clothing from the bitten limb before swelling starts.",
                    "Keep the bitten limb positioned at or slightly below heart level.",
                    "Call 108 Ambulance immediately or transport safely on a stretcher/vehicle to the nearest PHC or Civil Hospital having Anti-Snake Venom.",
                ],
                "dos": [
                    "Keep the patient calm and strictly immobile.",
                    "Note the snake's color and head shape from a safe distance if possible (do NOT try to catch it).",
                    "Take the patient directly to a government PHC/Hospital with ASV stock.",
                ],
                "donts": [
                    "DO NOT tie a tight tourniquet (can cause severe gangrene and amputation).",
                    "DO NOT cut, bleed, or suck the bite wound with mouth or suction cups.",
                    "DO NOT apply ice, herbal pastes, cow dung, lime, or electric shocks.",
                    "DO NOT give painkillers like aspirin or alcohol/caffeine drinks.",
                ],
                "audio_script": "Snakebite emergency: Keep the patient completely still and quiet. Immobilize the bitten arm or leg with a splint. Remove all rings and tight clothing before swelling. Do not tie a tourniquet, do not cut, and do not suck the wound. Transport immediately to the nearest hospital with Anti-Snake Venom.",
            },
            {
                "id": "burns",
                "title": "Severe Burns & Scalds",
                "hindi_title": "जलने व झुलसने पर प्राथमिक उपचार",
                "icon": "🔥",
                "urgency": "URGENT - Cool Immediately",
                "summary": "Cool the burn under gentle running water for 15-20 minutes. Protect damaged skin from infection.",
                "steps": [
                    "Immediately hold the burned area under cool, clean, gentle running tap water for at least 15 to 20 minutes.",
                    "Carefully remove loose clothing and jewelry around the burn before swelling sets in. If cloth is stuck to the skin, DO NOT tear it off.",
                    "Loosely cover the burned area with a clean, lint-free plastic wrap or clean sterile cotton cloth.",
                    "Keep the patient warm with a clean blanket on unburned areas to prevent hypothermia.",
                    "Rush to a health centre immediately if burn is on the face, hands, joints, or is larger than the victim's palm.",
                ],
                "dos": [
                    "Use cool running tap water continuously for 15-20 minutes.",
                    "Keep the burn loosely covered with clean, sterile material.",
                    "Seek medical evaluation for all electrical, chemical, or deep burns.",
                ],
                "donts": [
                    "DO NOT apply ice, ice-cold water, or iced towels (causes deep tissue damage).",
                    "DO NOT apply toothpaste, oil, butter, ink, or turmeric powder.",
                    "DO NOT burst or peel any blisters that form.",
                ],
                "audio_script": "Burn care first aid: Immediately place the burn under cool running tap water for fifteen to twenty minutes. Remove rings and tight clothes gently. Cover loosely with clean cloth. Do not apply ice, toothpaste, or oil. Seek hospital care immediately.",
            },
            {
                "id": "heart_attack",
                "title": "Chest Pain & Suspected Heart Attack",
                "hindi_title": "सीने में दर्द व हार्ट अटैक आपातकाल",
                "icon": "🫀",
                "urgency": "CRITICAL - Every Minute Counts",
                "summary": "Recognize chest heaviness radiating to left arm or jaw, sit victim in W-position, call 108 immediately.",
                "steps": [
                    "Call 108 Ambulance immediately. Inform the operator of suspected cardiac arrest.",
                    "Sit the person down comfortably on the floor, leaning back against a wall with knees bent and head supported (W-position).",
                    "Loosen tight collar, belt, and clothing to ease breathing.",
                    "If the patient is conscious and has NO allergy or active bleeding, give 1 adult chewable Aspirin/Disprin (300mg) to chew and swallow.",
                    "Keep the patient calm and stay with them. If they become unconscious and stop breathing, begin CPR chest compressions immediately (100 to 120 beats per minute).",
                ],
                "dos": [
                    "Sit patient comfortably on floor with knees bent.",
                    "Give chewable Aspirin 300mg if available and no known contraindications.",
                    "Keep room well-ventilated and calm.",
                ],
                "donts": [
                    "DO NOT let the patient walk, exert, or drive themselves.",
                    "DO NOT dismiss chest tightness, jaw ache, or cold sweat as simple acidity.",
                    "DO NOT give water or food if patient is drowsy.",
                ],
                "audio_script": "Heart attack emergency: Call 108 immediately. Sit the patient on the floor leaning against a wall with knees bent. Loosen tight clothes. If conscious and not allergic, give one Aspirin 300 milligram tablet to chew. Keep calm and do not let the patient walk.",
            },
            {
                "id": "choking",
                "title": "Choking & Airway Blockage",
                "hindi_title": "गले में खाना या वस्तु अटकना (चोकिंग)",
                "icon": "👶",
                "urgency": "IMMEDIATE - Clear Airway",
                "summary": "Rapid combination of 5 back blows and 5 abdominal thrusts (Heimlich maneuver) to dislodge obstruction.",
                "steps": [
                    "If the victim can cough or speak, encourage them to cough forcefully. Do NOT interfere.",
                    "If unable to speak, breathe, or cough: Stand behind them and lean them slightly forward. Deliver 5 firm blows between their shoulder blades using the heel of your hand.",
                    "If still blocked: Perform 5 Heimlich abdominal thrusts. Place a clenched fist just above the navel, grasp with other hand, and pull sharply inward and upward.",
                    "Alternate 5 back blows and 5 abdominal thrusts until the object pops out or the person breathes normally.",
                    "For infants under 1 year: Rest infant face-down along your forearm supporting head, give 5 gentle back slaps, then flip onto back and give 5 chest thrusts with 2 fingers.",
                ],
                "dos": [
                    "Act quickly when someone clutches their neck in silence.",
                    "Alternate between 5 back blows and 5 abdominal thrusts.",
                    "Support infant's head securely during blows.",
                ],
                "donts": [
                    "DO NOT perform blind finger sweeps in the mouth (can push object deeper).",
                    "DO NOT give water to drink while someone is actively choking.",
                    "DO NOT perform adult Heimlich thrusts on infants under 1 year.",
                ],
                "audio_script": "Choking emergency: If the person cannot breathe, give five sharp blows between their shoulder blades. Then perform five abdominal thrusts inward and upward above the navel. Alternate five back blows and five thrusts until the airway is clear.",
            },
            {
                "id": "heat_stroke",
                "title": "Severe Heat Stroke & Dehydration",
                "hindi_title": "लू लगना व तेज गर्मी से बेहोशी",
                "icon": "☀️",
                "urgency": "HIGH - Rapid Body Cooling",
                "summary": "Move to shade, aggressively sponge with cool water, fan continuously, and provide ORS rehydration if conscious.",
                "steps": [
                    "Move the victim immediately away from the sun into cool shade, a breezy area, or a fan-cooled room.",
                    "Remove heavy or tight outer clothing to expose as much skin as possible.",
                    "Rapidly cool the body: Sponge or sprinkle cool (not freezing) water all over the skin and fan vigorously.",
                    "Place cool damp cloths or wrapped ice packs on the neck, underarms, and groin where major blood vessels circulate.",
                    "If conscious and alert, offer sips of ORS (Oral Rehydration Solution), salted lemon water, or coconut water.",
                ],
                "dos": [
                    "Prioritize rapid cooling of the patient's skin.",
                    "Fan continuously to assist evaporative cooling.",
                    "Keep patient lying down with feet slightly elevated.",
                ],
                "donts": [
                    "DO NOT pour ice-cold water directly over an unconscious patient.",
                    "DO NOT force fluids into someone who is confused, vomiting, or semi-conscious.",
                    "DO NOT give caffeine, soda, or heavy sugary beverages.",
                ],
                "audio_script": "Heat stroke care: Move the person into shade immediately. Remove excess clothing. Sponge the skin with cool water and fan continuously. Place cool wet cloths under the armpits and around the neck. Give sips of ORS solution if conscious.",
            },
            {
                "id": "bleeding",
                "title": "Severe Bleeding & Open Trauma",
                "hindi_title": "गंभीर घाव व अत्यधिक रक्तस्राव",
                "icon": "🩸",
                "urgency": "HIGH - Stop Blood Loss",
                "summary": "Continuous firm direct pressure with clean cloth and elevation of the wounded limb above heart level.",
                "steps": [
                    "Apply firm, steady, continuous direct pressure directly over the wound using a clean cloth, towel, or sterile gauze.",
                    "Elevate the bleeding limb above the level of the heart if no bone is broken.",
                    "Keep continuous pressure for at least 10 full minutes without lifting the cloth to check.",
                    "If blood soaks through, DO NOT remove the first cloth. Place additional clean cloths directly on top and press firmer.",
                    "Secure with a firm bandage and rush to the nearest Primary Health Centre or Hospital.",
                ],
                "dos": [
                    "Maintain continuous pressure for at least 10 minutes.",
                    "Keep the patient lying down to prevent dizziness or shock.",
                    "Wash hands and wear clean gloves if available.",
                ],
                "donts": [
                    "DO NOT remove large embedded objects like glass or knives from the wound (pack cloth around them).",
                    "DO NOT wash gaping deep wounds with untreated dirty water.",
                    "DO NOT remove blood-soaked cloths; always layer on top.",
                ],
                "audio_script": "Severe bleeding first aid: Press firmly and directly on the wound with a clean cloth. Hold pressure continuously for ten minutes. Elevate the bleeding limb above the heart. Do not remove the cloth if soaked, add more on top. Rush to the hospital.",
            },
        ]
        return Response({"protocols": protocols}, status=status.HTTP_200_OK)


class NearbyFacilitiesView(APIView):
    """
    Returns nearby rural health facilities (PHCs, CHCs, Hospitals, Pharmacies)
    optionally sorted by GPS distance.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        import math
        from .models import HealthcareFacility
        from .serializers import HealthcareFacilitySerializer

        qs = HealthcareFacility.objects.all()

        district = request.query_params.get("district")
        if district:
            qs = qs.filter(district__icontains=district.strip())

        state = request.query_params.get("state")
        if state:
            qs = qs.filter(state__icontains=state.strip())

        facility_type = request.query_params.get("type")
        if facility_type:
            qs = qs.filter(facility_type=facility_type.strip().upper())

        search = request.query_params.get("search")
        if search:
            qs = qs.filter(name__icontains=search.strip())

        # Check for GPS coordinates
        lat_str = request.query_params.get("lat")
        lng_str = request.query_params.get("lng")

        facilities = list(qs)

        if lat_str and lng_str:
            try:
                user_lat = float(lat_str)
                user_lng = float(lng_str)

                def haversine_km(lat1, lon1, lat2, lon2):
                    if lat2 is None or lon2 is None:
                        return float("inf")
                    R = 6371.0  # Earth radius in km
                    dlat = math.radians(lat2 - lat1)
                    dlon = math.radians(lon2 - lon1)
                    a = (
                        math.sin(dlat / 2) ** 2
                        + math.cos(math.radians(lat1))
                        * math.cos(math.radians(lat2))
                        * math.sin(dlon / 2) ** 2
                    )
                    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
                    return round(R * c, 2)

                for fac in facilities:
                    fac.distance_km = haversine_km(
                        user_lat, user_lng, fac.latitude, fac.longitude
                    )

                # Sort by distance
                facilities.sort(key=lambda f: getattr(f, "distance_km", float("inf")))
            except (ValueError, TypeError):
                for fac in facilities:
                    fac.distance_km = None
        else:
            for fac in facilities:
                fac.distance_km = None

        serializer = HealthcareFacilitySerializer(facilities, many=True)

        # Also provide unique districts and states for filters
        all_districts = list(
            HealthcareFacility.objects.values_list("district", flat=True)
            .distinct()
            .order_by("district")
        )
        all_states = list(
            HealthcareFacility.objects.values_list("state", flat=True)
            .distinct()
            .order_by("state")
        )

        return Response(
            {
                "count": len(facilities),
                "facilities": serializer.data,
                "districts": all_districts,
                "states": all_states,
            },
            status=status.HTTP_200_OK,
        )


class HealthEducationGuidesView(APIView):
    """
    Returns clinical preventive healthcare and maternal/child health education guides.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        guides = [
            {
                "id": "maternal_care",
                "title": "Maternal Care & Safe Pregnancy Journey",
                "hindi_title": "गर्भावस्था में सुरक्षित देखभाल व सावधानियाँ",
                "category": "MATERNAL",
                "icon": "🤰",
                "badge": "MOHFW GUIDELINES",
                "summary": "Essential trimester-by-trimester care, nutrition, Iron-Folic Acid tablets, and institutional delivery guidance to protect mother and child.",
                "sections": [
                    {
                        "heading": "1st Trimester (Months 1–3): Foundation & Folic Acid",
                        "points": [
                            "Start daily Folic Acid (500 mcg) tablets immediately to prevent brain and spinal birth defects.",
                            "Schedule your first Antenatal Care (ANC) checkup at the nearest Primary Health Centre (PHC) to register for your Mother & Child Protection (MCP) card.",
                            "Manage morning nausea by eating small, frequent dry meals (roasted chana, khakhra, toast) rather than large spicy meals.",
                            "Confirm pregnancy with a dating ultrasound between weeks 11 and 13.",
                        ],
                    },
                    {
                        "heading": "2nd Trimester (Months 4–6): Iron, Calcium & Baby Growth",
                        "points": [
                            "Take 1 Iron & Folic Acid (IFA) red tablet daily after meals (never on an empty stomach) to prevent maternal anemia.",
                            "Take Calcium (500mg) twice daily, but keep a 2-hour gap between Iron and Calcium tablets so both absorb properly.",
                            "Eat iron-rich foods: green leafy vegetables (palak, methi), lentils, jaggery, and sesame (til).",
                            "Receive your first Td (Tetanus & adult Diphtheria) vaccine injection.",
                        ],
                    },
                    {
                        "heading": "3rd Trimester (Months 7–9): Birth Preparedness & Kick Count",
                        "points": [
                            "Count fetal movements: you should feel at least 10 kicks or movements within a 2-hour period after meals.",
                            "Pack your hospital bag with MCP card, Aadhaar card, clean baby clothes, and sanitary pads.",
                            "Plan institutional delivery at a government PHC or District Hospital to avail Janani Suraksha Yojana (JSY) direct cash assistance.",
                            "Arrange 108 Ambulance transport ahead of time.",
                        ],
                    },
                ],
                "danger_signs": [
                    "Vaginal bleeding or spotting at any stage of pregnancy.",
                    "Severe, continuous headache with blurred vision or seeing spots (sign of pre-eclampsia/high BP).",
                    "Sudden heavy watery discharge or leaking from vagina before labor.",
                    "High fever with chills or foul-smelling vaginal discharge.",
                    "Marked decrease or absence of baby kicks/movements.",
                    "Severe swelling in face, hands, or sudden unexplained weight gain.",
                ],
                "audio_script": "Maternal care guide: In the first three months, take daily Folic acid to protect your baby's development. Register at your nearest Primary Health Centre for an MCP card. In the second and third trimesters, take Iron and Calcium tablets with a two-hour gap between them. If you experience bleeding, severe headache with blurred vision, high fever, or reduced baby kicks, rush to the hospital immediately.",
            },
            {
                "id": "ors_diarrhea",
                "title": "Home Diarrhea Management & ORS Lifesaver",
                "hindi_title": "दस्त और उल्टी में ओआरएस (ORS) व जिंक का सही उपयोग",
                "category": "CHILD_CARE",
                "icon": "💧",
                "badge": "WHO / UNICEF PROTOCOL",
                "summary": "Step-by-step guide to preparing Oral Rehydration Salts (ORS) correctly and administering 14-day Zinc to prevent infant dehydration deaths.",
                "sections": [
                    {
                        "heading": "Step 1: The Exact 1-Liter Water Rule",
                        "points": [
                            "Wash your hands thoroughly with soap and clean water before preparation.",
                            "Take exactly 1 Liter of clean drinking water (boiled and cooled is safest).",
                            "Pour the ENTIRE packet of WHO-standard ORS into the 1 Liter of water. Do NOT use half packets or guess water quantities.",
                            "Stir well until the salts dissolve completely. Do NOT add extra sugar, salt, or honey.",
                        ],
                    },
                    {
                        "heading": "Step 2: Feeding Rules (Spoon-by-Spoon)",
                        "points": [
                            "Give 1 to 2 teaspoons every 2 to 3 minutes for small babies using a clean spoon or cup.",
                            "Do NOT use feeding bottles as they introduce further bacterial infections.",
                            "If the child vomits, wait 10 minutes, then resume feeding ORS slowly spoon by spoon.",
                            "Discard any leftover prepared ORS solution after 24 hours and prepare a fresh 1-liter batch.",
                        ],
                    },
                    {
                        "heading": "Step 3: 14-Day Zinc Supplementation",
                        "points": [
                            "Give Zinc dispersible tablets for 14 continuous days, even if diarrhea stops after 2 days.",
                            "Dosage: Babies under 6 months = 10mg daily; Children 6 months to 5 years = 20mg daily.",
                            "Zinc rebuilds the gut lining, shortens diarrhea duration, and protects against future episodes for 3 months.",
                        ],
                    },
                ],
                "danger_signs": [
                    "Sunken eyes or dry mouth and tongue with no tears when crying.",
                    "Extreme lethargy, floppiness, or inability to wake up.",
                    "Child is unable to drink or breastfeed.",
                    "Pinching skin of the abdomen takes longer than 2 seconds to flatten back.",
                    "Blood in the stool or high continuous fever.",
                ],
                "audio_script": "ORS Preparation and Care: Dissolve one full packet of ORS in exactly one liter of clean boiled and cooled water. Stir until completely dissolved. Feed small babies spoon by spoon every few minutes. Give Zinc tablets daily for fourteen continuous days. If the baby has sunken eyes, is too weak to drink, or skin pinch is slow, rush to the hospital immediately.",
            },
            {
                "id": "seasonal_prevention",
                "title": "Seasonal Illness & Clean Water Rural Guide",
                "hindi_title": "मौसमी बीमारियाँ (डेंगू, मलेरिया, टाइफाइड) से बचाव",
                "category": "PREVENTIVE",
                "icon": "🦟",
                "badge": "RURAL HYGIENE",
                "summary": "Protect your family from mosquito-borne epidemics and waterborne infections during monsoon and harvest seasons.",
                "sections": [
                    {
                        "heading": "Mosquito Control (Dengue & Malaria)",
                        "points": [
                            "Empty, scrub, and dry all water coolers, overhead tanks, flower pots, and discarded tyres once every week (Dry Day).",
                            "Dengue mosquitoes (Aedes) bite during daytime; dress children in light-colored full-sleeve clothes and pants.",
                            "Sleep under insecticide-treated bed nets (ITNs), especially infants and elderly family members.",
                            "Cover all domestic water storage drums and earthen pots with tight lids.",
                        ],
                    },
                    {
                        "heading": "Safe Water & Food Hygiene (Typhoid & Jaundice)",
                        "points": [
                            "Bring drinking water to a rolling boil for at least 1 full minute before drinking.",
                            "Store drinking water in narrow-mouth vessels with a ladle to avoid dipping dirty fingers.",
                            "Always wash hands with soap before eating and after using the toilet or cleaning animals.",
                            "Avoid street food, cut fruits exposed to flies, and untreated canal or well water.",
                        ],
                    },
                ],
                "danger_signs": [
                    "High fever with shivering/chills recurring every 48 hours (Malaria sign).",
                    "Sudden severe joint and eye pain with red rashes (Dengue sign).",
                    "Yellowing of eyes and dark urine accompanied by nausea (Hepatitis/Jaundice).",
                    "Persistent high fever with extreme stomach pain and weakness (Typhoid).",
                ],
                "audio_script": "Seasonal prevention: Prevent dengue and malaria by emptying stagnant water containers weekly and sleeping under mosquito nets. Boil drinking water for one minute before use. Wash hands with soap before meals. If someone develops high fever with severe chills or joint pain, get a blood test at your Primary Health Centre.",
            },
            {
                "id": "chronic_lifestyle",
                "title": "Blood Pressure & Diabetes Rural Care",
                "hindi_title": "हाई बीपी और शुगर (डायबिटीज) का घरेलू प्रबंधन",
                "category": "CHRONIC_CARE",
                "icon": "🩺",
                "badge": "LIFESTYLE HEALTH",
                "summary": "Dietary habits, daily routine, and warning signs for managing Hypertension and Diabetes without expensive foods.",
                "sections": [
                    {
                        "heading": "High Blood Pressure (BP) Control",
                        "points": [
                            "Limit total daily salt intake to less than 1 teaspoon (5 grams) for the entire day.",
                            "Strictly avoid highly salted foods: pickles (achar), papad, salted fish, and packaged namkeen.",
                            "Eat potassium-rich natural foods: bananas, drumstick (sahjan/shevga), coconut water, and tomatoes.",
                            "Do not stop your BP medicines when you feel fine. BP is a silent condition that requires regular medication.",
                        ],
                    },
                    {
                        "heading": "Diabetes (Sugar) Rural Management",
                        "points": [
                            "Replace polished white rice and maida with whole millets: Bajra, Jowar, Ragi (Nachni), and broken wheat (daliya).",
                            "Myth Buster: Jaggery (gud) and honey raise blood sugar just as fast as white sugar; avoid them.",
                            "Walk briskly for 30 minutes every morning or evening after meals.",
                            "Check your feet every night before bed: look for small cuts, blisters, or numbness, as diabetic wounds heal very slowly.",
                        ],
                    },
                ],
                "danger_signs": [
                    "Sudden weakness, numbness, or drooping on one side of face or arm (Stroke alert - call 108).",
                    "Chest pressure radiating to left arm or back with cold sweats.",
                    "Fainting, trembling, profuse cold sweating (Low sugar / hypoglycemia - consume 3 spoons sugar immediately).",
                    "Non-healing foot wound or blackening of toes.",
                ],
                "audio_script": "High blood pressure and diabetes management: Reduce salt intake to less than one teaspoon a day and avoid papad and pickles. Replace white rice with millets like jowar and ragi. Walk thirty minutes daily. Never skip prescribed blood pressure or sugar medicines. Inspect your feet daily for cuts or blisters.",
            },
        ]
        return Response({"guides": guides}, status=status.HTTP_200_OK)


class ImmunizationScheduleView(APIView):
    """
    Computes India Universal Immunization Programme (UIP) schedule
    for a given date of birth or saved child profile.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        from datetime import datetime, timedelta
        from django.utils import timezone

        dob_str = request.query_params.get("dob")
        child_id = request.query_params.get("child_id")
        completed_codes = set()
        child_info = None

        if child_id and request.user.is_authenticated:
            from .models import ChildProfile
            try:
                child = ChildProfile.objects.get(id=child_id, user=request.user)
                dob = child.date_of_birth
                child_info = {
                    "id": child.id,
                    "name": child.name,
                    "gender": child.gender,
                    "dob": child.date_of_birth.strftime("%Y-%m-%d"),
                }
                completed_codes = set(
                    child.vaccine_doses.filter(status="COMPLETED").values_list("vaccine_code", flat=True)
                )
            except ChildProfile.DoesNotExist:
                return Response({"error": "Child profile not found."}, status=status.HTTP_404_NOT_FOUND)
        elif dob_str:
            try:
                dob = datetime.strptime(dob_str.strip(), "%Y-%m-%d").date()
            except ValueError:
                return Response({"error": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response(
                {"error": "Please provide ?dob=YYYY-MM-DD or ?child_id=<id>"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        today = timezone.localdate()

        # Calculate current age in days, months, years
        age_days = (today - dob).days
        age_years = age_days // 365
        remaining_days = age_days % 365
        age_months = remaining_days // 30
        age_display = (
            f"{age_years}y {age_months}m" if age_years > 0 else f"{age_months} months {remaining_days % 30} days"
        )

        UIP_MILESTONES = [
            {
                "milestone": "At Birth",
                "days_offset": 0,
                "vaccines": [
                    {
                        "code": "BCG",
                        "name": "BCG Vaccine",
                        "route": "Intradermal (Left Upper Arm)",
                        "protects_against": "Tuberculosis (TB) & TB Meningitis",
                        "dose": "0.1 ml (0.05 ml if under 1 month)",
                    },
                    {
                        "code": "OPV_0",
                        "name": "OPV Birth Dose",
                        "route": "Oral (2 drops)",
                        "protects_against": "Poliomyelitis (Infantile Paralysis)",
                        "dose": "2 drops oral",
                    },
                    {
                        "code": "HEPB_BIRTH",
                        "name": "Hepatitis B Birth Dose",
                        "route": "Intramuscular (Anterolateral Mid-thigh)",
                        "protects_against": "Hepatitis B Chronic Liver Infection",
                        "dose": "0.5 ml within 24 hours of birth",
                    },
                ],
            },
            {
                "milestone": "6 Weeks",
                "days_offset": 42,
                "vaccines": [
                    {
                        "code": "OPV_1",
                        "name": "OPV 1st Dose",
                        "route": "Oral (2 drops)",
                        "protects_against": "Polio Virus",
                        "dose": "2 drops",
                    },
                    {
                        "code": "PENTA_1",
                        "name": "Pentavalent 1",
                        "route": "Intramuscular (Left mid-thigh)",
                        "protects_against": "Diphtheria, Pertussis (Whooping Cough), Tetanus, Hep B, Hib Pneumonia",
                        "dose": "0.5 ml",
                    },
                    {
                        "code": "ROTA_1",
                        "name": "Rotavirus 1",
                        "route": "Oral (5 drops)",
                        "protects_against": "Severe Rotaviral Diarrhea",
                        "dose": "5 drops oral",
                    },
                    {
                        "code": "FIPV_1",
                        "name": "fIPV 1 (Fractional Inactivated Polio)",
                        "route": "Intradermal (Right upper arm)",
                        "protects_against": "Polio Injectable Protection",
                        "dose": "0.1 ml",
                    },
                    {
                        "code": "PCV_1",
                        "name": "PCV 1 (Pneumococcal Conjugate)",
                        "route": "Intramuscular (Right mid-thigh)",
                        "protects_against": "Severe Pneumonia & Brain Infection",
                        "dose": "0.5 ml",
                    },
                ],
            },
            {
                "milestone": "10 Weeks",
                "days_offset": 70,
                "vaccines": [
                    {
                        "code": "OPV_2",
                        "name": "OPV 2nd Dose",
                        "route": "Oral (2 drops)",
                        "protects_against": "Polio Virus",
                        "dose": "2 drops",
                    },
                    {
                        "code": "PENTA_2",
                        "name": "Pentavalent 2",
                        "route": "Intramuscular (Left mid-thigh)",
                        "protects_against": "Diphtheria, Pertussis, Tetanus, Hep B, Hib",
                        "dose": "0.5 ml",
                    },
                    {
                        "code": "ROTA_2",
                        "name": "Rotavirus 2",
                        "route": "Oral (5 drops)",
                        "protects_against": "Rotaviral Diarrhea",
                        "dose": "5 drops oral",
                    },
                ],
            },
            {
                "milestone": "14 Weeks",
                "days_offset": 98,
                "vaccines": [
                    {
                        "code": "OPV_3",
                        "name": "OPV 3rd Dose",
                        "route": "Oral (2 drops)",
                        "protects_against": "Polio Virus",
                        "dose": "2 drops",
                    },
                    {
                        "code": "PENTA_3",
                        "name": "Pentavalent 3",
                        "route": "Intramuscular (Left mid-thigh)",
                        "protects_against": "Diphtheria, Pertussis, Tetanus, Hep B, Hib",
                        "dose": "0.5 ml",
                    },
                    {
                        "code": "ROTA_3",
                        "name": "Rotavirus 3",
                        "route": "Oral (5 drops)",
                        "protects_against": "Rotaviral Diarrhea",
                        "dose": "5 drops oral",
                    },
                    {
                        "code": "FIPV_2",
                        "name": "fIPV 2",
                        "route": "Intradermal (Right upper arm)",
                        "protects_against": "Polio Protection",
                        "dose": "0.1 ml",
                    },
                    {
                        "code": "PCV_2",
                        "name": "PCV 2",
                        "route": "Intramuscular (Right mid-thigh)",
                        "protects_against": "Pneumococcal Pneumonia",
                        "dose": "0.5 ml",
                    },
                ],
            },
            {
                "milestone": "9–12 Months",
                "days_offset": 270,
                "vaccines": [
                    {
                        "code": "MR_1",
                        "name": "Measles & Rubella 1 (MR 1)",
                        "route": "Subcutaneous (Right upper arm)",
                        "protects_against": "Measles (खसरा) & German Measles",
                        "dose": "0.5 ml",
                    },
                    {
                        "code": "PCV_BOOSTER",
                        "name": "PCV Booster",
                        "route": "Intramuscular (Right mid-thigh)",
                        "protects_against": "Pneumonia Booster",
                        "dose": "0.5 ml",
                    },
                    {
                        "code": "VITA_1",
                        "name": "Vitamin A (1st Dose)",
                        "route": "Oral (1 ml)",
                        "protects_against": "Night Blindness & Immune Health",
                        "dose": "1 ml (1 lakh IU)",
                    },
                ],
            },
            {
                "milestone": "16–24 Months",
                "days_offset": 480,
                "vaccines": [
                    {
                        "code": "MR_2",
                        "name": "Measles & Rubella 2 (MR 2)",
                        "route": "Subcutaneous (Right upper arm)",
                        "protects_against": "Measles & Rubella Booster",
                        "dose": "0.5 ml",
                    },
                    {
                        "code": "DPT_BOOSTER_1",
                        "name": "DPT 1st Booster",
                        "route": "Intramuscular (Left mid-thigh)",
                        "protects_against": "Diphtheria, Pertussis, Tetanus",
                        "dose": "0.5 ml",
                    },
                    {
                        "code": "OPV_BOOSTER",
                        "name": "OPV Booster",
                        "route": "Oral (2 drops)",
                        "protects_against": "Polio Booster Protection",
                        "dose": "2 drops",
                    },
                    {
                        "code": "VITA_2",
                        "name": "Vitamin A (2nd Dose)",
                        "route": "Oral (2 ml)",
                        "protects_against": "Night Blindness Prevention",
                        "dose": "2 ml (2 lakh IU)",
                    },
                ],
            },
            {
                "milestone": "5–6 Years",
                "days_offset": 1825,
                "vaccines": [
                    {
                        "code": "DPT_BOOSTER_2",
                        "name": "DPT 2nd Booster",
                        "route": "Intramuscular (Upper Arm)",
                        "protects_against": "Diphtheria & Tetanus Booster",
                        "dose": "0.5 ml",
                    },
                ],
            },
            {
                "milestone": "10 & 16 Years",
                "days_offset": 3650,
                "vaccines": [
                    {
                        "code": "TD_10",
                        "name": "Td (Tetanus & adult Diphtheria)",
                        "route": "Intramuscular (Upper Arm)",
                        "protects_against": "Tetanus (धनुर्वात) & Diphtheria",
                        "dose": "0.5 ml",
                    },
                ],
            },
        ]

        schedule_output = []
        total_doses = 0
        completed_count = 0
        overdue_count = 0
        due_now_count = 0

        for m in UIP_MILESTONES:
            target_date = dob + timedelta(days=m["days_offset"])
            items = []

            for vac in m["vaccines"]:
                total_doses += 1
                is_completed = vac["code"] in completed_codes

                if is_completed:
                    status_label = "COMPLETED"
                    completed_count += 1
                elif today < target_date:
                    status_label = "UPCOMING"
                elif today <= target_date + timedelta(days=28):
                    status_label = "DUE_NOW"
                    due_now_count += 1
                else:
                    status_label = "OVERDUE"
                    overdue_count += 1

                items.append({
                    **vac,
                    "target_date": target_date.strftime("%Y-%m-%d"),
                    "status": status_label,
                })

            schedule_output.append({
                "milestone": m["milestone"],
                "target_date": target_date.strftime("%Y-%m-%d"),
                "vaccines": items,
            })

        return Response(
            {
                "dob": dob.strftime("%Y-%m-%d"),
                "current_age": age_display,
                "child_info": child_info,
                "summary": {
                    "total_vaccines": total_doses,
                    "completed": completed_count,
                    "due_now": due_now_count,
                    "overdue": overdue_count,
                    "upcoming": total_doses - (completed_count + due_now_count + overdue_count),
                },
                "schedule": schedule_output,
            },
            status=status.HTTP_200_OK,
        )


class ChildProfileListCreateView(APIView):
    """
    Lists children for current user or creates a new child profile.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from .models import ChildProfile
        from .serializers import ChildProfileSerializer

        children = ChildProfile.objects.filter(user=request.user)
        serializer = ChildProfileSerializer(children, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        from .serializers import ChildProfileSerializer

        serializer = ChildProfileSerializer(data=request.data)
        if serializer.is_valid():
            child = serializer.save(user=request.user)
            return Response(ChildProfileSerializer(child).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChildProfileDetailView(APIView):
    """
    Retrieves or deletes a child profile.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk, user):
        from .models import ChildProfile
        try:
            return ChildProfile.objects.get(pk=pk, user=user)
        except ChildProfile.DoesNotExist:
            return None

    def get(self, request, pk):
        from .serializers import ChildProfileSerializer

        child = self.get_object(pk, request.user)
        if not child:
            return Response({"error": "Child not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(ChildProfileSerializer(child).data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        child = self.get_object(pk, request.user)
        if not child:
            return Response({"error": "Child not found."}, status=status.HTTP_404_NOT_FOUND)
        child.delete()
        return Response({"message": "Child profile removed."}, status=status.HTTP_200_OK)


class ToggleVaccineDoseView(APIView):
    """
    Marks a vaccine dose as COMPLETED or PENDING for a child profile.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, child_id, code):
        from django.utils import timezone
        from .models import ChildProfile, VaccineDoseRecord
        from .serializers import VaccineDoseRecordSerializer

        try:
            child = ChildProfile.objects.get(id=child_id, user=request.user)
        except ChildProfile.DoesNotExist:
            return Response({"error": "Child not found."}, status=status.HTTP_404_NOT_FOUND)

        stat = request.data.get("status", "COMPLETED").upper()
        if stat not in ["COMPLETED", "PENDING", "SKIPPED"]:
            stat = "COMPLETED"

        given_date = request.data.get("given_date") or timezone.localdate()
        admin_at = request.data.get("administered_at", "")
        notes = request.data.get("notes", "")

        record, _ = VaccineDoseRecord.objects.update_or_create(
            child=child,
            vaccine_code=code.strip().upper(),
            defaults={
                "status": stat,
                "given_date": given_date if stat == "COMPLETED" else None,
                "administered_at": admin_at,
                "notes": notes,
            },
        )

        return Response(
            {
                "message": f"Vaccine {code} marked as {stat}.",
                "record": VaccineDoseRecordSerializer(record).data,
            },
            status=status.HTTP_200_OK,
        )
