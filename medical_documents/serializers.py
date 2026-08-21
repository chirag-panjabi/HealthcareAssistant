from rest_framework import serializers

from .models import MedicalDocument


class MedicalDocumentSerializer(serializers.ModelSerializer):

    class Meta:
        model = MedicalDocument
        fields = [
            "id",
            "document_name",
            "document_type",
            "document_category",
            "file",
            "uploaded_at",
            "status",
            "raw_text",
            "simplified_explanation",
            "structured_data",
            "translated_explanation",
            "translated_language",
            "error_message",
            "processed_at",
        ]

        read_only_fields = [
            "id",
            "uploaded_at",
            "document_name",
            "document_type",
            "document_category",
            "status",
            "raw_text",
            "simplified_explanation",
            "structured_data",
            "translated_explanation",
            "translated_language",
            "error_message",
            "processed_at",
        ]

    def validate_file(self, value):
        import os

        allowed_extensions = {".jpg", ".jpeg", ".png", ".webp", ".jfif", ".pdf"}
        allowed_content_types = {
            "image/jpeg",
            "image/png",
            "image/jpg",
            "image/pjpeg",
            "image/jfif",
            "image/webp",
            "image/x-png",
            "application/pdf",
            "application/octet-stream",
        }

        ext = os.path.splitext(value.name)[1].lower() if value.name else ""
        content_type = (getattr(value, "content_type", "") or "").lower()

        if ext not in allowed_extensions and content_type not in allowed_content_types:
            raise serializers.ValidationError(
                "Invalid file format. Please upload a JPG, JPEG, PNG, WEBP image or PDF."
            )

        if value.size > 20 * 1024 * 1024:
            raise serializers.ValidationError("File size must not exceed 20MB.")

        return value


class ProcessDocumentRequestSerializer(serializers.Serializer):
    target_language = serializers.CharField(
        max_length=50,
        required=False,
        default="Hindi",
        help_text="Target local/rural language for translation.",
    )


class TranslateDocumentRequestSerializer(serializers.Serializer):
    target_language = serializers.CharField(
        max_length=50,
        required=True,
        help_text="Target language to translate the simplified explanation into.",
    )


class HealthAssistantQueryRequestSerializer(serializers.Serializer):
    query = serializers.CharField(
        required=True,
        help_text="Patient health question or symptom description.",
    )
    language = serializers.CharField(
        max_length=50,
        required=False,
        default="Hindi",
        help_text="Language for the response and spoken audio.",
    )
    include_prescriptions = serializers.BooleanField(
        required=False,
        default=True,
        help_text="Whether to include patient's active prescription data in clinical context.",
    )
    selected_document_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list,
        help_text="Optional list of specific medical document IDs to restrict context to.",
    )


class HealthChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        from .models import HealthChatMessage
        model = HealthChatMessage
        fields = ["id", "sender", "query_text", "response_data", "created_at"]
        read_only_fields = ["id", "created_at"]
