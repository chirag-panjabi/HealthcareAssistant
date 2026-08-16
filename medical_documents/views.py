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
from .services import analyze_medical_document, translate_explanation_text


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
