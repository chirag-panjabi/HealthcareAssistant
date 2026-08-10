from django.db import models

from users.models import User


class MedicalDocument(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="medical_documents"
    )

    document_name = models.CharField(max_length=255)

    document_type = models.CharField(
        max_length=100,
        db_index=True,
    )

    file = models.FileField(upload_to="documents/")

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.document_name
