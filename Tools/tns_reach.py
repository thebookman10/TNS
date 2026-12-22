import sys,collections,json,os,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from tns_lib import *
B=[]  # containers: (kind,id,file,line,cond blocks,effect blocks,callable)
tags=[]
for k,v,l in parse(text(P('common/countries.txt'))):
    if k and isinstance(v,str) and v.startswith('countries/'): tags.append(k)
T=set(tags)
owners=collections.Counter();cores=collections.defaultdict(set)
prov={}
for d,_,fs in os.walk(P('history/provinces')):
    for f in fs:
        m=re.match(r'\s*(\d+)',f)
        if not m or not f.endswith('.txt'): continue
        b=parse(text(os.path.join(d,f)));own=None
        for k,v,l in b:
            if k=='owner': own=v
            if k=='add_core': cores[v].add(int(m[1]))
        prov[int(m[1])]=(own,b,os.path.join(d,f))
        if own: owners[own]+=1
flags_hist=set()
for f in os.listdir(P('history/countries')):
    t=f[:3]
    for k,v,l,p in walk(parse(text(P('history/countries',f)))):
        if k=='set_country_flag': flags_hist.add(('c',v))
        if k=='set_global_flag': flags_hist.add(('g',v))
        if k=='add_country_modifier': flags_hist.add(('m',v if isinstance(v,str) else get(v,'name')))
        if k and 'country_flag' in k and k!='set_country_flag' and not isinstance(v,N): pass
always=[]
EV={}
for f,b in files('events'):
    for k,v,l in b:
        if k in('country_event','province_event') and isinstance(v,N):
            i=get(v,'id'); EV[i]=dict(kind='event',id=i,file='events/'+f,line=l,to=get(v,'is_triggered_only')=='yes',elec=get(v,'election')=='yes',cond=[get(v,'trigger') or N()],eff=[x for kk,x,_ in v if kk in('option','immediate') and isinstance(x,N)])
DEC={}
for f,b in files('decisions'):
    for k0,v0,l0 in b:
        if isinstance(v0,N):
            for k,v,l in v0:
                if isinstance(v,N): DEC[k]=dict(kind='decision',id=k,file='decisions/'+f,line=l,to=False,elec=False,cond=[get(v,'potential') or N(),get(v,'allow') or N()],eff=[get(v,'effect') or N()])
for f in('on_actions.txt','cb_types.txt','rebel_types.txt','issues.txt','crime.txt','triggered_modifiers.txt','national_focus.txt','pop_types.txt'):
    always.append(parse(text(P('common',f))))
for d in('inventions','technologies'):
    for f,b in files(d): always.append(b)
reachF=set(flags_hist);live=set(owners);corable=set(cores);called=set()
def eff(b,rel=None):
    ch=False
    def go(b,scope):
        for k,v,l in b:
            if k is None: 
                continue
            if k=='set_country_flag': reachF.add(('c',v))
            elif k=='set_global_flag': reachF.add(('g',v))
            elif k in('add_country_modifier','add_province_modifier'): reachF.add(('m' if 'country' in k else 'pm',v if isinstance(v,str) else get(v,'name')))
            elif k in('country_event','province_event'): called.add(v if isinstance(v,str) else get(v,'id'))
            elif k in('change_tag','change_tag_no_core_switch') and v in T: live.add(v)
            elif k in('release','release_vassal','create_vassal') and v in T: live.add(v)
            elif k=='secede_province' and v in T: live.add(v)
            elif k=='add_core' and v in T: corable.add(v); 
            elif k=='add_core': corable.add('*'+str(v))
            elif k.isdigit() and isinstance(v,str): called.add(v)
            elif isinstance(v,str) and v.isdigit() and scope=='on': called.add(v)
            if isinstance(v,N): go(v,'on' if k.startswith('on_') else k)
    go(b,None)
for b in always: eff(b)
AL=lambda t: t in live or t in corable
def poss(b,mode,why):
    res=[]
    for k,v,l in b:
        ok=True
        if k=='NOT' or k is None: ok=True
        elif k in('OR',): ok=poss(v,'or',why) if isinstance(v,N) else True
        elif k=='has_country_flag': ok=('c',v) in reachF
        elif k=='has_global_flag': ok=('g',v) in reachF
        elif k=='has_country_modifier' : ok=('m',v) in reachF or v in TM
        elif k in('tag','exists') and v in T: ok=AL(v)
        elif isinstance(v,N):
            if k in T and not AL(k) : ok=False if not all(kk in('NOT',) or (kk=='exists' and vv=='no') for kk,vv,_ in v) else True; v0=k
            if ok: ok=poss(v,'and',why)
            elif True: why.append(f'{k} never exists')
        if not ok and not isinstance(v,N): why.append(f'{k}={v}')
        res.append(ok)
    if mode=='or': return any(res) or not res
    return all(res)
TM=set()
for f in('triggered_modifiers.txt','static_modifiers.txt'):
    for k,v,l in parse(text(P('common',f))): TM.add(k)
done=set();items=list(EV.values())+list(DEC.values())
while True:
    n=len(done)
    for x in items:
        key=(x['kind'],x['id'])
        if key in done: continue
        if x['to'] and not x['elec'] and x['id'] not in called: continue
        if all(poss(c,'and',[]) for c in x['cond']):
            done.add(key)
            for e in x['eff']: eff(e)
    if len(done)==n: break
dead=[]
for x in items:
    if (x['kind'],x['id']) in done: continue
    w=[]
    if x['to'] and x['id'] not in called: w.append('never called')
    for c in x['cond']: poss(c,'and',w)
    dead.append((x['file'],x['line'],x['id'],list(dict.fromkeys(w))[:5]))
if __name__=='__main__':
    print(len(items),'items',len(dead),'dead')
    byf=collections.defaultdict(list)
    for f,l,i,w in dead: byf[f].append((l,i,w))
    json.dump(byf,open('dead.json','w'),indent=1)
    for f,v in sorted(byf.items()): print(f,len(v),' ; '.join(f"{i}<{', '.join(w)[:95]}>" for l,i,w in v[:7]),'...' if len(v)>7 else '')
    never=[t for t in tags if not AL(t)]; print('tags that can never exist',len(never),never)
