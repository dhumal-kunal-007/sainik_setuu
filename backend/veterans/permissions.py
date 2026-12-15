from rest_framework.permissions import BasePermission

from accounts.models import User


class IsVeteran(BasePermission):
    message = "This part of SainikSetu is for veteran accounts."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.VETERAN)
