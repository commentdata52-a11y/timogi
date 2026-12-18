from django import template
from core.admin import dashboard_metrics

register=template.Library()

@register.simple_tag(takes_context=True)
def metrics(context):
 if not context['request'].user.is_superuser:return []
 digits=str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹')
 return [(label,format(value,',').translate(digits)) for label,value in dashboard_metrics()]
