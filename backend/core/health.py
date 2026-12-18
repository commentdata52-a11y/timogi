"""Public readiness check. Do not expose configuration or exception text."""
from django.db import DatabaseError, connection
from django.http import HttpResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe


@never_cache
@require_safe
def readiness(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            if cursor.fetchone() == (1,):
                return HttpResponse('ok', content_type='text/plain')
    except DatabaseError:
        pass
    return HttpResponse('unavailable', status=503, content_type='text/plain')
