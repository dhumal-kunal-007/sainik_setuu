from django.utils import timezone
from rest_framework import permissions, serializers, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ResumeDocument, SkillExtraction, VeteranProfile
from .permissions import IsVeteran
from .resume_parser import extract_resume_text, resume_sha256, validate_resume
from .serializers import (
    ResumeDocumentSerializer,
    SkillExtractionResultSerializer,
    SkillExtractionSerializer,
    VeteranProfileSerializer,
)
from .skill_extraction import ENGINE_VERSION, extract_profile


class VeteranProfileView(APIView):
    permission_classes = (permissions.IsAuthenticated, IsVeteran)

    def get_object(self, user):
        profile, _ = VeteranProfile.objects.get_or_create(user=user)
        return profile

    def get(self, request):
        profile = self.get_object(request.user)
        return Response({"success": True, "data": {"profile": VeteranProfileSerializer(profile).data}, "message": "Profile loaded."})

    def patch(self, request):
        profile = self.get_object(request.user)
        serializer = VeteranProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"success": True, "data": {"profile": serializer.data}, "message": "Your progress is saved."})


class ConfirmCareerProfileView(APIView):
    permission_classes = (permissions.IsAuthenticated, IsVeteran)

    def post(self, request):
        profile, _ = VeteranProfile.objects.get_or_create(user=request.user)
        source = request.data.get("source", VeteranProfile.CareerProfileSource.BUILDER)
        resume = None
        if source == VeteranProfile.CareerProfileSource.RESUME:
            try:
                resume_id = serializers.UUIDField().run_validation(request.data.get("resume_id"))
            except serializers.ValidationError as error:
                raise serializers.ValidationError({"resume_id": "Choose one of your resumes with extractable text."}) from error
            resume = ResumeDocument.objects.filter(
                user=request.user, id=resume_id, parse_status=ResumeDocument.ParseStatus.EXTRACTED,
            ).first()
            if resume is None:
                raise serializers.ValidationError({"resume_id": "Choose one of your resumes with extractable text."})
        elif source != VeteranProfile.CareerProfileSource.BUILDER:
            raise serializers.ValidationError({"source": "Choose the resume or guided builder path."})

        has_experience = profile.service_role or profile.responsibility_notes or resume
        if not profile.service_branch or not profile.career_interest or not has_experience:
            return Response(
                {"success": False, "error": {"code": "profile_incomplete", "message": "Add your service and career interest before confirming your profile.", "fields": {}}},
                status=400,
            )
        profile.profile_confirmed = True
        profile.profile_confirmed_at = timezone.now()
        profile.profile_source = source
        profile.source_resume = resume
        profile.save(update_fields=("profile_confirmed", "profile_confirmed_at", "profile_source", "source_resume", "updated_at"))
        return Response({"success": True, "data": {"profile": VeteranProfileSerializer(profile).data}, "message": "Your career profile is confirmed."})


class SkillExtractionView(APIView):
    permission_classes = (permissions.IsAuthenticated, IsVeteran)

    def get(self, request):
        profile, _ = VeteranProfile.objects.get_or_create(user=request.user)
        extraction = SkillExtraction.objects.filter(profile=profile).first()
        if not profile.profile_confirmed:
            return Response({"success": True, "data": {"status": "profile_required", "result": None, "completed_at": None}})
        if extraction is None:
            return Response({"success": True, "data": {"status": "not_started", "result": None, "completed_at": None}})
        _, fingerprint, _ = extract_profile(profile)
        current = extraction.source_fingerprint == fingerprint
        return Response({
            "success": True,
            "data": {
                "status": "completed" if current else "stale",
                "result": SkillExtractionSerializer(extraction, context={"status": "completed" if current else "stale"}).data["result"],
                "engine_version": extraction.engine_version,
                "completed_at": extraction.completed_at,
            },
        })

    def post(self, request):
        profile = VeteranProfile.objects.filter(user=request.user).select_related("source_resume").first()
        if profile is None or not profile.profile_completed or not profile.profile_confirmed:
            raise serializers.ValidationError({
                "profile": "Complete and confirm your unified career profile before skill extraction.",
            })
        _, fingerprint, raw_result = extract_profile(profile)
        result_serializer = SkillExtractionResultSerializer(data=raw_result)
        result_serializer.is_valid(raise_exception=True)
        extraction, created = SkillExtraction.objects.update_or_create(
            profile=profile,
            defaults={
                "source_fingerprint": fingerprint,
                "engine_version": ENGINE_VERSION,
                "result": result_serializer.validated_data,
                "completed_at": timezone.now(),
            },
        )
        payload = SkillExtractionSerializer(extraction, context={"status": "completed"}).data
        return Response(
            {"success": True, "data": payload, "message": "Skills and experience were extracted. Review the suggestions for accuracy."},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ResumeCollectionView(APIView):
    permission_classes = (permissions.IsAuthenticated, IsVeteran)
    parser_classes = (MultiPartParser, FormParser)

    def get(self, request):
        resumes = ResumeDocument.objects.filter(user=request.user)
        profile, _ = VeteranProfile.objects.get_or_create(user=request.user)
        serializer = ResumeDocumentSerializer(resumes, many=True, context={"profile_source_id": profile.source_resume_id})
        return Response({"success": True, "data": {"resumes": serializer.data}})

    def post(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            raise serializers.ValidationError({"file": "Choose a resume file to upload."})
        if ResumeDocument.objects.filter(user=request.user).count() >= 5:
            raise serializers.ValidationError({"file": "You can keep up to 5 resumes. Delete one before adding another."})
        filename, extension = validate_resume(upload)
        sha256 = resume_sha256(upload)
        if ResumeDocument.objects.filter(user=request.user, sha256=sha256).exists():
            raise serializers.ValidationError({"file": "This resume is already saved to your account."})
        extracted_text = extract_resume_text(upload, extension)
        resume = ResumeDocument.objects.create(
            user=request.user,
            file=upload,
            original_filename=filename[:255],
            file_size=upload.size,
            sha256=sha256,
            extracted_text=extracted_text,
            parse_status=ResumeDocument.ParseStatus.EXTRACTED if extracted_text else ResumeDocument.ParseStatus.NEEDS_OCR,
        )
        profile, _ = VeteranProfile.objects.get_or_create(user=request.user)
        serializer = ResumeDocumentSerializer(resume, context={"profile_source_id": profile.source_resume_id})
        return Response({"success": True, "data": {"resume": serializer.data}, "message": "Your resume is securely saved."}, status=201)


class ResumeDetailView(APIView):
    permission_classes = (permissions.IsAuthenticated, IsVeteran)

    def delete(self, request, document_id):
        resume = ResumeDocument.objects.filter(user=request.user, id=document_id).first()
        if resume is None:
            return Response({"success": False, "error": {"code": "not_found", "message": "Resume not found.", "fields": {}}}, status=404)
        profile = VeteranProfile.objects.filter(user=request.user, source_resume=resume).first()
        if profile:
            profile.profile_confirmed = False
            profile.profile_confirmed_at = None
            profile.profile_source = ""
            profile.source_resume = None
            profile.save(update_fields=("profile_confirmed", "profile_confirmed_at", "profile_source", "source_resume", "updated_at"))
        resume.delete()
        return Response({"success": True, "message": "Resume deleted."})
