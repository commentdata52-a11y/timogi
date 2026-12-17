"""Official Eitaa mini-app deep links; no native message editing."""
from urllib.parse import urlsplit, urlencode, quote
import re
BUTTON_LABEL = 'واکنشت چیه؟ ثبت کن +'

def reaction_link(post_id, miniapp_url='', public_url='http://localhost:8080'):
    p = urlsplit(miniapp_url.strip())
    if (p.scheme == 'https' and p.netloc == 'eitaa.com' and not p.query and not p.fragment
            and re.fullmatch(r'/[A-Za-z0-9_]+_app/[A-Za-z0-9_-]+/?', p.path)):
        # Eitaa documents dot-separated words for button text.
        query = urlencode({'startapp': str(post_id), 'btn': BUTTON_LABEL.replace(' ', '.')}, quote_via=quote)
        return miniapp_url.rstrip('/') + '?' + query
    return public_url.rstrip('/') + '/?' + urlencode({'post': str(post_id)})
