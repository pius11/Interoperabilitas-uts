"""
URL configuration for uts project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from uts.api import events_create, events_read, events_update, events_delete, participants_create, participants_read, participants_update, participants_delete, users_list, users_update, users_delete, auth
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from django.http import HttpResponse
import pathlib

urlpatterns = [
    path('admin/', admin.site.urls),

    # Events - separated endpoints
    path('api/events/list/', events_read.list_events, name='events_list'),
    path('api/events/create/', events_create.create_event, name='events_create'),
    path('api/events/<int:event_id>/read/', events_read.detail_event, name='events_detail'),
    path('api/events/<int:event_id>/update/', events_update.update_event, name='events_update'),
    path('api/events/<int:event_id>/delete/', events_delete.delete_event, name='events_delete'),

    # Participants
    path('api/participants/register/', participants_create.register_participant, name='participants_register'),
    path('api/participants/list/', participants_read.list_participants, name='participants_list'),
    path('api/participants/<int:participant_id>/update/', participants_update.update_participant, name='participants_update'),
    path('api/participants/<int:participant_id>/delete/', participants_delete.delete_participant, name='participants_delete'),

    # Users (admin only)
    path('api/users/list/', users_list.list_users, name='users_list'),
    path('api/users/<int:user_id>/update/', users_update.update_user, name='users_update'),
    path('api/users/<int:user_id>/delete/', users_delete.delete_user, name='users_delete'),

    # Simple UI served from uts/view/index.html
    path('ui/', lambda request: HttpResponse(pathlib.Path(__file__).resolve().parent.parent.joinpath('uts', 'view', 'index.html').read_text(), content_type='text/html'), name='frontend'),
    path('ui/login/', lambda request: HttpResponse(pathlib.Path(__file__).resolve().parent.parent.joinpath('uts', 'view', 'login.html').read_text(), content_type='text/html'), name='ui_login'),
    path('ui/register/', lambda request: HttpResponse(pathlib.Path(__file__).resolve().parent.parent.joinpath('uts', 'view', 'register.html').read_text(), content_type='text/html'), name='ui_register'),
    path('ui/admin-dashboard/', lambda request: HttpResponse(pathlib.Path(__file__).resolve().parent.parent.joinpath('uts', 'view', 'admin_dashboard.html').read_text(), content_type='text/html'), name='ui_admin_dashboard'),

    # Auth endpoints (register & login returning JWT)
    path('api/auth/register/', auth.register, name='auth_register'),
    path('api/auth/login/', auth.login, name='auth_login'),
    path('api/auth/me/', auth.me, name='auth_me'),
    # SimpleJWT token endpoints
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
