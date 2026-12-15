from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenBlacklistView, TokenObtainPairView, TokenRefreshView

from .models import ProfessionalProfile, User
from .serializers import ProfessionalProfileSerializer, RegistrationSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = (permissions.AllowAny,)
    registration_role = User.Role.VETERAN

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "registration_role": self.registration_role}

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {"success": True, "data": {"user": UserSerializer(user).data}, "message": "Your account is ready."},
            status=status.HTTP_201_CREATED,
        )


class RecruiterRegisterView(RegisterView):
    registration_role = User.Role.RECRUITER


class ConsultantRegisterView(RegisterView):
    registration_role = User.Role.CONSULTANT


class MeView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        return Response({"success": True, "data": {"user": UserSerializer(request.user).data}, "message": "Account loaded."})


class LoginView(TokenObtainPairView):
    permission_classes = (permissions.AllowAny,)


class RefreshView(TokenRefreshView):
    permission_classes = (permissions.AllowAny,)


class LogoutView(TokenBlacklistView):
    permission_classes = (permissions.AllowAny,)


class ProfessionalWorkspaceView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def permitted(self, user):
        return user.role in (User.Role.RECRUITER, User.Role.CONSULTANT)

    def get(self, request):
        if not self.permitted(request.user):
            return Response({"success": False, "error": {"code": "forbidden", "message": "This workspace is for recruiter and consultant accounts.", "fields": {}}}, status=403)
        profile, _ = ProfessionalProfile.objects.get_or_create(user=request.user)
        return Response({"success": True, "data": {"profile": ProfessionalProfileSerializer(profile).data}})

    def patch(self, request):
        if not self.permitted(request.user):
            return Response({"success": False, "error": {"code": "forbidden", "message": "This workspace is for recruiter and consultant accounts.", "fields": {}}}, status=403)
        profile, _ = ProfessionalProfile.objects.get_or_create(user=request.user)
        serializer = ProfessionalProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"success": True, "data": {"profile": serializer.data}, "message": "Workspace profile saved."})


class AdminDashboardView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        if request.user.role != User.Role.ADMIN or not request.user.is_staff:
            return Response({"success": False, "error": {"code": "forbidden", "message": "Administrator staff access is required.", "fields": {}}}, status=403)
        counts = {role: User.objects.filter(role=role).count() for role, _ in User.Role.choices}
        return Response({"success": True, "data": {"counts": counts}})
