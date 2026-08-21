from django.db import models

from users.models import User


class MedicalDocument(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("PROCESSING", "Processing"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
    ]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="medical_documents"
    )

    document_name = models.CharField(max_length=255)

    document_type = models.CharField(
        max_length=100,
        db_index=True,
    )

    document_category = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        default="Prescription",
        help_text="Category of the document (Prescription, Lab Report, Discharge Summary, etc.)",
    )

    file = models.FileField(upload_to="documents/")

    uploaded_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING",
        db_index=True,
    )

    raw_text = models.TextField(
        null=True,
        blank=True,
        help_text="Extracted transcript from the medical document.",
    )

    simplified_explanation = models.TextField(
        null=True,
        blank=True,
        help_text="Patient-friendly, plain language explanation in English.",
    )

    structured_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Structured medications, schedules, diagnoses, and precautions.",
    )

    translated_explanation = models.TextField(
        null=True,
        blank=True,
        help_text="Simplified explanation translated into the patient's local/rural language.",
    )

    translated_language = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        help_text="The language name or code of the translated explanation.",
    )

    error_message = models.TextField(
        null=True,
        blank=True,
        help_text="Error details if processing or translation fails.",
    )

    processed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"{self.document_name} ({self.status})"


class HealthChatSession(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="health_chat_sessions"
    )
    title = models.CharField(max_length=255, default="Health Consultation")
    language = models.CharField(max_length=50, default="Hindi")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.title} ({self.language})"


class HealthChatMessage(models.Model):
    session = models.ForeignKey(
        HealthChatSession, on_delete=models.CASCADE, related_name="messages"
    )
    sender = models.CharField(max_length=20, default="user")  # 'user' | 'assistant'
    query_text = models.TextField()
    response_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.sender}: {self.query_text[:40]}"
