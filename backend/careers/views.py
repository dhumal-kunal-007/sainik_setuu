from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from veterans.permissions import IsVeteran

from .models import CareerTarget
from .serializers import CareerTargetSerializer
from .services import build_workspace


class CareerWorkspaceView(APIView):
    permission_classes = (permissions.IsAuthenticated, IsVeteran)

    def get(self, request):
        target = CareerTarget.objects.filter(user=request.user).first()
        workspace = build_workspace(request.user, target)
        workspace["target"] = CareerTargetSerializer(target).data if target else None
        return Response({"success": True, "data": workspace})


class CareerTargetView(APIView):
    permission_classes = (permissions.IsAuthenticated, IsVeteran)

    def put(self, request):
        target = CareerTarget.objects.filter(user=request.user).first()
        serializer = CareerTargetSerializer(target, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response({"success": True, "data": {"target": serializer.data}, "message": "Career target saved."})
