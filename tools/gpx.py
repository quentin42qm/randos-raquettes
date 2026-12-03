import re,sys,json
def parse(path):
    s=open(path,encoding='utf-8',errors='ignore').read()
    pts=[]
    for m in re.finditer(r'<(trkpt|rtept)\s+([^>]*?)(/>|>(.*?)</\1>)',s,re.S):
        a=m.group(2); la=re.search(r'lat="([-\d.]+)"',a); lo=re.search(r'lon="([-\d.]+)"',a)
        if not la or not lo: continue
        e=re.search(r'<ele>([-\d.]+)</ele>',m.group(4) or '')
        pts.append([float(la.group(1)),float(lo.group(1)),float(e.group(1)) if e else None])
    segs=len(re.findall(r'<trkseg',s)); trks=len(re.findall(r'<trk>',s)+re.findall(r'<trk ',s))
    return pts,segs,trks
if __name__=='__main__':
    for f in sys.argv[1:]:
        p,sg,t=parse(f); print(f,len(p),'segs',sg,'trks',t,'ele' if p and p[0][2] is not None else 'noele')
