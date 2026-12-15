from django.urls import path

from .views import (
    AdminDashboardView,
    ConsultantRegisterView,
    LoginView,
    LogoutView,
    MeView,
    ProfessionalWorkspaceView,
    RecruiterRegisterView,
    RefreshView,
    RegisterView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("register/recruiter/", RecruiterRegisterView.as_view(), name="register-recruiter"),
    path("register/consultant/", ConsultantRegisterView.as_view(), name="register-consultant"),
    path("token/", LoginView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", RefreshView.as_view(), name="token_refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
    path("workspace/", ProfessionalWorkspaceView.as_view(), name="professional-workspace"),
    path("admin-dashboard/", AdminDashboardView.as_view(), name="admin-dashboard"),
]
