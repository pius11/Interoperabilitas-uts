import json
from datetime import date

from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt

from uts.model.models import Event
from uts.api.read import _is_admin


@csrf_exempt
def update_event(request, event_id: int):
    if request.method not in ('PUT', 'PATCH'):
        return JsonResponse({'error': 'method not allowed'}, status=405)
    if not _is_admin(request):
        return JsonResponse({'error': 'admin token required'}, status=401)
    try:
        ev = Event.objects.get(pk=event_id)
    except Event.DoesNotExist:
        return JsonResponse({'error': 'Event not found'}, status=404)
    try:
        payload = json.loads(request.body)
        title = payload.get('title')
        date_str = payload.get('date')
        location = payload.get('location')
        quota = payload.get('quota')
        if title is not None:
            ev.title = title
        if date_str is not None:
            ev.date = date.fromisoformat(date_str)
        if location is not None:
            ev.location = location
        if quota is not None:
            ev.quota = int(quota)
        ev.save()
        return JsonResponse({'id': ev.id, 'title': ev.title, 'date': ev.date.isoformat() if ev.date else None, 'location': ev.location, 'quota': ev.quota})
    except Exception as e:
        return HttpResponseBadRequest(str(e))
