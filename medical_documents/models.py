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


class MedicationSchedule(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="medication_schedules"
    )
    document = models.ForeignKey(
        MedicalDocument,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="medication_schedules",
    )
    medicine_name = models.CharField(max_length=255)
    dosage = models.CharField(max_length=100, default="1 tablet")
    meal_instruction = models.CharField(
        max_length=50,
        default="after_food",
        help_text="before_food | after_food | with_food | anytime",
    )
    duration = models.CharField(max_length=100, blank=True, default="5 days")
    timing_morning = models.BooleanField(default=False)
    timing_afternoon = models.BooleanField(default=False)
    timing_night = models.BooleanField(default=False)
    morning_time = models.TimeField(default="08:00")
    afternoon_time = models.TimeField(default="13:30")
    night_time = models.TimeField(default="20:30")
    start_date = models.DateField(auto_now_add=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    purpose_or_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.medicine_name} ({self.dosage}) - {self.user.username}"


class DoseLog(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("TAKEN", "Taken"),
        ("SKIPPED", "Skipped"),
    ]

    schedule = models.ForeignKey(
        MedicationSchedule, on_delete=models.CASCADE, related_name="dose_logs"
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="dose_logs"
    )
    date = models.DateField()
    slot = models.CharField(max_length=20)  # 'morning', 'afternoon', 'night'
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="PENDING"
    )
    taken_at = models.DateTimeField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        unique_together = ("schedule", "date", "slot")
        ordering = ["-date", "slot"]

    def __str__(self):
        return f"{self.schedule.medicine_name} - {self.slot} on {self.date}: {self.status}"


class HealthcareFacility(models.Model):
    FACILITY_TYPES = [
        ("PHC", "Primary Health Centre (PHC)"),
        ("CHC", "Community Health Centre (CHC)"),
        ("SUB_CENTRE", "Health Sub-Centre"),
        ("HOSPITAL", "District / Sub-District Hospital"),
        ("PHARMACY", "24/7 Medical / Jan Aushadhi"),
    ]

    name = models.CharField(max_length=255)
    facility_type = models.CharField(max_length=50, choices=FACILITY_TYPES, default="PHC")
    state = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    address = models.TextField()
    pincode = models.CharField(max_length=10, blank=True, null=True)
    phone = models.CharField(max_length=50, default="108")
    emergency_available = models.BooleanField(default=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    open_hours = models.CharField(max_length=100, default="24/7 Emergency")
    services_offered = models.JSONField(
        default=list,
        blank=True,
        help_text="List of available emergency services, e.g. Anti-Snake Venom, Maternity, Ambulance",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["district", "name"]
        verbose_name_plural = "Healthcare facilities"

    def __str__(self):
        return f"{self.name} ({self.facility_type}) - {self.district}, {self.state}"


class ChildProfile(models.Model):
    GENDER_CHOICES = [
        ("M", "Boy (लड़का)"),
        ("F", "Girl (लड़की)"),
        ("OTHER", "Other"),
    ]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="children"
    )
    name = models.CharField(max_length=150)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default="M")
    birth_weight_kg = models.FloatField(null=True, blank=True)
    blood_group = models.CharField(max_length=10, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date_of_birth"]

    def __str__(self):
        return f"{self.name} (b. {self.date_of_birth}) - Parent: {self.user.username}"


class VaccineDoseRecord(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("COMPLETED", "Completed"),
        ("SKIPPED", "Skipped"),
    ]

    child = models.ForeignKey(
        ChildProfile, on_delete=models.CASCADE, related_name="vaccine_doses"
    )
    vaccine_code = models.CharField(max_length=50)  # e.g. "BCG", "OPV_0", "PENTA_1"
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="PENDING"
    )
    given_date = models.DateField(null=True, blank=True)
    administered_at = models.CharField(
        max_length=255, blank=True, null=True, help_text="PHC / Hospital / Camp"
    )
    notes = models.CharField(max_length=255, blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("child", "vaccine_code")
        ordering = ["vaccine_code"]

    def __str__(self):
        return f"{self.child.name} - {self.vaccine_code}: {self.status}"
