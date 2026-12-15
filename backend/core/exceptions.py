from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return response
    detail = response.data
    if isinstance(detail, dict) and "detail" in detail:
        message = str(detail["detail"])
        fields = {key: value for key, value in detail.items() if key != "detail"}
        code = getattr(detail["detail"], "code", "request_error")
    else:
        message = "Please check the information and try again."
        fields = detail if isinstance(detail, dict) else {"non_field_errors": detail}
        code = "validation_error"
    response.data = {"success": False, "error": {"code": str(code), "message": message, "fields": fields}}
    return response
