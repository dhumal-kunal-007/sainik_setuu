from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def health(request):
    return JsonResponse({"success": True, "data": {"status": "ok", "service": "sainiksetu-api"}, "message": "Service is healthy."})
