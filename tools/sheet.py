import sys,os,json,glob,re,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hw import extract
def hav(a,b):
    R=6371000;r=math.pi/180
    dla=(b[0]-a[0])*r;dlo=(b[1]-a[1])*r
    s=math.sin(dla/2)**2+math.cos(a[0]*r)*math.cos(b[0]*r)*math.sin(dlo/2)**2
    return 2*R*math.asin(math.sqrt(s))
def parse(path,url=None):
    s=open(path,encoding='utf-8').read()
    j=extract(s,'const HwSheet = ')
    if not j: return None
    it=(j.get('dataItinerary') or {}).get('itinerary') or {}
    pts=[[p['lat'],p['lng']] for p in it.get('tabPoints') or []]
    tm=it.get('topographieMetrics') or {}
    loc=j.get('locomotions') or []
    topo=' '.join(x.get('value','') for x in j.get('sfThematicDescription') or [] if 'Topo' in (x.get('type') or ''))
    docs=[d['URL'] for d in j.get('documents') or [] if 'gpx' in (d.get('mimeType') or '')+d.get('URL','').lower()]
    g=j.get('geolocations') or {}
    ph=[]
    for c in (j.get('contactsMultiples') or {}).get('establishments') or []:
        for p in c.get('phones') or []: ph.append(p if isinstance(p,str) else p.get('number') or p.get('value') or str(p))
    add=(j.get('additionals') or {})
    return dict(id=j.get('sheetId'),name=j.get('businessName'),slogan=j.get('slogan'),url=j.get('canonical') or url,
      start=[float(g['latitude']),float(g['longitude'])] if g.get('latitude') else None,alt=g.get('altitude'),locality=j.get('locality'),
      access=j.get('addressComplement'),period=((add.get('periods_inclear') or {}).get('_value')),
      loco=[(l.get('_locomotion') or l.get('locomotion'),l.get('difficulty'),l.get('duration')) for l in loc],
      locoIt=[(l.get('_locomotion'),l.get('_difficulte'),l.get('duree')) for l in it.get('locomotionType') or []],
      routeType=(it.get('_typeTraceItinerary') or {}).get('label'),len=tm.get('length') or it.get('length'),
      up=tm.get('positiveElevation'),down=tm.get('negativeElevation'),zmax=tm.get('altitudeMax'),zmin=tm.get('altitudeMin'),
      npts=len(pts),pts=pts,prof=it.get('topographiePoints'),topo=topo,gpx=docs,phones=ph,tariff=j.get('tariffComplement'),
      linked=j.get('linkedSheetIds'),desc=j.get('description'))
if __name__=='__main__':
    out=[]
    for f in sys.argv[1:]:
        r=parse(f)
        if r: out.append(r)
    json.dump(out,sys.stdout,ensure_ascii=False)
