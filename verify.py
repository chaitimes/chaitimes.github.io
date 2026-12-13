# Requires playwright and chromium. All changes confined to a temporary copy.
import tempfile,shutil,os,sys,json,subprocess
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as w:
 root=Path(tmp)/'test'
 shutil.copytree(Path(__file__).resolve().parent,root)
 data=json.loads((root/'shops.js').read_text().split(' = ',1)[1])
 changes=[]
 for key,index,f,val in [('T1',0,'price','9999円'),('T2',0,'sweet','可'),('T3',1,'take','可'),('T4',1,'sweet','不可'),('T5',0,'take','不可')]:
    m=data[0]['menus'][index]
    changes.append(dict(id=key,shop='cobachi',menu=m['name']['value'],field=f,before=m[f],after=dict(m[f],value=val),test=True))
 (root/'pending.json').write_text(json.dumps(changes,ensure_ascii=False))
 cmd=[sys.executable,'apply.py','pending.json']
 digest=subprocess.check_output(cmd,cwd=root,text=True).splitlines()[0]
 def apply(*ids):
    return subprocess.run(cmd+['--approve',digest,*ids],cwd=root,capture_output=True).returncode
 assert apply('T1')!=0
 (root/'TEST_ONLY').touch()
 b=w.chromium.launch(executable_path=os.getenv('CHROME'),args=['--no-sandbox'])
 p=b.new_page()
 p.set_default_timeout(3000)
 for width in [320,390,1280]:
    p.set_viewport_size(dict(width=width,height=844))
    p.goto((root/'index.html').as_uri())
    assert p.locator('article').count()==5 and '9999' not in p.inner_text('body')
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    for i,s in enumerate(data):
        p.locator('h2 a').nth(i).click()
        p.wait_for_selector('dialog[open]')
        assert '9999' not in p.inner_text('dialog')
        assert p.locator('dialog').evaluate('e=>e.scrollWidth<=e.clientWidth')
        a=p.locator('article .route').nth(i).get_attribute('href')
        assert a==p.get_attribute('dialog .route','href')
        u=urlparse(a)
        assert u.hostname=='www.google.com' and u.path=='/maps/dir/' and parse_qs(u.query)=={'api':['1'],'destination':['東京都'+s['address']['value']+' '+s['name']['value']]}
        p.click('dialog button')
        p.wait_for_function('!location.hash')
    for station,n in [('蔵前',2),('両国',1),('中目黒',1),('恵比寿',1)]:
        p.select_option('#station',station)
        assert p.locator('article').count()==n
    p.click('#clear')
    for f in ['#sweet','#take']:
        p.select_option(f,'不可')
        assert p.locator('article').count()==0
        p.select_option(f,'未確認')
        assert p.locator('article').count()==5
    print(width,'OK')
 assert apply('T1','T2','T3','T4')==0 and apply('T1')!=0
 p.reload()
 assert '9999円' in p.inner_text('main')
 p.click('h2 a')
 p.wait_for_selector('dialog[open]')
 assert '9999円' in p.inner_text('dialog') and 'テイクアウト　不可' not in p.inner_text('dialog')
 p.click('dialog button')
 p.select_option('#sweet','可')
 p.select_option('#take','可')
 assert not p.locator('article').count()
 p.select_option('#sweet','不可')
 assert p.locator('article').count()==1 and 'wool' in p.inner_text('main')
 print('approval isolation, stale rejection, joint filters OK')
