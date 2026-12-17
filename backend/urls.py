from django.contrib import admin
from django.urls import path
from core import views as v
urlpatterns=[path('admin/',admin.site.urls),path('api/login/',v.login),path('api/demo/',v.demo),path('api/me/',v.me),path('api/channels/',v.channels),path('api/channels/<int:pk>/',v.channel),path('api/posts/',v.posts),path('api/posts/<uuid:pk>/',v.post),path('api/posts/<uuid:pk>/react/',v.react),path('api/packs/',v.packs),path('api/packs/<int:pk>/upload/',v.upload),path('api/packs/<int:pk>/favorite/',v.favorite),path('api/packs/<int:pk>/report/',v.report),path('api/stats/',v.stats),path('api/history/',v.history),path('api/suggest/',v.suggest)]
