import sys,json,urllib.request,os,ssl
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from sheet import parse
url=sys.argv[1]; out=sys.argv[2]
if os.path.exists(out): sys.exit()
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
ctx=ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt') if os.path.exists('/root/.ccr/ca-bundle.crt') else None
try:
    s=urllib.request.urlopen(req,timeout=40,context=ctx).read().decode('utf-8','ignore')
except Exception as e:
    open(out,'w').write(json.dumps({'err':str(e),'url':url}));sys.exit()
tmp=out+'.html'; open(tmp,'w').write(s)
try: r=parse(tmp,url)
except Exception as e: r={'err':'parse '+str(e)}
os.remove(tmp)
r=r or {'err':'nosheet'}; r['src']=url
ra=any('aquette' in (l[0] or '') for l in (r.get('loco') or []))
if not ra: r={k:r.get(k) for k in ('src','name','loco','err')}
open(out,'w').write(json.dumps(r,ensure_ascii=False))
