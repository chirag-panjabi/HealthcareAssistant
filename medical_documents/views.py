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
