from django.urls import path

from .views import (
    MedicalDocumentDeleteView,
    MedicalDocumentDetailView,
    MedicalDocumentListView,
    MedicalDocumentUploadView,
    ProcessDocumentView,
    TranslateDocumentView,
)

urlpatterns = [
    path("", MedicalDocumentListView.as_view(), name="list-documents"),
    path("upload/", MedicalDocumentUploadView.as_view(), name="upload-document"),
    path("<int:pk>/", MedicalDocumentDetailView.as_view(), name="document-detail"),
    path(
        "<int:pk>/delete/", MedicalDocumentDeleteView.as_view(), name="delete-document"
    ),
    path(
        "<int:pk>/process/", ProcessDocumentView.as_view(), name="process-document"
    ),
    path(
        "<int:pk>/translate/", TranslateDocumentView.as_view(), name="translate-document"
    ),
]
