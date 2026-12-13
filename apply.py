"""Apply only explicitly selected, hash-pinned JSON proposals to shops.js."""
import sys,json,hashlib,datetime,re,os
from pathlib import Path
from urllib.parse import urlparse
base=Path(__file__).resolve().parent
file=base/'shops.js'
prefix='window.shops = '
def check(ok):
    if not ok: raise SystemExit('停止しました。承認ID・版・重複・変更前の値・書式を確認してください。')
def field(f):
    check(set(f)=={'value','date','urls'} and isinstance(f['value'],str) and f['value'].strip())
    check(datetime.date.fromisoformat(f['date']).isoformat()==f['date'])
    check(isinstance(f['urls'],list) and f['urls'] and all(urlparse(u).scheme=='https' and urlparse(u).hostname for u in f['urls']))
def valid(data):
    ids=set(); pairs=set()
    for s in data:
        check(set(s)==set('name kind address station official online id menus'.split()))
        check(re.fullmatch('[a-z0-9-]+',s['id']) and s['id'] not in ids)
        ids.add(s['id'])
        for k in s.keys()-{'id','menus'}: field(s[k])
        pair=(s['name']['value'],s['address']['value'])
        check(pair not in pairs and s['station']['value'] in ['蔵前','両国','中目黒','恵比寿'])
        pairs.add(pair)
        check(s['menus'] and len({m['name']['value'] for m in s['menus']})==len(s['menus']))
        for m in s['menus']:
            check(set(m)=={'name','price','sweet','take'})
            for f in m.values():field(f)
            for k in ['sweet','take']:check(m[k]['value'] in ['可','不可','未確認'])
raw=Path(sys.argv[1]).read_bytes()
digest=hashlib.sha256(raw).hexdigest()
items=json.loads(raw)
original=file.read_text()
check(original.startswith(prefix))
data=json.loads(original[len(prefix):])
valid(data)
check(len({x['id'] for x in items})==len(items))
if len(sys.argv)==2:
    print(digest)
    for x in items: print(json.dumps(x,ensure_ascii=False))
    sys.exit()
check(len(sys.argv)>4 and sys.argv[2]=='--approve' and sys.argv[3]==digest)
for key in sys.argv[4:]:
    row=[x for x in items if x['id']==key]
    check(len(row)==1)
    x=row[0]
    check(not x.get('test') or (base/'TEST_ONLY').exists())
    s=next((s for s in data if s['id']==x['shop']),None)
    k=x['field']
    if k=='new':
        check(not s and x['before'] is None and x['after']['id']==x['shop'])
        data.append(x['after'])
    elif k=='addMenu':
        check(s and x['before'] is None)
        s['menus'].append(x['after'])
    else:
        check(s and k not in ['id','menus'])
        obj=s if not x['menu'] else next((m for m in s['menus'] if m['name']['value']==x['menu']),None)
        check(obj and obj[k]==x['before'])
        obj[k]=x['after']
valid(data)
new=prefix+json.dumps(data,ensure_ascii=False,indent=2)+'\n'
check(file.read_text()==original)
backup=base/('backup-'+hashlib.sha256(original.encode()).hexdigest()[:12]+'.txt')
backup.write_text(original)
tmp=base/'shops.tmp'
tmp.write_text(new)
os.replace(tmp,file)
check(file.read_text()==new)
print('反映・再読済み',sys.argv[4:],backup)
