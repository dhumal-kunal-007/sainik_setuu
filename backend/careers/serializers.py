from rest_framework import serializers

from .models import CareerTarget


class CareerTargetSerializer(serializers.ModelSerializer):
    required_skills = serializers.ListField(child=serializers.CharField(max_length=100, trim_whitespace=True), min_length=1, max_length=30)
    description = serializers.CharField(required=False, allow_blank=True, max_length=5000)

    class Meta:
        model = CareerTarget
        fields = ("title", "description", "required_skills", "updated_at")
        read_only_fields = ("updated_at",)

    def validate_required_skills(self, skills):
        unique = []
        seen = set()
        for skill in skills:
            normalized = " ".join(skill.split())
            if normalized.casefold() not in seen:
                seen.add(normalized.casefold())
                unique.append(normalized)
        return unique
