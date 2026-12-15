from django.utils import timezone
from rest_framework import serializers

from .models import ResumeDocument, SkillExtraction, VeteranProfile


class ResumeDocumentSerializer(serializers.ModelSerializer):
    extracted_text_preview = serializers.SerializerMethodField()
    is_profile_source = serializers.SerializerMethodField()

    class Meta:
        model = ResumeDocument
        fields = ("id", "original_filename", "file_size", "parse_status", "extracted_text_preview", "is_profile_source", "uploaded_at")

    def get_extracted_text_preview(self, obj):
        return obj.extracted_text[:5000]

    def get_is_profile_source(self, obj):
        return self.context.get("profile_source_id") == obj.id


class VeteranProfileSerializer(serializers.ModelSerializer):
    completion_percent = serializers.IntegerField(read_only=True)

    class Meta:
        model = VeteranProfile
        fields = (
            "service_branch", "service_role", "service_start_date", "service_end_date",
            "current_location", "preferred_location", "career_interest", "responsibility_notes",
            "supervises_people", "team_size", "equipment_used", "maintains_records",
            "logistics_experience", "trains_personnel", "technical_maintenance",
            "communication_systems", "self_described_skills", "education_level",
            "education_details", "military_training", "certifications", "profile_confirmed",
            "profile_confirmed_at", "profile_completed", "profile_completed_at", "profile_source",
            "source_resume", "completion_percent", "updated_at",
        )
        read_only_fields = (
            "updated_at", "profile_confirmed", "profile_confirmed_at", "profile_completed",
            "profile_completed_at", "profile_source", "source_resume",
        )

    def validate(self, attrs):
        start = attrs.get("service_start_date", getattr(self.instance, "service_start_date", None))
        end = attrs.get("service_end_date", getattr(self.instance, "service_end_date", None))
        if start and end and end < start:
            raise serializers.ValidationError({"service_end_date": "Service end date must be after the start date."})
        if attrs.get("supervises_people") is False:
            attrs["team_size"] = None
        if attrs.get("team_size") == 0:
            raise serializers.ValidationError({"team_size": "Team size must be at least 1."})
        if attrs.get("team_size") is not None and attrs.get("supervises_people", getattr(self.instance, "supervises_people", None)) is False:
            raise serializers.ValidationError({"team_size": "Add a team size only when you supervised people."})
        return attrs

    def update(self, instance, validated_data):
        branch = validated_data.get("service_branch", instance.service_branch)
        career_interest = validated_data.get("career_interest", instance.career_interest)
        completed = bool(branch and career_interest)
        if completed != instance.profile_completed:
            validated_data["profile_completed"] = completed
            validated_data["profile_completed_at"] = timezone.now() if completed else None
        if any(getattr(instance, field) != value for field, value in validated_data.items()):
            instance.profile_confirmed = False
            instance.profile_confirmed_at = None
            instance.profile_source = ""
            instance.source_resume = None
        return super().update(instance, validated_data)


class SkillEvidenceSerializer(serializers.Serializer):
    source = serializers.ChoiceField(choices=(
        "service_role", "responsibilities", "equipment", "self_described_skills", "military_training",
        "career_interest", "resume", "guided_profile",
    ))
    text = serializers.CharField(max_length=500, allow_blank=False)


class ExtractedSkillSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=80, allow_blank=False)
    category = serializers.ChoiceField(choices=(
        "leadership", "operational", "technical", "logistics", "management", "communication", "soft",
        "domain_knowledge", "self_described",
    ))
    evidence = SkillEvidenceSerializer(many=True, allow_empty=False, max_length=8)


class ExperienceExtractionSerializer(serializers.Serializer):
    roles = serializers.ListField(child=serializers.CharField(max_length=160), max_length=10)
    years_of_service = serializers.FloatField(allow_null=True)
    responsibilities = serializers.ListField(child=serializers.CharField(max_length=500), max_length=40)
    team_size = serializers.IntegerField(allow_null=True, min_value=1, max_value=100000)
    summary = serializers.CharField(max_length=1200, allow_blank=True)


class SkillExtractionResultSerializer(serializers.Serializer):
    engine = serializers.CharField(max_length=40)
    profile_source = serializers.ChoiceField(choices=VeteranProfile.CareerProfileSource.choices)
    skills = ExtractedSkillSerializer(many=True, max_length=80)
    transferable_skills = serializers.ListField(child=serializers.CharField(max_length=80), max_length=80)
    domain_knowledge = serializers.ListField(child=serializers.CharField(max_length=80), max_length=80)
    experience = ExperienceExtractionSerializer()
    education = serializers.ListField(child=serializers.CharField(max_length=160), max_length=20)
    certifications = serializers.ListField(child=serializers.CharField(max_length=160), max_length=30)
    military_training = serializers.ListField(child=serializers.CharField(max_length=160), max_length=30)
    achievements = serializers.ListField(child=serializers.CharField(max_length=500), max_length=20)
    career_interest = serializers.CharField(max_length=160, allow_blank=True)
    keywords = serializers.ListField(child=serializers.CharField(max_length=80), max_length=100)
    review_note = serializers.CharField(max_length=240)

class SkillExtractionSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    result = serializers.SerializerMethodField()

    class Meta:
        model = SkillExtraction
        fields = ("status", "result", "engine_version", "completed_at")

    def get_status(self, obj):
        return self.context.get("status", "completed")

    def get_result(self, obj):
        serializer = SkillExtractionResultSerializer(data=obj.result)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data
