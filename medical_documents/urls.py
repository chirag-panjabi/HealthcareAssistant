from django.urls import path

from .views import (
    MedicalDocumentDeleteView,
    MedicalDocumentDetailView,
    MedicalDocumentListView,
    MedicalDocumentUploadView,
)

urlpatterns = [
    path("", MedicalDocumentListView.as_view(), name="list-documents"),
    path("upload/", MedicalDocumentUploadView.as_view(), name="upload-document"),
    path("<int:pk>/", MedicalDocumentDetailView.as_view(), name="document-detail"),
    path(
        "<int:pk>/delete/", MedicalDocumentDeleteView.as_view(), name="delete-document"
    ),
]
