import json
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt

from uts.model.models import Event, Participant


@csrf_exempt
def register_participant(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'method not allowed'}, status=405)
    try:
        payload = json.loads(request.body)
        name = payload.get('name')
        email = payload.get('email')
        event_id = payload.get('event_id')
        if not (name and email and event_id):
            return HttpResponseBadRequest('Missing fields')
        ev = Event.objects.get(pk=event_id)
        # validation: unique email per event
        if Participant.objects.filter(event_id=ev, email=email).exists():
            return JsonResponse({'error': 'email already registered for this event'}, status=400)
        # validation: check remaining quota
        if ev.quota is not None and ev.quota <= 0:
            return JsonResponse({'error': 'event quota full'}, status=400)

        p = Participant.objects.create(name=name, email=email, event_id=ev)
        # decrement remaining quota (if quota is used as remaining seats)
        try:
            if ev.quota is not None:
                ev.quota = ev.quota - 1
                ev.save()
        except Exception:
            # best-effort: if saving quota fails, ignore but participant was created
            pass

        return JsonResponse({'id': p.id, 'name': p.name, 'email': p.email, 'event_id': ev.id}, status=201)
    except Event.DoesNotExist:
        return JsonResponse({'error': 'Event not found'}, status=404)
    except Exception as e:
        return HttpResponseBadRequest(str(e))
