from core.health import readiness
from django.contrib import admin
from django.urls import path
from core import views as v
from core import publisher as pub
from core import typeface as font
from core import auto_publisher as auto_pub
urlpatterns=[path('healthz',readiness),path('api/channels/<int:pk>/connection/',auto_pub.connect),path('api/channels/<int:pk>/publish/',auto_pub.publish),path('api/typeface.ttf',font.public_font),path('api/typeface/manage/',font.manage_font),path('admin/',admin.site.urls),path('api/login/',v.login),path('api/publisher/',pub.publications),path('api/publisher/check/',pub.check_provider),path('api/me/',v.me),path('api/channels/',v.channels),path('api/channels/<int:pk>/',v.channel),path('api/posts/',v.posts),path('api/posts/<uuid:pk>/',v.post),path('api/posts/<uuid:pk>/react/',v.react),path('api/packs/',v.packs),path('api/packs/<int:pk>/upload/',v.upload),path('api/packs/<int:pk>/favorite/',v.favorite),path('api/packs/<int:pk>/report/',v.report),path('api/stats/',v.stats),path('api/history/',v.history),path('api/suggest/',v.suggest)]
