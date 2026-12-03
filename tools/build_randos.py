"""Construit randos.json : itinéraires officiels (offices de tourisme, Apidae) + sorties AllTrails déjà retenues.
Usage : python3 build.py <dossier_web> <sortie.json>"""
import sys,os,json,glob,re,math,html,datetime
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from geo import hav,length,resample,simplify,enc,encz,elev,route
from gpx import parse as parse_gpx
W=sys.argv[1];OUT=sys.argv[2]
CACHE=os.path.join(W,'cache.json')
cache=json.load(open(CACHE)) if os.path.exists(CACHE) else {}
def save_cache(): json.dump(cache,open(CACHE,'w'))
cur=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'curated.json')))
HOME=cur['HOME']['ll']

# ---------- communes -> secteur / massif du BERA ----------
SECT={}
for c in ['Le Grand-Bornand','Saint-Jean-de-Sixt','La Clusaz','Manigod','Thônes','Les Villards-sur-Thônes','Serraval','Le Bouchet-Mont-Charvin','La Balme-de-Thuy','Dingy-Saint-Clair','Alex']: SECT[c]=('Aravis','Aravis')
for c in ['Entremont','Glières-Val-de-Borne','Le Petit-Bornand-les-Glières','Thorens-Glières','Fillière','Mont-Saxonnex','Le Reposoir','Brizon','Nancy-sur-Cluses']: SECT[c]=('Bornes','Aravis')
for c in ['Megève','Combloux','Demi-Quartier','Praz-sur-Arly','Cordon','Sallanches','Passy','Domancy']: SECT[c]=('Pays du Mont-Blanc',None)
for c in ['Saint-Gervais-les-Bains','Les Houches','Chamonix-Mont-Blanc','Les Contamines-Montjoie']: SECT[c]=('Pays du Mont-Blanc','Mont-Blanc')
for c in ['Arâches-la-Frasse','Saint-Sigismond','Mieussy','Taninges','Morillon','Samoëns','Châtillon-sur-Cluses','Flaine','Verchaix','Sixt-Fer-à-Cheval','Les Gets','Morzine','La Rivière-Enverse']: SECT[c]=('Giffre',None)
for c in ['La Muraz','Monnetier-Mornex','Beaumont','Présilly','Cruseilles']: SECT[c]=('Salève',None)
for c in ['Annecy','Quintal','Leschaux','Viuz-la-Chiesaz','Saint-Eustache','Faverges-Seythenex','Doussard','Chevaline','Lathuile','Montmin','Talloires-Montmin']: SECT[c]=('Lac d\'Annecy · Bauges','Bauges')

def clean(t):
    t=html.unescape(t or '').replace('\r','')
    return re.sub(r'[ \t]+',' ',t).strip()
def fmt_name(n):
    n=clean(n)
    n=re.sub(r'^[Ii]tin[ée]raire\s+(pi[ée]ton\s*[-/]?\s*)?raquettes?(\s*/\s*p[ée]destre)?\s*','',n)
    m=re.match(r'^(\d+)\s*-\s*(.*)$',n)
    if m: n=m.group(2)+' (n° '+m.group(1)+')'
    n=re.sub(r'^:\s*','',n)
    n=re.sub(r'\s*-\s*Itin[ée]raire( pi[ée]ton)?\s*/?\s*raquettes?\s*N°\s*(\d+)',r' (n° \2)',n)
    n=re.sub(r'\s*-\s*sentier raquettes$','',n,flags=re.I)
    n=re.sub(r'\s*-\s*Randonn[ée]e hivernale$','',n,flags=re.I)
    n=re.sub(r'^Sentier raquettes\s*:\s*','',n,flags=re.I)
    n=re.sub(r'^Itin[ée]raire raquettes?\s*-\s*','',n,flags=re.I)
    n=re.sub(r'^Balade raquettes?\s*:\s*','',n,flags=re.I)
    n=re.sub(r'^[\s\-–:]+','',n)
    n=re.sub(r'^Itin[ée]raire\s+raquettes?\s*:?\s*','',n,flags=re.I)
    n=re.sub(r'\s*[Nn]°\s*(\d+)\s*$',r' (n° \1)',n)
    n=re.sub(r'\s*\(itin[ée]raire balis[ée][^)]*\)?$','',n,flags=re.I)
    return n[:1].upper()+n[1:]
def diff(raw):
    r=(raw or '').lower()
    if 'facile' in r and 'diff' not in r: return 'Facile'
    if 'moyen' in r or 'mod' in r: return 'Modéré'
    if 'diff' in r or 'expert' in r or 'confirm' in r: return 'Difficile'
    return 'Modéré'
def rtype(t,closed):
    t=(t or '').lower()
    if 'simple' in t or 'itin' in t: return 'Aller simple'
    if 'retour' in t: return 'A/R'
    if 'boucle' in t: return 'Boucle'
    return 'Boucle' if closed else 'Aller simple'
BOILER=re.compile(r'(S[ée]curit[ée]s? et r[èe]gles|Pensez [àa] la faune|Respectez les propri)',re.I)
def desc_of(d):
    d=clean(d)
    m=BOILER.search(d)
    if m: d=d[:m.start()].strip()
    return d[:1500]

# ---------- sources ----------
recs=[]
def add(src,r,pts,prio):
    if not pts or len(pts)<5: return
    d=dict(r);d.update(src=src,prio=prio,pts=[[p[0],p[1]] for p in pts]);d.pop('prof',None);recs.append(d)
# Apidae (sites Woody : Grand-Bornand + Haute-Savoie Mont-Blanc)
for f in glob.glob(os.path.join(W,'gb','gb.json')):
    for r in json.load(open(f)): add('OT Le Grand-Bornand',r,r['pts'],0)
for f in glob.glob(os.path.join(W,'sm','j','*.json')):
    r=json.load(open(f))
    if r.get('pts'): add('Haute-Savoie Mont-Blanc',r,r['pts'],2)
# Sites Iris (Combloux, Megève) : GPX
ir=json.load(open(os.path.join(W,'iris','iris.json')))
for k,r in enumerate(ir):
    g=os.path.join(W,'iris','gpx','i%d.gpx'%(k+1))
    if not os.path.exists(g): continue
    pts,_,_=parse_gpx(g)
    rr=dict(id='iris%d'%k,name=r['name'],slogan=r.get('og'),url=r['url'],start=r.get('start'),locality='Megève' if 'megeve' in r['url'] else 'Combloux',
            access=r.get('addr'),period=None,loco=[['Raquettes',r.get('level'),r.get('dur')]],locoIt=[['Raquettes',r.get('level'),None]],
            routeType=None,len=None,topo='',gpx=[r['gpx']],phones=[r['tel']] if r.get('tel') else [],tariff=None,desc=r.get('desc') or '')
    try: rr['len']=float((r.get('dist') or '').replace(',','.').split()[0])*1000
    except Exception: pass
    m=re.match(r'(\d+)h(\d+)',r.get('dur') or '')
    if m: rr['locoIt']=[['Raquettes',r.get('level'),int(m.group(1))*60+int(m.group(2))]]
    add('OT '+rr['locality'],rr,pts,1)
print('brut',len(recs))

# ---------- normalisation des tracés ----------
for r in recs:
    p=r['pts']
    # points aberrants (sauts > 2 km) : on coupe
    q=[p[0]]
    for x in p[1:]:
        if hav(q[-1],x)<2000: q.append(x)
    p=q
    closed=hav(p[0],p[-1])<150
    s=r.get('start')
    if closed and s:
        i=min(range(len(p)),key=lambda i:hav(p[i],s))
        if 0<i<len(p)-1 and hav(p[i],s)<250: p=p[i:]+p[1:i+1]
    r['pts']=p;r['closed']=closed;r['L']=length(p)
    off=r.get('len') or 0;ratio=off/max(1,r['L'])
    r['ow']=False;r['bad']=False
    if not closed and 1.6<ratio<2.4 and re.search(r'retour|simple',r.get('routeType') or '',re.I) and 'descente' not in (r.get('name') or '').lower(): r['ow']=True;r['routeType']='Aller / Retour'
    elif off and ratio>1.33: r['bad']=True
    r['samp'],_=resample(p,40)

def overlap(a,b,tol=60):
    if not a or not b: return 0
    # grille grossière pour accélérer
    n=0
    for x in a:
        if any(abs(x[0]-y[0])<0.0008 and abs(x[1]-y[1])<0.0011 and hav(x,y)<tol for y in b): n+=1
    return n/len(a)

# ---------- doublons ----------
recs=[r for r in recs if not r['bad']]
recs.sort(key=lambda r:(r['prio'],-len(r.get('desc') or '')))
keep=[]
for r in recs:
    dup=None
    for k in keep:
        if hav(k['pts'][0],r['pts'][0])>3000 and hav(k['samp'][len(k['samp'])//2],r['samp'][len(r['samp'])//2])>3000: continue
        if 0.85<r['L']/max(1,k['L'])<1.18 and overlap(r['samp'],k['samp'])>0.85 and overlap(k['samp'],r['samp'])>0.85: dup=k;break
    if dup:
        dup.setdefault('alt_urls',[]).append(r['url'])
        for f in ('topo','access','period','tariff','slogan'):
            if not dup.get(f) and r.get(f): dup[f]=r[f]
        if len(desc_of(r.get('desc')))>len(desc_of(dup.get('desc'))): dup['desc']=r['desc']
        continue
    keep.append(r)
print('après doublons',len(keep))

# ---------- calculs : altitudes, temps de route ----------
items=[]
for r in keep:
    key='z:'+enc(simplify(r['pts'],8))[:60]+str(round(r['L']))
    sp=simplify(r['pts'],4)
    n=max(40,min(260,int(r['L']/25)))
    rs,step=resample(r['pts'],r['L']/(n-1))
    if key not in cache:
        cache[key]=[round(v,1) for v in elev(rs)];save_cache()
    z=cache[key]
    sm=[(z[max(0,i-1)]+z[i]+z[min(len(z)-1,i+1)])/3 for i in range(len(z))]
    up=dn=ku=kd=0
    for i in range(1,len(sm)):
        d=sm[i]-sm[i-1]
        if d>0: up+=d;ku+=step
        else: dn-=d;kd+=step
    hi=max(range(len(z)),key=lambda i:z[i])
    s=r['pts'][0]
    dk='car:%.5f,%.5f'%tuple(s)
    if dk not in cache:
        try: rt=route(HOME,s,'car');cache[dk]={'min':round(rt['dur'],1),'km':round(rt['dist'],1)}
        except Exception as e: cache[dk]=None
        save_cache()
    commune=r.get('locality') or ''
    sect=SECT.get(commune,(commune or 'Haute-Savoie',None))
    loco=(r.get('locoIt') or [[None,None,None]])[0]
    raw=loco[1] or ((r.get('loco') or [[None,None,None]])[0][1])
    name=fmt_name(r['name'])
    it=dict(id='ot'+re.sub(r'\D','',str(r.get('id') or ''))[:9] if str(r.get('id','')).isdigit() else 'ot-'+re.sub(r'[^a-z0-9]+','-',name.lower())[:40],
        n=name,m=sect[0]+' · '+commune,commune=commune,diff=diff(raw),diffRaw=raw,tr='na',type=rtype(r.get('routeType'),r['closed']),
        s={'n':(lambda t:t if 0<len(t)<=45 and not re.search(r'(bus|navette|voiture|^acc[eè]s)',t,re.I) and not t.endswith(':') else 'Départ · '+commune)(clean(r.get('access') or '').split('\n')[0].strip()),
           'll':[round(s[0],6),round(s[1],6)]},
        url=r['url'],src=r['src'],off=True,
        dur=loco[2] if isinstance(loco[2],(int,float)) else None,
        km=round(r['L']/1000*(2 if r['ow'] else 1),2),up=round(up+dn if r['ow'] else up),dn=round(up+dn if r['ow'] else dn),
        ku=round((ku+kd if r['ow'] else ku)/1000,2),kd=round((ku+kd if r['ow'] else kd)/1000,2),ow=r['ow'] or None,
        alt=round(z[hi]),altMin=round(min(z)),hi=[round(rs[hi][0],5),round(rs[hi][1],5)],
        trc=enc(sp),z=encz(z),step=round(step,1),
        drive=cache[dk],mf=sect[1],
        slogan=clean(r.get('slogan'))[:400],desc=desc_of(r.get('desc')),topo=clean(r.get('topo'))[:4000],
        acc=clean(r.get('access'))[:600],period=clean(r.get('period'))[:300],tarif=clean(r.get('tariff'))[:200],
        tel=(r.get('phones') or [None])[0],gpx=(r.get('gpx') or [None])[0],
        dog='laisse' if re.search(r'chiens?[^.]{0,30}laisse',(r.get('desc') or '')+(r.get('topo') or ''),re.I) else ('non' if re.search(r'chiens? (sont )?interdits?',(r.get('desc') or ''),re.I) else 'na'))
    if 'adapt' in name.lower():
        it['n']=re.sub(r'\s*-\s*Adapt[ée].*$','',name)+' · variante '+re.sub(r'^.*-\s*(Adapt[ée].*)$',r'\1',name).lower()
    if 'descente' in name.lower(): it['type']='Aller simple'
    it['_samp']=r['samp']
    items.append(it)
# ids uniques
seen={}
for it in items:
    b=it['id'];k=1
    while it['id'] in seen: k+=1;it['id']=b+'-'+str(k)
    seen[it['id']]=1

# ---------- sorties AllTrails déjà dans l'appli ----------
OFF_MATCH={'bouchet':r'.*Vall[ée]e du Bouchet \(n° 19\)','gettiers':r'La Boucle des Gettiers \(n° 18\)'}
cur_items=[]
for h in cur['D']:
    match=None
    for it in items:
        if h['id'] in OFF_MATCH and re.fullmatch(OFF_MATCH[h['id']],it['n']): match=it
    if match:
        match['notes']=h.get('notes');match['dog']=h.get('dog',match['dog']);match['mf']=h.get('mf') or match['mf'];match['cid']=h['id']
        continue
    c=dict(h);c['src']='AllTrails' if 'alltrails' in h['url'] else 'Office de tourisme'
    if h.get('trace') and h.get('o'):
        k='walk:'+h['id']
        if k not in cache:
            try:
                rt=route(h['s']['ll'],h['o']['ll'],'pedestrian',[v['ll'] for v in h.get('via',[])])
                ll=rt['ll']
                if hav(h['s']['ll'],ll[0])>10: ll=[h['s']['ll']]+ll
                if hav(h['o']['ll'],ll[-1])>10: ll=ll+[h['o']['ll']]
                cache[k]=ll
            except Exception as e: cache[k]=None
            save_cache()
        ll=cache[k]
        if ll:
            full=ll+ll[::-1][1:]  # aller-retour indicatif
            L=length(full);n=max(40,min(260,int(L/25)));rs,step=resample(full,L/(n-1))
            zk='z:walk:'+h['id']
            if zk not in cache: cache[zk]=[round(v,1) for v in elev(rs)];save_cache()
            z=cache[zk];hi=max(range(len(z)),key=lambda i:z[i])
            sm=[(z[max(0,i-1)]+z[i]+z[min(len(z)-1,i+1)])/3 for i in range(len(z))]
            up=sum(max(0,sm[i]-sm[i-1]) for i in range(1,len(sm)))
            c.update(trc=enc(simplify(full,4)),z=encz(z),step=round(step,1),ind=True,hi=[round(rs[hi][0],5),round(rs[hi][1],5)])
            if c.get('len') is None: c['km']=round(L/1000,2)
            if c.get('up') is None: c['up']=round(up)
            c['_samp'],_=resample(full,40)
    if c.get('len') is not None: c['km']=round(c['len']/1000,2)
    c['ku']=c['kd']=round((c.get('km') or 0)/2,2);c['dn']=c.get('up')
    if not c.get('noCar'):
        dk='car:%.5f,%.5f'%tuple(h['s']['ll'])
        if dk not in cache:
            try: rt=route(HOME,h['s']['ll'],'car');cache[dk]={'min':round(rt['dur'],1),'km':round(rt['dist'],1)}
            except Exception: cache[dk]=None
            save_cache()
        c['drive']=cache[dk]
    for f in ('len','trace','estUp'): c.pop(f,None)
    cur_items.append(c)

# Temps IGN (bdtopo-osrm) ~1,7x trop longs en montagne : calibré sur Annecy, Thônes, Cluses, Sallanches, La Clusaz
for i in cur_items+items:
    d=i.get('drive')
    if d: i['drive']={'min':round(d['min']/1.7),'km':round(d['km'],1)}
allit=cur_items+[i for i in items if i['drive'] is None or i['drive']['min']<=75]
print('officiels gardés',len(allit)-len(cur_items),'/',len(items),'+ AllTrails',len(cur_items))

# ---------- variantes : même départ ou tracés qui se recouvrent ----------
for a in allit:
    v=[]
    for b in allit:
        if a is b: continue
        sa,sb=a.get('_samp'),b.get('_samp')
        d0=hav(a['s']['ll'],b['s']['ll'])
        if d0>6000: continue
        ov=max(overlap(sa,sb),overlap(sb,sa)) if sa and sb else 0
        same=(a['n'].split(' · variante')[0]==b['n'].split(' · variante')[0])
        if same or ov>=0.3 or (d0<300 and ov>=0.1) or (not sa or not sb) and d0<400:
            v.append((0 if same else 1,-ov,d0,b['id']))
    v.sort();a['var']=[x[3] for x in v[:8]]
for a in allit: a.pop('_samp',None)
allit.sort(key=lambda h:(0 if h.get('fav') else 1,(h.get('drive') or {'min':0})['min'] if not h.get('noCar') else 0))
allit=[{k:v for k,v in h.items() if v not in (None,'',[])} for h in allit]
json.dump({'gen':datetime.date.today().isoformat(),'home':cur['HOME'],'items':allit},open(OUT,'w'),ensure_ascii=False,separators=(',',':'))
print('écrit',OUT,os.path.getsize(OUT))
