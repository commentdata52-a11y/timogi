import unittest
from urllib.parse import urlsplit,parse_qs
from core.links import reaction_link,BUTTON_LABEL
class LinkTests(unittest.TestCase):
 def test_official_link(self):
  u=urlsplit(reaction_link('post123','https://eitaa.com/timoji_app/reaction'))
  self.assertEqual(u.netloc,'eitaa.com')
  self.assertEqual(parse_qs(u.query),{'startapp':['post123'],'btn':[BUTTON_LABEL.replace(' ','.')]})
 def test_missing_or_invalid_config(self):
  for bad in ['', 'https://other.example/x_app/reaction','https://eitaa.com/timoji_app']:
   self.assertEqual(reaction_link('post123',bad,'https://example.org'),'https://example.org/?post=post123')
if __name__=='__main__':unittest.main()
