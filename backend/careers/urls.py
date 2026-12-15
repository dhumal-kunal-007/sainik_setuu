from django.urls import path

from .views import CareerTargetView, CareerWorkspaceView

urlpatterns = [
    path("workspace/", CareerWorkspaceView.as_view(), name="career-workspace"),
    path("target/", CareerTargetView.as_view(), name="career-target"),
]
