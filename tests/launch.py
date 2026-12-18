"""Run after npm run build with Python Playwright and Chromium. No live accounts or network."""
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
import os,shutil

dist=Path(__file__).resolve().parents[1]/'frontend/dist'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
 for mode,width in [('blocked',360),('android',360),('desktop',1280),('web',768),('expired',360),('timeout',390),('missing',320)]:
  ctx=browser.new_context(viewport={'width':width,'height':800})
  page=ctx.new_page()
  errors=[];login=[]
  page.on('pageerror',lambda exc:errors.append(str(exc)))
  page.set_default_timeout(22000)
  page.add_init_script("""window.events=[];
   window.EitaaWebviewProxy={postEvent:t=>events.push(t)};
   Object.defineProperty(window,'localStorage',{get(){throw new Error('disabled')}});
   history.replaceState=()=>{throw new Error('disabled')};""")
  if mode=='timeout':
   page.add_init_script("""const nativeFetch=window.fetch;
    window.fetch=(url,options)=>url==='/api/login/'?new Promise((resolve,reject)=>{
      window.pendingBody=JSON.parse(options.body);
      options.signal.addEventListener('abort',()=>reject(new DOMException('Aborted','AbortError')));
    }):nativeFetch(url,options)""")
  if mode=='desktop':
   page.add_init_script("""delete window.EitaaWebviewProxy;window.external.notify=s=>events.push(JSON.parse(s).eventType);""")
  if mode=='web':
   page.add_init_script("""delete window.EitaaWebviewProxy;addEventListener('message',e=>events.push(JSON.parse(e.data).eventType))""")
  def serve(route):
   u=urlsplit(route.request.url)
   if u.hostname=='web.eitaa.com':
    return route.fulfill(content_type='text/html',body='<iframe src="https://timoji.test/" style="width:100%;height:760px"></iframe>')
   if u.hostname=='developer.eitaa.com':
    if mode=='blocked':return route.abort()
    init='' if mode=='missing' else 'test-only'
    return route.fulfill(content_type='application/javascript',body="""setTimeout(()=>{window.Eitaa={WebApp:{ready(){events.push('ready')},initData:'%s'}}},350)"""%init)
   assert u.hostname=='timoji.test'
   if u.path.startswith('/launch/'):return route.fulfill(status=204)
   if u.path=='/api/login/':
    login.append(route.request.post_data_json)
    if mode=='expired':return route.fulfill(status=403,json={'detail':'AUTH-03'})
    return route.fulfill(json={'name':'آزمایش','token':'mock','eitaa_id':'99','theme':'mint','notice':'خبر تازه'})
   if u.path.startswith('/api/'):return route.fulfill(json=[])
   return route.fulfill(path=dist/(u.path[1:] or 'index.html'))
  ctx.route('**/*',serve)
  page.goto('https://web.eitaa.com/' if mode=='web' else 'https://timoji.test/',wait_until='domcontentloaded')
  frame=page.frame_locator('iframe') if mode=='web' else page
  page.wait_for_function("events.includes('web_app_ready')",timeout=3500)
  code={'expired':'AUTH-03','timeout':'NET-01','blocked':'SDK-02','missing':'SDK-01'}.get(mode)
  if code:
   frame.get_by_text(code).wait_for()
   assert not frame.locator('.festival-home').count()
  else:
   frame.get_by_text('ادامه به تیموجی').click()
   frame.get_by_text('خبر تازه').wait_for()
   assert frame.locator('html').get_attribute('data-appearance')=='mint'
   assert frame.locator('html').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
   assert frame.locator('.sound-toggle').get_attribute('aria-pressed')=='false'
  if mode=='timeout':login.append(page.evaluate('window.pendingBody'))
  assert login==([] if mode in ('blocked','missing') else [{'initData':'test-only'}])
  assert not errors,errors
  page.wait_for_timeout(150)
  print(mode,'OK',flush=True)
  ctx.close()
 browser.close()
