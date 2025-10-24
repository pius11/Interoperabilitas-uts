import json
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import get_user_model

from uts.model.models import AppUser
from uts.api.read import _is_admin


@csrf_exempt
def update_user(request, user_id: int):
    if request.method not in ('PUT', 'PATCH'):
        return JsonResponse({'error': 'method not allowed'}, status=405)
    if not _is_admin(request):
        return JsonResponse({'error': 'admin required'}, status=401)
    User = get_user_model()
    try:
        u = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    try:
        payload = json.loads(request.body)
        category = payload.get('category')
        if category is not None:
            app, created = AppUser.objects.get_or_create(user=u, defaults={'category': category})
            if not created:
                app.category = category
                app.save()
        email = payload.get('email')
        if email is not None:
            u.email = email
            u.save()
        return JsonResponse({'id': u.id, 'username': u.username, 'email': u.email, 'category': getattr(u.appuser, 'category', None)})
    except Exception as e:
        return HttpResponseBadRequest(str(e))
