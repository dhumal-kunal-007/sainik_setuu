from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.db import models


def resume_upload_path(instance, filename):
    extension = Path(filename).suffix.lower()
    return f"resumes/{instance.user_id}/{uuid4().hex}{extension}"


class VeteranProfile(models.Model):
    class CareerProfileSource(models.TextChoices):
        BUILDER = "builder", "Smart Profile Builder"
        RESUME = "resume", "Resume"

    class EducationLevel(models.TextChoices):
        BELOW_TENTH = "below_tenth", "Below 10th"
        TENTH = "tenth", "10th"
        TWELFTH = "twelfth", "12th"
        DIPLOMA = "diploma", "Diploma"
        ITI = "iti", "ITI"
        GRADUATION = "graduation", "Graduation"
        POSTGRADUATE = "postgraduate", "Postgraduate"
        MILITARY = "military", "Military qualification"
        OTHER = "other", "Other training"

    class ServiceBranch(models.TextChoices):
        ARMY = "army", "Army"
        NAVY = "navy", "Navy"
        AIR_FORCE = "air_force", "Air Force"
        COAST_GUARD = "coast_guard", "Coast Guard"
        OTHER = "other", "Another service"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="veteran_profile")
    service_branch = models.CharField(max_length=20, choices=ServiceBranch.choices, blank=True)
    service_role = models.CharField(max_length=160, blank=True)
    service_start_date = models.DateField(null=True, blank=True)
    service_end_date = models.DateField(null=True, blank=True)
    current_location = models.CharField(max_length=120, blank=True)
    preferred_location = models.CharField(max_length=120, blank=True)
    career_interest = models.CharField(max_length=160, blank=True)
    responsibility_notes = models.TextField(blank=True)
    supervises_people = models.BooleanField(null=True, blank=True)
    team_size = models.PositiveSmallIntegerField(null=True, blank=True)
    equipment_used = models.TextField(blank=True)
    maintains_records = models.BooleanField(null=True, blank=True)
    logistics_experience = models.BooleanField(null=True, blank=True)
    trains_personnel = models.BooleanField(null=True, blank=True)
    technical_maintenance = models.BooleanField(null=True, blank=True)
    communication_systems = models.BooleanField(null=True, blank=True)
    self_described_skills = models.TextField(blank=True)
    education_level = models.CharField(max_length=20, choices=EducationLevel.choices, blank=True)
    education_details = models.CharField(max_length=240, blank=True)
    military_training = models.TextField(blank=True)
    certifications = models.TextField(blank=True)
    profile_confirmed = models.BooleanField(default=False)
    profile_confirmed_at = models.DateTimeField(null=True, blank=True)
    profile_completed = models.BooleanField(default=False)
    profile_completed_at = models.DateTimeField(null=True, blank=True)
    profile_source = models.CharField(max_length=12, choices=CareerProfileSource.choices, blank=True)
    source_resume = models.ForeignKey(
        "ResumeDocument", null=True, blank=True, on_delete=models.SET_NULL, related_name="source_for_profiles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)

    @property
    def completion_percent(self):
        sections = (
            bool(self.service_branch),
            bool(self.service_role),
            bool(self.responsibility_notes),
            self.supervises_people is not None,
            bool(self.equipment_used),
            any(value is not None for value in (self.maintains_records, self.logistics_experience, self.trains_personnel)),
            bool(self.self_described_skills),
            bool(self.education_level),
            bool(self.education_details or self.military_training or self.certifications),
            bool(self.service_start_date or self.service_end_date),
            bool(self.current_location),
            bool(self.preferred_location),
            bool(self.career_interest),
            self.profile_confirmed,
        )
        return round(100 * sum(sections) / len(sections))


class ResumeDocument(models.Model):
    class ParseStatus(models.TextChoices):
        EXTRACTED = "extracted", "Text extracted"
        NEEDS_OCR = "needs_ocr", "Text not found; OCR needed"

    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resume_documents")
    file = models.FileField(upload_to=resume_upload_path)
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64, blank=True, default="", db_index=True)
    extracted_text = models.TextField(blank=True)
    parse_status = models.CharField(max_length=20, choices=ParseStatus.choices)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-uploaded_at",)

    def delete(self, *args, **kwargs):
        self.file.delete(save=False)
        return super().delete(*args, **kwargs)


class SkillExtraction(models.Model):
    profile = models.OneToOneField(VeteranProfile, on_delete=models.CASCADE, related_name="skill_extraction")
    source_fingerprint = models.CharField(max_length=64)
    engine_version = models.CharField(max_length=40)
    result = models.JSONField(default=dict)
    completed_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-completed_at",)

    def __str__(self):
        return f"Skill extraction for profile {self.profile_id}"
