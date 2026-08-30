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
