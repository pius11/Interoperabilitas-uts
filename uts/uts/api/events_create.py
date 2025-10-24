import json
from datetime import date

from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings

from uts.model.models import Event
from uts.api.read import _is_admin


@csrf_exempt
def create_event(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'method not allowed'}, status=405)
    if not _is_admin(request):
        return JsonResponse({'error': 'admin token required'}, status=401)
    try:
        payload = json.loads(request.body)
        title = payload.get('title')
        date_str = payload.get('date')
        location = payload.get('location')
        quota = payload.get('quota')
        if not (title and date_str and location and quota is not None):
            return HttpResponseBadRequest('Missing fields')
        ev_date = date.fromisoformat(date_str)
        ev = Event.objects.create(title=title, date=ev_date, location=location, quota=int(quota))
        return JsonResponse({'id': ev.id, 'title': ev.title, 'date': ev.date.isoformat(), 'location': ev.location, 'quota': ev.quota}, status=201)
    except Exception as e:
        return HttpResponseBadRequest(str(e))
