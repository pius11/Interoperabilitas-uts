from django.http import JsonResponse
from django.contrib.auth import get_user_model
from uts.api.read import _is_admin


def list_users(request):
    if not _is_admin(request):
        return JsonResponse({'error': 'admin required'}, status=401)
    User = get_user_model()
    users = User.objects.all()
    data = []
    for u in users:
        app = getattr(u, 'appuser', None)
        data.append({'id': u.id, 'username': u.username, 'email': u.email, 'category': getattr(app, 'category', None) if app else None})
    return JsonResponse({'users': data})
