from rest_framework import serializers

from .models import MedicalDocument


class MedicalDocumentSerializer(serializers.ModelSerializer):

    class Meta:
        model = MedicalDocument
        fields = [
            "id",
            "document_name",
            "document_type",
            "file",
            "uploaded_at",
        ]

        read_only_fields = [
            "id",
            "uploaded_at",
            "document_name",
            "document_type",
        ]

    def validate_file(self, value):
        allowed_types = [
            "image/jpeg",
            "image/png",
        ]

        if value.content_type not in allowed_types:
            raise serializers.ValidationError("Only JPG and PNG images are allowed.")

        return value
