from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from uts.model.models import Event
from uts.api.read import _is_admin


@csrf_exempt
def delete_event(request, event_id: int):
    if request.method != 'DELETE':
        return JsonResponse({'error': 'method not allowed'}, status=405)
    if not _is_admin(request):
        return JsonResponse({'error': 'admin token required'}, status=401)
    try:
        ev = Event.objects.get(pk=event_id)
    except Event.DoesNotExist:
        return JsonResponse({'error': 'Event not found'}, status=404)
    ev.delete()
    return HttpResponse(status=204)
