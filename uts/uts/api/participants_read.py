from django.http import JsonResponse
from uts.model.models import Participant
from uts.api.read import _is_admin


def list_participants(request):
    if not _is_admin(request):
        return JsonResponse({'error': 'admin required'}, status=401)
    parts = Participant.objects.select_related('event_id').all()
    data = []
    for p in parts:
        data.append({'id': p.id, 'name': p.name, 'email': p.email, 'event_id': p.event_id.id})
    return JsonResponse({'participants': data})
