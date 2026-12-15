from django.contrib import admin

from .models import CareerTarget


@admin.register(CareerTarget)
class CareerTargetAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "updated_at")
    search_fields = ("title", "user__email")
