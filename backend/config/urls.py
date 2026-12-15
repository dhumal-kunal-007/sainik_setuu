from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/veteran/", include("veterans.urls")),
    path("api/v1/career/", include("careers.urls")),
    path("api/", include("core.urls")),
]
