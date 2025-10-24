import json
from datetime import date

from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseNotAllowed, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from uts.model.models import Event, Participant
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
import jwt
from datetime import datetime


def _is_admin(request):
    """Return True if request is from an admin user.

    Accepts either:
    - Authorization: Bearer <jwt_token>
    - X-ADMIN-TOKEN header (legacy)
    """
    # 1) Check JWT Bearer token
    auth = request.headers.get('Authorization') or request.META.get('HTTP_AUTHORIZATION')
    if auth and auth.startswith('Bearer '):
        token = auth.split(' ', 1)[1].strip()
        try:
            payload = jwt.decode(token, getattr(settings, 'JWT_SECRET', settings.SECRET_KEY), algorithms=[getattr(settings, 'JWT_ALGORITHM', 'HS256')])
            # token may carry username or user_id depending on issuer
            username = payload.get('username')
            user_id = payload.get('user_id') or payload.get('user')
            User = get_user_model()
            u = None
            if username:
                try:
                    u = User.objects.get(username=username)
                except User.DoesNotExist:
                    return False
            elif user_id:
                try:
                    u = User.objects.get(pk=int(user_id))
                except Exception:
                    return False
            else:
                return False
            # check AppUser relation
            app = getattr(u, 'appuser', None)
            return app is not None and getattr(app, 'category', None) == 'admin'
        except Exception:
            return False

    # 2) Legacy ADMIN_TOKEN header
    token = request.headers.get('X-ADMIN-TOKEN') or request.META.get('HTTP_X_ADMIN_TOKEN')
    return bool(token and token == getattr(settings, 'ADMIN_TOKEN', None))


def serialize_event(ev: Event):
    return {
        'id': ev.id,
        'title': ev.title,
        'date': ev.date.isoformat() if ev.date else None,
        'location': ev.location,
        'quota': ev.quota,
    }


def serialize_participant(p: Participant):
    return {
        'id': p.id,
        'name': p.name,
        'email': p.email,
        'event_id': p.event_id.id if p.event_id else None,
    }


def events_list(request):
    if request.method == 'GET':
        events = Event.objects.all()
        data = [serialize_event(e) for e in events]
        return JsonResponse({'events': data})

    if request.method == 'POST':
        # require simple admin token for creating events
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
            return JsonResponse(serialize_event(ev), status=201)
        except Exception as e:
            return HttpResponseBadRequest(str(e))

    return HttpResponseNotAllowed(['GET', 'POST'])


@csrf_exempt
def events_detail(request, event_id: int):
    try:
        ev = Event.objects.get(pk=event_id)
    except Event.DoesNotExist:
        return JsonResponse({'error': 'Event not found'}, status=404)

    if request.method == 'GET':
        return JsonResponse(serialize_event(ev))

    if request.method in ('PUT', 'PATCH'):
        if not _is_admin(request):
            return JsonResponse({'error': 'admin token required'}, status=401)
        try:
            payload = json.loads(request.body)
            title = payload.get('title')
            date_str = payload.get('date')
            location = payload.get('location')
            quota = payload.get('quota')
            if title is not None:
                ev.title = title
            if date_str is not None:
                ev.date = date.fromisoformat(date_str)
            if location is not None:
                ev.location = location
            if quota is not None:
                ev.quota = int(quota)
            ev.save()
            return JsonResponse(serialize_event(ev))
        except Exception as e:
            return HttpResponseBadRequest(str(e))

    if request.method == 'DELETE':
        if not _is_admin(request):
            return JsonResponse({'error': 'admin token required'}, status=401)
        ev.delete()
        return HttpResponse(status=204)

    return HttpResponseNotAllowed(['GET', 'PUT', 'PATCH', 'DELETE'])


@csrf_exempt
def register_participant(request):
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])
    try:
        payload = json.loads(request.body)
        name = payload.get('name')
        email = payload.get('email')
        event_id = payload.get('event_id')
        if not (name and email and event_id):
            return HttpResponseBadRequest('Missing fields')
        ev = Event.objects.get(pk=event_id)
        p = Participant.objects.create(name=name, email=email, event_id=ev)
        return JsonResponse(serialize_participant(p), status=201)
    except Event.DoesNotExist:
        return JsonResponse({'error': 'Event not found'}, status=404)
    except Exception as e:
        return HttpResponseBadRequest(str(e))


def participants_list(request):
    if request.method != 'GET':
        return HttpResponseNotAllowed(['GET'])
    parts = Participant.objects.select_related('event_id').all()
    data = [serialize_participant(p) for p in parts]
    return JsonResponse({'participants': data})


def frontend(request):
        # Simple HTML + Fetch UI to list events and register participants
        html = '''
<!doctype html>
<html>
    <head>
        <meta charset="utf-8">
        <title>Events UI</title>
    </head>
    <body>
        <h1>Events</h1>
        <div id="events"></div>

        <h2>Register</h2>
        <form id="reg">
            <label>Name: <input name="name" required></label><br>
            <label>Email: <input name="email" type="email" required></label><br>
            <label>Event ID: <input name="event_id" type="number" required></label><br>
            <button type="submit">Register</button>
        </form>

        <script>
            async function loadEvents(){
                const res = await fetch('/api/events/');
                const data = await res.json();
                const el = document.getElementById('events');
                el.innerHTML = data.events.map(e => `<div><strong>${e.id} - ${e.title}</strong> (${e.date}) @ ${e.location} | quota: ${e.quota}</div>`).join('');
            }
            document.getElementById('reg').addEventListener('submit', async (ev)=>{
                ev.preventDefault();
                const f = ev.target;
                const payload = { name: f.name.value, email: f.email.value, event_id: parseInt(f.event_id.value) };
                const res = await fetch('/api/register/', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload)});
                if(res.status===201){ alert('Registered'); f.reset(); }
                else { const txt = await res.text(); alert('Error: '+txt); }
            });
            loadEvents();
        </script>
    </body>
</html>
'''
        return HttpResponse(html)
