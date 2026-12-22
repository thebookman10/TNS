import collections,os,re,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from tns_lib import *
R=collections.OrderedDict()
def add(c,s): R.setdefault(c,[]).append(s)
EV={};calls=collections.defaultdict(set)
src=[]
for d in('events','decisions','common','inventions'):
    for f,b in files(d): src.append((d+'/'+f,b))
for d in('history/countries','history/provinces'):
    pass
for f,b in src:
    if f.startswith('events/'):
        for k,v,l in b:
            if k in('country_event','province_event') and isinstance(v,N): 
                i=get(v,'id'); EV[i]=(k,v,f,l)
            else: add('stray top-level in events',f'{f}:{l} {k} {v if isinstance(v,str) else ""}')
EK={'id','title','desc','picture','trigger','mean_time_to_happen','option','immediate','is_triggered_only','fire_only_once','major','news','news_title','news_desc_long','news_desc_medium','news_desc_short','allow_multiple_instances','election','issue_group','check_variable'}
for i,(k,v,f,l) in EV.items():
    trig=get(v,'trigger');to=get(v,'is_triggered_only')=='yes';m=get(v,'mean_time_to_happen')
    c=collections.Counter(kk for kk,_,_ in v)
    for kk,_,ll in v:
        if kk not in EK: add('unknown key inside event',f'{f}:{ll} {i} {kk}')
    for kk in('trigger','mean_time_to_happen','immediate','title','desc','id'):
        if c[kk]>1: add('duplicate block in event',f'{f}:{l} {i} {kk} x{c[kk]}')
    if c['option']==0: add('event without option',f'{f}:{l} {i}')
    if not to and trig is None: add('polled event with no trigger',f'{f}:{l} {i}')
    if not to and m is None: add('polled event with no MTTH',f'{f}:{l} {i}')
    if to and m is not None: add('triggered-only with MTTH',f'{f}:{l} {i}')
def selfcalls():
    for f,b in src:
        for k,v,l,p in walk(b):
            if k in('country_event','province_event'):
                if isinstance(v,str): calls[v].add((f,l,k))
                elif p or not f.startswith('events/'):
                    calls[get(v,'id')].add((f,l,k))
            if p and p[0] and p[0].startswith('on_') and k and k.isdigit(): pass
        if f=='common/on_actions.txt':
            for k,v,l,p in walk(b):
                if isinstance(v,str) and v.isdigit(): calls[v].add((f,l,None))
selfcalls()
for i,(k,v,f,l) in EV.items():
    if get(v,'is_triggered_only')=='yes' and i not in calls and get(v,'election')!='yes': add('triggered-only event never called',f'{f}:{l} {i}')
for i,cs in calls.items():
    if i not in EV: add('call to undefined event',f'{i} {sorted(cs,key=str)[:2]}')
    else:
        for f,l,k in cs:
            if k and k!=EV[i][0]: add('called as wrong type',f'{f}:{l} {i} called {k}, is {EV[i][0]}')
# decisions
TR=lambda b:[(k,v,l,p) for k,v,l,p in walk(b)]
for f,b in src:
    if not f.startswith('decisions/'): continue
    for k0,v0,l0 in b:
        if k0!='political_decisions': add('stray top-level in decisions',f'{f}:{l0} {k0}'); continue
        for k,v,l in v0:
            if not isinstance(v,N): add('stray in political_decisions',f'{f}:{l} {k} {v}'); continue
            c=collections.Counter(kk for kk,_,_ in v)
            for kk in c:
                if kk not in('potential','allow','effect','ai_will_do','picture','news','news_title','news_desc_long','news_desc_medium','news_desc_short','alert'): add('unknown key in decision',f'{f}:{l} {k}: {kk}')
                elif c[kk]>1: add('duplicate block in decision',f'{f}:{l} {k}: {kk} x{c[kk]}')
            eff=get(v,'effect') or N();pot=get(v,'potential') or N();al=get(v,'allow') or N()
            if not eff: add('decision with empty effect',f'{f}:{l} {k}')
            cond=TR(pot)+TR(al)
            vals={(kk,vv) for kk,vv,_,_ in cond if isinstance(vv,str)}
            keys={kk for kk,_,_,_ in cond}
            ok=False
            M={'set_country_flag':'has_country_flag','clr_country_flag':'has_country_flag','set_global_flag':'has_global_flag','clr_global_flag':'has_global_flag','remove_country_modifier':'has_country_modifier','civilized':'civilized','capital':'capital','tech_school':'tech_school','nationalvalue':'nationalvalue','primary_culture':'primary_culture','religion':'religion'}
            for kk,vv,ll,p in TR(eff):
                if kk in('change_tag','government','secede_province','inherit','release','release_vassal','annex_to','create_vassal','war','end_war','war_exhaustion','ruling_party_ideology','country_event','change_tag_no_core_switch','end_military_access','military_access','leave_alliance','create_alliance'): ok=ok or kk in('change_tag','change_tag_no_core_switch','government','inherit','annex_to','release','release_vassal','secede_province','create_vassal','war')
                if kk in M and (M[kk],vv) in vals: ok=True
                if kk in M and kk in('civilized','capital','tech_school','nationalvalue','religion','primary_culture') and kk in keys: ok=True
                if kk=='add_country_modifier' and isinstance(vv,N) and ('has_country_modifier',get(vv,'name')) in vals: ok=True
                if kk=='country_event':
                    e=EV.get(vv if isinstance(vv,str) else get(vv,'id'))
                    if e:
                        for k3,v3,_,_ in walk(e[1]):
                            if k3 in M and (M[k3],v3) in vals: ok=True
                            if k3=='add_country_modifier' and isinstance(v3,N) and ('has_country_modifier',get(v3,'name')) in vals: ok=True
                            if k3 in('change_tag','secede_province'): ok=True
                if kk in('add_core','remove_core') and('is_core' in keys): ok=True
                if kk in('add_province_modifier','remove_province_modifier') and 'has_province_modifier' in keys: ok=True
                if kk in('political_reform','social_reform','economic_reform','military_reform') or (kk in keys and kk and kk.endswith(('_reform','policy'))): ok=True
                if kk in ('change_region_name','change_province_name') : ok=ok
                if kk=='activate_technology' and vv in keys: ok=True
                if kk in('change_variable','set_variable') and 'check_variable' in keys: ok=True
            if not ok: add('decision may be repeatable',f'{f}:{l} {k}  effects={sorted({kk for kk,_,_ in eff if kk})[:9]}')
            for kk,vv in vals:
                if kk=='badboy':
                    try:
                        if float(vv)>1.5: add('badboy not a fraction',f'{f}:{l} {k} badboy={vv}')
                    except: pass
for i,(k,v,f,l) in EV.items():
    t=get(v,'trigger') or N()
    for kk,vv,ll,p in walk(t):
        if kk=='badboy' and isinstance(vv,str):
            try:
                if float(vv)>1.5: add('badboy not a fraction',f'{f}:{ll} {i} badboy={vv}')
            except: pass
# generic trigger oddities
TB={'trigger','potential','allow','limit','OR','NOT','AND'}
SINGLE={'tag','year','capital','government','war','ai','civilized','exists','continent','is_vassal','primary_culture','month'}
def chk(b,f,mode):
    seen=collections.defaultdict(set)
    ys=[];ny=[]
    for k,v,l in b:
        if k is None: add('bare word in trigger',f'{f}:{l} {v if isinstance(v,str) else "{}"}'); continue
        if isinstance(v,N):
            if len(v)==0 and k in('OR','AND','NOT'): add('empty logic block',f'{f}:{l} {k}')
            if k=='NOT' and mode=='and':
                for kk,vv,ll in v:
                    if isinstance(vv,str) and vv in seen[kk]: add('contradiction (X and NOT X)',f'{f}:{ll} {kk}={vv}')
                    if kk=='year' and isinstance(vv,str): ny.append((int(vv),ll))
            chk(v,f,{'OR':'or','NOT':'or'}.get(k,'and'))
        else:
            if mode=='and':
                if k=='year' and v.isdigit(): ys.append((int(v),l))
                if k in SINGLE-{'exists','year','month'} and seen[k] and v not in seen[k]: add('two values ANDed (never true)',f'{f}:{l} {k}={v} & {sorted(seen[k])}')
            if mode=='or' and k in('war','ai','civilized') and seen[k] and v not in seen[k]: add('always-true OR',f'{f}:{l} {k}')
            seen[k].add(v)
    if mode=='and':
        for k,v,l in b:
            if k=='NOT' and isinstance(v,N):
                for kk,vv,ll in v:
                    if isinstance(vv,str) and vv in seen.get(kk,()) and kk!='year': add('contradiction (X and NOT X)',f'{f}:{ll} {kk}={vv}')
        for y,l in ys:
            for z,l2 in ny:
                if z<=y: add('impossible year window',f'{f}:{l} year={y} NOT year={z}')
for f,b in src:
    for k,v,l,p in walk(b):
        if isinstance(v,N) and k in('trigger','potential','allow','limit','can_use','is_valid','allowed_states','allowed_countries','allowed_substate_regions','allowed_states_in_crisis'): chk(v,f,'and')
for k in list(R): R[k]=list(dict.fromkeys(R[k]))
import json; json.dump(R,open(sys.argv[1],'w'),indent=1)
for k,v in R.items(): print(len(v),k)
