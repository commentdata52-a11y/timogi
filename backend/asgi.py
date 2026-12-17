import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE','settings')
from django.core.asgi import get_asgi_application
application_http=get_asgi_application()
from channels.routing import ProtocolTypeRouter,URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.urls import path
from core.realtime import PostConsumer
application=ProtocolTypeRouter({'http':application_http,'websocket':AllowedHostsOriginValidator(URLRouter([path('ws/posts/<uuid:pk>/',PostConsumer.as_asgi())]))})
