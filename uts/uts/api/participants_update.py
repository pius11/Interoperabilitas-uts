import json
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt

from uts.model.models import Participant, Event
from uts.api.read import _is_admin


@csrf_exempt
def update_participant(request, participant_id: int):
    if request.method not in ('PUT', 'PATCH'):
        return JsonResponse({'error': 'method not allowed'}, status=405)
    if not _is_admin(request):
        return JsonResponse({'error': 'admin required'}, status=401)
    try:
        p = Participant.objects.get(pk=participant_id)
    except Participant.DoesNotExist:
        return JsonResponse({'error': 'Participant not found'}, status=404)
    try:
        payload = json.loads(request.body)
        name = payload.get('name')
        email = payload.get('email')
        event_id = payload.get('event_id')
        if name is not None:
            p.name = name
        if email is not None:
            # ensure unique per event
            if Participant.objects.filter(event_id=p.event_id, email=email).exclude(pk=p.pk).exists():
                return JsonResponse({'error': 'email already used for this event'}, status=400)
            p.email = email
        if event_id is not None:
            try:
                new_ev = Event.objects.get(pk=event_id)
            except Event.DoesNotExist:
                return JsonResponse({'error': 'Event not found'}, status=404)
            # if moving to a different event, adjust quotas
            old_ev = p.event_id
            if old_ev is None or old_ev.id != new_ev.id:
                # check new event quota
                if new_ev.quota is not None and new_ev.quota <= 0:
                    return JsonResponse({'error': 'target event quota full'}, status=400)
                try:
                    # decrement new event
                    if new_ev.quota is not None:
                        new_ev.quota = new_ev.quota - 1
                        new_ev.save()
                    # increment old event
                    if old_ev is not None and old_ev.quota is not None:
                        old_ev.quota = old_ev.quota + 1
                        old_ev.save()
                except Exception:
                    pass
                p.event_id = new_ev
        p.save()
        return JsonResponse({'id': p.id, 'name': p.name, 'email': p.email, 'event_id': p.event_id.id})
    except Exception as e:
        return HttpResponseBadRequest(str(e))
