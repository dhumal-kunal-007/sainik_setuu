from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import ProfessionalProfile, User


class RegistrationSerializer(serializers.Serializer):
    display_name = serializers.CharField(max_length=120, trim_whitespace=True)
    email = serializers.EmailField()
    phone_number = serializers.CharField(max_length=20, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=10)

    def validate_email(self, value):
        value = User.objects.normalize_email(value).lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate_phone_number(self, value):
        digits = "".join(ch for ch in value if ch.isdigit())
        plus_is_valid = value.count("+") <= 1 and ("+" not in value or value.lstrip().startswith("+"))
        normalized = ("+" if value.lstrip().startswith("+") else "") + digits
        if value and (not plus_is_valid or not 7 <= len(digits) <= 15):
            raise serializers.ValidationError("Enter a valid mobile number.")
        return normalized

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as error:
            raise serializers.ValidationError(list(error.messages)) from error
        return value

    def validate(self, attrs):
        candidate = User(email=attrs["email"], display_name=attrs["display_name"])
        try:
            password_validation.validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": list(error.messages)}) from error
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, role=self.context.get("registration_role", User.Role.VETERAN), **validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "display_name", "email", "phone_number", "role", "created_at")
        read_only_fields = fields


class ProfessionalProfileSerializer(serializers.ModelSerializer):
    bio = serializers.CharField(allow_blank=True, required=False, max_length=3000)

    class Meta:
        model = ProfessionalProfile
        fields = ("organization", "designation", "expertise", "location", "bio", "updated_at")
        read_only_fields = ("updated_at",)
