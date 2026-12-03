import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

TODOS = [
    {"id": 1, "text": "Learn Django", "completed": False},
    {"id": 2, "text": "Integrate Argos", "completed": True},
]
NEXT_ID = [3]


def index(request):
    return JsonResponse({"ok": True, "framework": "django"})


@csrf_exempt
def todos(request):
    if request.method == "GET":
        return JsonResponse(TODOS, safe=False)
    if request.method == "POST":
        try:
            body = json.loads(request.body or b"{}")
        except json.JSONDecodeError:
            return JsonResponse({"error": "bad_json"}, status=400)
        todo = {"id": NEXT_ID[0], "text": body.get("text", ""), "completed": False}
        NEXT_ID[0] += 1
        TODOS.append(todo)
        return JsonResponse(todo)
    return JsonResponse({"error": "method_not_allowed"}, status=405)
