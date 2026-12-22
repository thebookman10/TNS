import re,os
MOD=os.environ.get('MOD','struggle')
P=lambda *a:os.path.join(MOD,*a)
def text(p): return open(p,'rb').read().decode('latin-1')
KW=set('id title desc picture trigger mean_time_to_happen option immediate is_triggered_only fire_only_once potential allow effect ai_will_do factor modifier limit name tag exists year war has_country_flag has_global_flag has_country_modifier set_country_flag set_global_flag clr_country_flag clr_global_flag country_event province_event prestige owner controller add_core trade_goods life_rating capital culture primary_culture religion size this from'.split())
TOK=re.compile(r'"[^"\n]*"?|#[^\n]*|[{}=]|[^\s{}="#]+|\n')
class N(list): pass
def parse(s):
    toks=[];ln=1
    for m in TOK.finditer(s):
        t=m.group()
        if t=='\n': ln+=1; continue
        if t[0]=='#': continue
        toks.append((t,ln))
    i=0;n=len(toks)
    def block():
        nonlocal i
        out=N()
        while i<n:
            t,l=toks[i]
            if t=='}': i+=1; return out
            if t=='{': i+=1; out.append((None,block(),l)); continue
            if i+1<n and toks[i+1][0]=='=':
                i+=2
                if i<n and toks[i][0]=='{': i+=1; out.append((t,block(),l))
                elif i<n and toks[i][0]!='}': out.append((t,toks[i][0].strip('"'),l)); i+=1
                else: out.append((t,'',l))
            else: out.append((None,t.strip('"'),l)); i+=1
        return out
    r=N()
    while i<n: r.extend(block())
    return norm(r)
def norm(b):
    for i,(k,v,l) in enumerate(b):
        if k and k.lower() in('not','or','and'): k=k.upper()
        elif k and not re.fullmatch('[A-Z][A-Z0-9]{2}(_\\d+)?',k): k=k.lower() if k.lower() in KW else k
        b[i]=(k,v,l)
        if isinstance(v,N): norm(v)
    return b
def files(d):
    for f in sorted(os.listdir(P(d))):
        if f.endswith('.txt'): yield f,parse(text(P(d,f)))
def get(b,k,default=None):
    for kk,v,l in b:
        if kk and kk.lower()==k: return v
    return default
def walk(b,path=()):
    for k,v,l in b:
        yield k,v,l,path
        if isinstance(v,N): yield from walk(v,path+(k,))
