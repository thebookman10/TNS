import sys,collections,os,re,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from tns_lib import *
from tns_reach import prov,tags,T,cores,owners
R=collections.OrderedDict()
def add(c,s): R.setdefault(c,[]).append(s)
cult={}
for k,v,l in parse(text(P('common/cultures.txt'))):
    if isinstance(v,N):
        for kk,vv,ll in v:
            if isinstance(vv,N) and kk not in('leader',): cult[kk]=k
rel=set()
for k,v,l in parse(text(P('common/religion.txt'))):
    if isinstance(v,N): rel|={kk for kk,vv,_ in v if isinstance(vv,N)}
goods=set()
for k,v,l in parse(text(P('common/goods.txt'))):
    if isinstance(v,N): goods|={kk for kk,vv,_ in v if isinstance(vv,N)}
defn={}
for line in text(P('map/definition.csv')).split('\n')[1:]:
    p=line.split(';')
    if p[0].isdigit(): defn[int(p[0])]=p[4].strip() if len(p)>4 else ''
sea=set()
dm=parse(text(P('map/default.map')))
sea={int(v) for k,v,l in (get(dm,'sea_starts') or [])}
maxp=int(get(dm,'max_provinces'))
reg=collections.defaultdict(list)
for k,v,l in parse(text(P('map/region.txt'))):
    for kk,vv,ll in v: reg[int(vv)].append(k)
land=[i for i in defn if i not in sea and 0<i<maxp]
for i in land:
    if i not in prov: add('land province without history file',f'{i} {defn[i]}')
    if not reg.get(i): add('land province in no region',f'{i} {defn[i]}')
    elif len(reg[i])>1: add('province in 2 regions',f'{i} {reg[i]}')
for i in sea:
    if i in prov: add('sea province with history',str(i))
for i in prov:
    if i not in defn: add('history for undefined province',str(i))
pops=collections.defaultdict(list)
for f,b in files('history/pops/1836.1.1'):
    for k,v,l in b:
        if k and k.isdigit():
            for pt,x,ll in v:
                if isinstance(x,N): pops[int(k)].append((pt,get(x,'culture'),get(x,'religion'),int(float(get(x,'size') or 0)),f,ll))
        else: add('bad pop block',f'{f}:{l} {k}')
own2={}
for i,(o,b,f) in prov.items():
    ks=collections.Counter(k for k,_,_ in b)
    for x in('owner','controller','trade_goods','life_rating'):
        if ks[x]>1: add('duplicate line in province history',f'{i} {defn.get(i)} {x} x{ks[x]}')
    if o:
        if o not in T: add('owner tag unknown',f'{i} {o}')
        c=get(b,'controller')
        if c!=o: add('controller differs from owner',f'{i} {defn.get(i)} {o}/{c}')
        if not pops.get(i): add('owned province without pops',f'{i} {defn.get(i)} {o}')
        elif sum(p[3] for p in pops[i])<100: add('owned province nearly empty',f'{i} {defn.get(i)} {o} {sum(p[3] for p in pops[i])}')
    g=get(b,'trade_goods')
    if g not in goods: add('no/unknown trade good',f'{i} {defn.get(i)} {o} {g}')
    if not get(b,'life_rating'): add('no life rating',f'{i} {defn.get(i)}')
    if o and not any(k=='add_core' for k,_,_ in b): add('owned province with no cores',f'{i} {defn.get(i)} {o}')
for i in pops:
    if i not in prov: add('pops in province without history',str(i))
    for pt,c,r,s,f,l in pops[i]:
        if c not in cult: add('pop culture unknown',f'{f}:{l} {c}')
        if r not in rel: add('pop religion unknown',f'{f}:{l} {r}')
        if s<=0: add('pop size 0',f'{f}:{l}')
# countries
cfile=dict((k,v) for k,v,l in parse(text(P('common/countries.txt'))) if isinstance(v,str))
hist={}
for f in sorted(os.listdir(P('history/countries'))):
    if re.match('[A-Z0-9]{3}',f) and os.path.getsize(P('history/countries',f)): hist[f[:3]]=(f,parse(text(P('history/countries',f))))
bycult=collections.defaultdict(collections.Counter)
for i in pops:
    if i in prov and prov[i][0]:
        for p in pops[i]: bycult[prov[i][0]][p[1]]+=p[3]
def dt(s): 
    try: return tuple(int(x) for x in s.split('.'))
    except: return None
schools={k for k,v,l in get(parse(text(P('common/technology.txt'))),'schools') or []}
gov={k for k,v,l in parse(text(P('common/governments.txt')))}
nv={k for k,v,l in parse(text(P('common/nationalvalues.txt')))}
ideo=set()
for k,v,l in parse(text(P('common/ideologies.txt'))):
    if isinstance(v,N): ideo|={kk for kk,vv,_ in v if isinstance(vv,N)}
issue=collections.defaultdict(set)
for g,v,l in parse(text(P('common/issues.txt'))):
    if isinstance(v,N):
        for kk,vv,_ in v:
            if isinstance(vv,N): issue[kk]={a for a,b2,_ in vv if isinstance(b2,N)}
for t in owners:
    if t not in hist: add('country at start without history',t); continue
    f,b=hist[t]
    cap=get(b,'capital')
    if not cap: add('no capital',t)
    elif prov.get(int(cap),(None,))[0]!=t: add('capital not owned',f'{t} {cap} {defn.get(int(cap))} owner {prov.get(int(cap),(None,))[0]}')
    pc=get(b,'primary_culture')
    if pc not in cult: add('primary culture unknown',f'{t} {pc}')
    tot=sum(bycult[t].values()) or 1
    acc={v for k,v,l in b if k=='culture'}
    share=(bycult[t][pc]+sum(bycult[t][a] for a in acc))/tot
    if bycult[t][pc]==0: add('no pops of primary culture',f'{t} {pc} accepted={sorted(acc)} top={bycult[t].most_common(2)}')
    for a in acc:
        if a not in cult: add('accepted culture unknown',f'{t} {a}')
    if get(b,'religion') not in rel: add('state religion unknown',f"{t} {get(b,'religion')}")
    if get(b,'government') not in gov: add('government unknown',f"{t} {get(b,'government')}")
    if get(b,'nationalvalue') not in nv: add('national value unknown/missing',f"{t} {get(b,'nationalvalue')}")
    if get(b,'schools') not in schools: add('tech school unknown/missing',f"{t} {get(b,'schools')}")
    uh=get(b,'upper_house')
    if uh:
        s=sum(float(v) for k,v,l in uh)
        if abs(s-100)>0.5: add('upper house does not sum to 100',f'{t} {s}')
    else: add('no upper house',t)
    for x in('slavery','upper_house_composition','vote_franschise','public_meetings','press_rights','trade_unions','voting_system','political_parties'):
        if get(b,x) is None: add('missing reform line',f'{t} {x}')
        elif x in issue and get(b,x) not in issue[x]: add('unknown reform value',f'{t} {x}={get(b,x)}')
    rp=get(b,'ruling_party')
    cb=None
    if t in cfile:
        cp=P('common',cfile[t])
        if not os.path.exists(cp):
            d=os.path.dirname(cp); m=[x for x in os.listdir(d) if x.lower()==os.path.basename(cp).lower()]
            cp=os.path.join(d,m[0]) if m else None
        if cp: cb=parse(text(cp))
        else: add('country file missing',t)
    if cb:
        ps=[v for k,v,l in cb if k=='party']
        names={get(p,'name'):p for p in ps}
        for n,c in collections.Counter(get(p,'name') for p in ps).items():
            if c>1: add('duplicate party name',f'{t} {n}')
        if rp not in names: add('ruling party not defined',f'{t} {rp}')
        else:
            sd,ed=dt(get(names[rp],'start_date')),dt(get(names[rp],'end_date'))
            if sd and sd>(1836,1,1) or ed and ed<(1836,1,1): add('ruling party not active in 1836',f'{t} {rp} {sd}-{ed}')
        act=[p for p in ps if (dt(get(p,'start_date')) or (0,))<=(1836,1,1)<(dt(get(p,'end_date')) or (9999,))]
        late=[p for p in ps if (dt(get(p,'end_date')) or (9999,))>=(1935,12,31)]
        if not act: add('no party active in 1836',t)
        gaps=set()
        for y in range(1836,1936):
            if not any((dt(get(p,'start_date')) or (0,))<=(y,1,1)<(dt(get(p,'end_date')) or (9999,)) for p in ps): gaps.add(y)
        if gaps: add('years with no active party',f'{t} {min(gaps)}-{max(gaps)}')
        for p in ps:
            if get(p,'ideology') not in ideo: add('party ideology unknown',f"{t} {get(p,'name')} {get(p,'ideology')}")
            for x in('economic_policy','trade_policy','religious_policy','citizenship_policy','war_policy'):
                if get(p,x) not in issue[x]: add('party policy missing/unknown',f"{t} {get(p,'name')} {x}={get(p,x)}")
    oob=get(b,'oob')
    if not oob: add('no OOB',f'{t} ({owners[t]} provs)')
    else:
        op=P('history/units',oob)
        if not os.path.exists(op):
            m=[x for x in os.listdir(P('history/units')) if x.lower()==oob.lower()]
            if not m: add('OOB file missing in TNS',f'{t} {oob}'); continue
            op=P('history/units',m[0])
        ob=parse(text(op)); n=0
        for k,v,l in ob:
            if k in('army','navy'):
                for kk,vv,ll in v:
                    if kk in('regiment',):
                        n+=1; h=get(vv,'home')
                        if h and h.isdigit():
                            if prov.get(int(h),(None,))[0]!=t: add('regiment home not owned',f'{t} {h} {defn.get(int(h))} ({prov.get(int(h),(None,))[0]})')
                            elif k=='army':
                                pt={'irregular','infantry'} 
                                if not any(p[0]=='soldiers' for p in pops[int(h)]): add('regiment home has no soldiers',f'{t} {h} {defn.get(int(h))}')
                loc=get(v,'location')
                if loc and loc.isdigit() and int(loc) not in sea and prov.get(int(loc),(None,))[0]!=t: add('unit starts on foreign land',f'{t} {k} {loc} {defn.get(int(loc))} ({prov.get(int(loc),(None,))[0]})')
        if n==0: add('OOB with no regiments',f'{t} ({owners[t]} provs, {tot} pops)')
for t in hist:
    if t not in T: add('history for unknown tag',hist[t][0])
# diplomacy
for f,b in files('history/diplomacy'):
    for k,v,l in b:
        if not isinstance(v,N): continue
        a,c=get(v,'first'),get(v,'second')
        for x in(a,c):
            if x not in T: add('diplomacy unknown tag',f'{f}:{l} {x}')
            elif x not in owners and (dt(get(v,'start_date')) or (0,))<=(1836,1,1)<(dt(get(v,'end_date')) or (9999,)): add('diplomacy with country that does not exist',f'{f}:{l} {k} {a}-{c}')
        if a==c: add('diplomacy with self',f'{f}:{l} {a}')
if __name__=='__main__':
    json.dump(R,open('start.json','w'),indent=1)
    print(len(owners),'countries at start',len(land),'land provs')
    for k,v in R.items():
        v=list(dict.fromkeys(v)); print(f'## {k}: {len(v)} |',' ; '.join(v[:14])[:900])
