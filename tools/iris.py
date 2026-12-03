import re,html,json,sys
def txt(x): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',x))).strip()
def parse(path,url):
    s=open(path,encoding='utf-8',errors='ignore').read()
    r={'url':url}
    m=re.search(r'<h1[^>]*>(.*?)</h1>',s,re.S); r['name']=txt(m.group(1)) if m else None
    i=s.find('wpet-preview'); blk=html.unescape(s[i:i+6000])
    for lab,key in [('Niveau','level'),('Durée','dur'),('Dénivelé','den'),('Distance','dist'),('Altitude Max.','zmax')]:
        m=re.search(r'class="label">'+re.escape(lab)+r'</span>\s*<b class="value">(.*?)</b>',blk,re.S)
        r[key]=txt(m.group(1)) if m else None
    g=re.findall(r'https://static\.apidae-tourisme\.com/[^"\'\s<>]+\.gpx',s)
    # gpx in preview block first
    gb=re.findall(r'https://static\.apidae-tourisme\.com/[^"\'\s<>]+\.gpx',blk)
    r['gpx']=(gb or g or [None])[0]
    m=re.search(r'"geo":\{"@type":"GeoCoordinates","latitude":"([\d.]+)","longitude":"([\d.]+)"',s); r['start']=[float(m.group(1)),float(m.group(2))] if m else None
    m=re.search(r'itemprop="address"[^>]*>(.*?)<a',s,re.S); r['addr']=txt(m.group(1)) if m else None
    m=re.search(r'<meta name="description" content="([^"]*)"',s); r['og']=html.unescape(m.group(1)) if m else None
    m=re.search(r'"telephone":"([^"]+)"',s); r['tel']=m.group(1) if m else None
    # description block
    m=re.search(r'class="[^"]*wpet-description[^"]*"[^>]*>(.*?)</div>\s*</div>',s,re.S)
    r['desc']=txt(m.group(1))[:3000] if m else None
    return r
if __name__=='__main__':
    urls=open(sys.argv[1]).read().split()
    out=[parse(f'i{k+1}.html',u) for k,u in enumerate(urls)]
    json.dump(out,sys.stdout,ensure_ascii=False,indent=0)
