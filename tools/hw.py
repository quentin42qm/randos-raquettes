import re,json,sys
def extract(s,key='const hwConfig = '):
    i=s.find(key)
    if i<0: return None
    i=s.find('{',i); d=0; ins=False; esc=False
    for j in range(i,len(s)):
        c=s[j]
        if ins:
            if esc: esc=False
            elif c=='\\': esc=True
            elif c=='"': ins=False
        else:
            if c=='"': ins=True
            elif c=='{': d+=1
            elif c=='}':
                d-=1
                if d==0: return json.loads(s[i:j+1])
if __name__=='__main__':
    s=open(sys.argv[1],encoding='utf-8').read()
    j=extract(s)
    def walk(o,p='',depth=0):
        if depth>4: return
        if isinstance(o,dict):
            for k,v in o.items():
                t=type(v).__name__
                print('  '*depth+k,t, (repr(v)[:100] if not isinstance(v,(dict,list)) else len(v)))
                if k not in('tabPoints',): walk(v,p+'.'+k,depth+1)
        elif isinstance(o,list) and o:
            walk(o[0],p+'[0]',depth+1)
    walk(j)
