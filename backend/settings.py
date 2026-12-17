import os
from pathlib import Path
BASE_DIR=Path(__file__).resolve().parent
DEBUG=os.getenv('DEBUG','0')=='1'
SECRET_KEY=os.environ['SECRET_KEY']
ALLOWED_HOSTS=os.getenv('ALLOWED_HOSTS','localhost,127.0.0.1').split(',')
INSTALLED_APPS=['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','rest_framework','channels','core']
MIDDLEWARE=['django.middleware.security.SecurityMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF='urls'; ASGI_APPLICATION='asgi.application'
TEMPLATES=[{'BACKEND':'django.template.backends.django.DjangoTemplates','APP_DIRS':True,'DIRS':[BASE_DIR/'templates'],'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
DATABASES={'default':{'ENGINE':'django.db.backends.postgresql','NAME':os.getenv('POSTGRES_DB','timoji'),'USER':os.getenv('POSTGRES_USER','timoji'),'PASSWORD':os.getenv('POSTGRES_PASSWORD',''),'HOST':os.getenv('DB_HOST','db'),'PORT':'5432'}} if os.getenv('DB_HOST') else {'default':{'ENGINE':'django.db.backends.sqlite3','NAME':BASE_DIR/'db.sqlite3'}}
STATIC_URL='/static/'; STATIC_ROOT=BASE_DIR/'staticfiles'; MEDIA_URL='/media/'; MEDIA_ROOT=BASE_DIR/'media'
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'; LANGUAGE_CODE='fa'; TIME_ZONE='Asia/Tehran'; USE_TZ=True
REST_FRAMEWORK={'DEFAULT_AUTHENTICATION_CLASSES':['core.auth.Bearer'],'DEFAULT_PERMISSION_CLASSES':['rest_framework.permissions.IsAuthenticated'],'DEFAULT_THROTTLE_CLASSES':['rest_framework.throttling.UserRateThrottle','rest_framework.throttling.AnonRateThrottle'],'DEFAULT_THROTTLE_RATES':{'user':'120/min','anon':'30/min'}}
REDIS_URL=os.getenv('REDIS_URL',''); CHANNEL_LAYERS={'default':{'BACKEND':'channels_redis.core.RedisChannelLayer','CONFIG':{'hosts':[REDIS_URL]}}} if REDIS_URL else {'default':{'BACKEND':'channels.layers.InMemoryChannelLayer'}}
CACHES={'default':{'BACKEND':'django.core.cache.backends.redis.RedisCache','LOCATION':REDIS_URL}} if REDIS_URL else {'default':{'BACKEND':'django.core.cache.backends.locmem.LocMemCache'}}
CELERY_BROKER_URL=REDIS_URL or 'memory://'; CELERY_RESULT_BACKEND=REDIS_URL or 'cache+memory://'
DATA_UPLOAD_MAX_MEMORY_SIZE=8*1024*1024; FILE_UPLOAD_MAX_MEMORY_SIZE=6*1024*1024
SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https'); SESSION_COOKIE_SECURE=not DEBUG; CSRF_COOKIE_SECURE=not DEBUG; SECURE_SSL_REDIRECT=not DEBUG; SECURE_HSTS_SECONDS=0 if DEBUG else 31536000; SECURE_CONTENT_TYPE_NOSNIFF=True
CSRF_TRUSTED_ORIGINS=[x for x in os.getenv('CSRF_TRUSTED_ORIGINS','').split(',') if x]
if os.getenv('S3_BUCKET'):
 STORAGES={'default':{'BACKEND':'storages.backends.s3.S3Storage','OPTIONS':{'bucket_name':os.environ['S3_BUCKET'],'endpoint_url':os.getenv('S3_ENDPOINT'),'access_key':os.getenv('S3_ACCESS_KEY'),'secret_key':os.getenv('S3_SECRET_KEY'),'default_acl':None,'querystring_auth':True,'file_overwrite':False}},'staticfiles':{'BACKEND':'django.contrib.staticfiles.storage.StaticFilesStorage'}}
CELERY_BEAT_SCHEDULE={'close-expired':{'task':'core.tasks.close_expired','schedule':60.0}}
