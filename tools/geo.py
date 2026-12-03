import math,json,os,ssl,time,urllib.request,urllib.parse
R=6371000
def hav(a,b):
    r=math.pi/180;dla=(b[0]-a[0])*r;dlo=(b[1]-a[1])*r
    s=math.sin(dla/2)**2+math.cos(a[0]*r)*math.cos(b[0]*r)*math.sin(dlo/2)**2
    return 2*R*math.asin(math.sqrt(min(1,s)))
def length(p): return sum(hav(p[i-1],p[i]) for i in range(1,len(p)))
def resample(ll,step):
    out=[ll[0]];cum=[0]
    for i in range(1,len(ll)): cum.append(cum[-1]+hav(ll[i-1],ll[i]))
    tot=cum[-1];n=max(2,int(round(tot/step))+1);st=tot/(n-1) if n>1 else 0;j=1
    for k in range(1,n-1):
        t=k*st
        while j<len(ll)-1 and cum[j]<t: j+=1
        f=(t-cum[j-1])/((cum[j]-cum[j-1]) or 1)
        out.append([ll[j-1][0]+(ll[j][0]-ll[j-1][0])*f,ll[j-1][1]+(ll[j][1]-ll[j-1][1])*f])
    out.append(ll[-1]);return out,st
def _xy(p,lat0):
    return (p[1]*math.cos(lat0*math.pi/180)*111320,p[0]*110540)
def simplify(pts,tol=4.0):
    if len(pts)<3: return pts
    lat0=pts[0][0];xy=[_xy(p,lat0) for p in pts];keep=[False]*len(pts);keep[0]=keep[-1]=True
    stack=[(0,len(pts)-1)]
    while stack:
        a,b=stack.pop();ax,ay=xy[a];bx,by=xy[b];dx,dy=bx-ax,by-ay;L2=dx*dx+dy*dy;md=-1;mi=None
        for i in range(a+1,b):
            px,py=xy[i]
            if L2==0: d=math.hypot(px-ax,py-ay)
            else:
                t=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2));d=math.hypot(px-ax-t*dx,py-ay-t*dy)
            if d>md: md=d;mi=i
        if md>tol: keep[mi]=True;stack+=[(a,mi),(mi,b)]
    return [p for p,k in zip(pts,keep) if k]
def encz(z):
    # profil d'altitude : écarts successifs en mètres, même codage que les polylignes (≈ 1 caractère par point)
    out=[];prev=0
    for v in z:
        v=int(round(v));d=v-prev;prev=v;d=~(d<<1) if d<0 else d<<1
        while d>=0x20: out.append(chr((0x20|(d&0x1f))+63));d>>=5
        out.append(chr(d+63))
    return ''.join(out)
def enc(pts):
    # Google polyline, précision 1e5
    out=[];pl=0;pg=0
    for la,lo in pts:
        a=int(round(la*1e5));b=int(round(lo*1e5))
        for v in (a-pl,b-pg):
            v=~(v<<1) if v<0 else v<<1
            while v>=0x20: out.append(chr((0x20|(v&0x1f))+63));v>>=5
            out.append(chr(v+63))
        pl,pg=a,b
    return ''.join(out)
CTX=ssl.create_default_context(cafile='/root/.ccr/ca-bundle.crt') if os.path.exists('/root/.ccr/ca-bundle.crt') else None
def getj(u,tries=4):
    for k in range(tries):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'randos-raquettes-build'}),timeout=60,context=CTX).read())
        except Exception as e:
            err=e;time.sleep(2*(k+1))
    raise err
def elev(pts):
    z=[]
    for i in range(0,len(pts),150):
        c=pts[i:i+150]
        u='https://data.geopf.fr/altimetrie/1.0/calcul/alti/rest/elevation.json?lon='+'|'.join('%.6f'%p[1] for p in c)+'&lat='+'|'.join('%.6f'%p[0] for p in c)+'&resource=ign_rge_alti_wld&zonly=true'
        j=getj(u);z+=[v if isinstance(v,(int,float)) else (v or {}).get('z') for v in j['elevations']]
    for i,v in enumerate(z):
        if v is None or v<-50 or v>5000: z[i]=None
    n=len(z)
    for i in range(n):
        if z[i] is None:
            a=i-1;b=i+1
            while b<n and z[b] is None:b+=1
            z[i]=z[b] if a<0 else z[a] if b>=n else z[a]+(z[b]-z[a])/(b-a)
    return z
def route(a,b,profile,via=()):
    f=lambda p:'%.6f,%.6f'%(p[1],p[0])
    u=('https://data.geopf.fr/navigation/itineraire?resource=%s&profile=%s&optimization=%s&start=%s&end=%s%s&geometryFormat=geojson&getSteps=false&timeUnit=minute&distanceUnit=kilometer'
       %('bdtopo-osrm' if profile=='car' else 'bdtopo-pgr',profile,'fastest' if profile=='car' else 'shortest',f(a),f(b),('&intermediates='+urllib.parse.quote('|'.join(f(v) for v in via))) if via else ''))
    j=getj(u);c=j['geometry']['coordinates']
    return {'ll':[[y,x] for x,y in c],'dist':float(j['distance']),'dur':float(j['duration'])}
