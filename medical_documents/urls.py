from django.urls import path

from .views import (
    HealthAssistantClearView,
    HealthAssistantHistoryView,
    HealthAssistantQueryView,
    LogDoseStatusView,
    MedicationScheduleDetailView,
    MedicationScheduleListCreateView,
    MedicalDocumentDeleteView,
    MedicalDocumentDetailView,
    MedicalDocumentListView,
    MedicalDocumentUploadView,
    ProcessDocumentView,
    SyncMedicationsFromDocumentView,
    TodayDoseTimelineView,
    TranslateDocumentView,
    EmergencyHotlinesView,
    FirstAidProtocolsView,
    NearbyFacilitiesView,
    HealthEducationGuidesView,
    ImmunizationScheduleView,
    ChildProfileListCreateView,
    ChildProfileDetailView,
    ToggleVaccineDoseView,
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
    # Interactive Health Assistant & Symptom Checker Routes
    path("assistant/query/", HealthAssistantQueryView.as_view(), name="assistant-query"),
    path("assistant/history/", HealthAssistantHistoryView.as_view(), name="assistant-history"),
    path("assistant/clear/", HealthAssistantClearView.as_view(), name="assistant-clear"),
    # Medication Reminder & Daily Scheduling Routes
    path("medications/today/", TodayDoseTimelineView.as_view(), name="medications-today"),
    path("medications/log/", LogDoseStatusView.as_view(), name="medications-log-dose"),
    path("medications/schedules/", MedicationScheduleListCreateView.as_view(), name="medications-schedules"),
    path("medications/schedules/<int:pk>/", MedicationScheduleDetailView.as_view(), name="medications-schedule-detail"),
    path("medications/sync/<int:doc_id>/", SyncMedicationsFromDocumentView.as_view(), name="medications-sync-document"),
    # Emergency Guidance & Facility Locator Routes
    path("emergency/hotlines/", EmergencyHotlinesView.as_view(), name="emergency-hotlines"),
    path("emergency/first-aid/", FirstAidProtocolsView.as_view(), name="emergency-first-aid"),
    path("emergency/facilities/", NearbyFacilitiesView.as_view(), name="emergency-facilities"),
    # Health Education & Maternal/Child Care Routes
    path("education/guides/", HealthEducationGuidesView.as_view(), name="education-guides"),
    path("education/immunization/", ImmunizationScheduleView.as_view(), name="education-immunization"),
    path("education/children/", ChildProfileListCreateView.as_view(), name="education-children"),
    path("education/children/<int:pk>/", ChildProfileDetailView.as_view(), name="education-child-detail"),
    path("education/children/<int:child_id>/doses/<str:code>/", ToggleVaccineDoseView.as_view(), name="education-toggle-dose"),
]
