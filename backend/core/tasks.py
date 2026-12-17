from celery import shared_task
from django.utils import timezone
from .models import Post
@shared_task
def close_expired(): return Post.objects.filter(active=True,ends__lte=timezone.now()).update(active=False)
