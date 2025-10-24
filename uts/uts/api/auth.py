import json
import jwt
from datetime import datetime, timedelta

from django.conf import settings
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import User

from uts.model.models import AppUser


def _get_user_from_request(request):
    """Return (user, appuser) or (None, None) after validating Bearer JWT in Authorization header."""
    auth = request.headers.get('Authorization') or request.META.get('HTTP_AUTHORIZATION')
    if not auth or not auth.startswith('Bearer '):
        return None, None
    token = auth.split(' ', 1)[1].strip()
    try:
        payload = jwt.decode(token, getattr(settings, 'JWT_SECRET', settings.SECRET_KEY), algorithms=[getattr(settings, 'JWT_ALGORITHM', 'HS256')])
        username = payload.get('username')
        user = None
        if username:
            User = get_user_model()
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist:
                return None, None
        if user:
            app = getattr(user, 'appuser', None)
            return user, app
    except Exception:
        return None, None
    return None, None


def _jwt_encode(username: str):
    secret = getattr(settings, 'JWT_SECRET', settings.SECRET_KEY)
    algo = getattr(settings, 'JWT_ALGORITHM', 'HS256')
    exp = datetime.utcnow() + timedelta(seconds=getattr(settings, 'JWT_EXP_DELTA_SECONDS', 86400))
    payload = {'username': username, 'exp': exp}
    token = jwt.encode(payload, secret, algorithm=algo)
    return token


@csrf_exempt
def register(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'method not allowed'}, status=405)
    try:
        payload = json.loads(request.body)
        username = payload.get('username')
        password = payload.get('password')
        email = payload.get('email')
        if not (username and password and email):
            return HttpResponseBadRequest('Missing fields')
        User = get_user_model()
        if User.objects.filter(username=username).exists():
            return JsonResponse({'error': 'username exists'}, status=400)
        user = User.objects.create_user(username=username, email=email, password=password)
        AppUser.objects.create(user=user, category='user')
        token = _jwt_encode(username)
        return JsonResponse({'token': token}, status=201)
    except Exception as e:
        return HttpResponseBadRequest(str(e))


@csrf_exempt
def login(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'method not allowed'}, status=405)
    try:
        payload = json.loads(request.body)
        username = payload.get('username')
        password = payload.get('password')
        if not (username and password):
            return HttpResponseBadRequest('Missing fields')
        user = authenticate(request, username=username, password=password)
        if user is None:
            return JsonResponse({'error': 'invalid credentials'}, status=401)
        # ensure AppUser exists
        AppUser.objects.get_or_create(user=user, defaults={'category': 'user'})
        token = _jwt_encode(username)
        return JsonResponse({'token': token})
    except Exception as e:
        return HttpResponseBadRequest(str(e))


def me(request):
    """Return current authenticated user info (id, username, email, category).

    Expects Authorization: Bearer <token>. Returns 401 if invalid or missing.
    """
    user, app = _get_user_from_request(request)
    if user is None:
        return JsonResponse({'error': 'invalid or missing token'}, status=401)
    return JsonResponse({'id': user.id, 'username': user.username, 'email': user.email, 'category': getattr(app, 'category', None) if app else None})
