from django.http import JsonResponse
from uts.model.models import Event


def list_events(request):
    events = Event.objects.all()
    data = []
    for e in events:
        data.append({'id': e.id, 'title': e.title, 'date': e.date.isoformat() if e.date else None, 'location': e.location, 'quota': e.quota})
    return JsonResponse({'events': data})


def detail_event(request, event_id: int):
    try:
        e = Event.objects.get(pk=event_id)
    except Event.DoesNotExist:
        return JsonResponse({'error': 'Event not found'}, status=404)
    return JsonResponse({'id': e.id, 'title': e.title, 'date': e.date.isoformat() if e.date else None, 'location': e.location, 'quota': e.quota})
