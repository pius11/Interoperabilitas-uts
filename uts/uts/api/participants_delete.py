from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from uts.model.models import Participant
from uts.api.read import _is_admin


@csrf_exempt
def delete_participant(request, participant_id: int):
    if request.method != 'DELETE':
        return JsonResponse({'error': 'method not allowed'}, status=405)
    if not _is_admin(request):
        return JsonResponse({'error': 'admin required'}, status=401)
    try:
        p = Participant.objects.get(pk=participant_id)
    except Participant.DoesNotExist:
        return JsonResponse({'error': 'Participant not found'}, status=404)
    # capture event to increment its quota when a participant is removed
    ev = getattr(p, 'event_id', None)
    p.delete()
    try:
        if ev is not None and ev.quota is not None:
            ev.quota = ev.quota + 1
            ev.save()
    except Exception:
        pass
    return HttpResponse(status=204)
