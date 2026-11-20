import re,json,csv,itertools
from collections import Counter
raw={
'raghini':"1Y 2Y 3Y 4Y 5Y 6Y 7Y 8Y 9Y 10Y 11Y 12N 13Y 14Y 15N 16Y 17Y 18Y 19Y 20Y 21Y 22Y 23Y 24Y 25Y 26Y 27Y 28Y 29Y 30Y 31Y 32Y 33Y 34Y 35Y 36Y 37N",
'vinod':"1Y 2Y 3Y 4Y 5Y 6Y 7Y 8Y 9Y 10Y 11Y 12N 13Y 14Y 15Y 16Y 17Y 18Y 19Y 20Y 21Y 22Y 23Y 24Y 25Y 26Y 27Y 28Y 29Y 30Y 31Y 32Y 33Y 34Y 35Y 36Y 37Y",
'naveen':"1Y 2Y 3Y 4Y 5Y 6Y 7Y 8Y 9Y 10Y 11Y 12N 13Y 14Y 15Y 16Y 17Y 18Y 19Y 20Y 21Y 22Y 23Y 24Y 25Y 26Y 27Y 28Y 29Y 30Y 31Y 32Y 33Y 34Y 35Y 36Y 37?",
'harsha':"1Y 2N 3Y 4Y 5Y 6Y 7Y 8Y 9Y 10? 11Y 12N 13Y 14Y 15Y 16Y 17Y 18Y 19Y 20Y 21N 22Y 23Y 24Y 25Y 26Y 27Y 28Y 29Y 30Y 31Y 32N 33Y 34Y 35Y 36Y 37Y"}
codes={k:{int(a):b for a,b in re.findall(r'(\d+)([YN?])',v)} for k,v in raw.items()}
for k,v in codes.items(): assert len(v)==37,k
def fleiss(names,cats):
    n=len(names);N=37
    cnt=[Counter(codes[k][i] for k in names) for i in range(1,38)]
    P=[(sum(c[x]**2 for x in cats)-n)/(n*(n-1)) for c in cnt]
    Pbar=sum(P)/N
    pj=[sum(c[x] for c in cnt)/(N*n) for x in cats]
    Pe=sum(p*p for p in pj)
    kappa=(Pbar-Pe)/(1-Pe) if Pe<1 else float('nan')
    # Gwet AC1 (multi-rater, Gwet 2008 form)
    q=len(cats)
    pi=pj
    Pe_g=sum(p*(1-p) for p in pi)/(q-1)
    ac1=(Pbar-Pe_g)/(1-Pe_g)
    return round(Pbar,3),round(kappa,3),round(ac1,3)
tm=['raghini','naveen','harsha']
print('teammates all 3 cats (Y,N,?)  rawagree,kappa,AC1',fleiss(tm,'YN?'))
# pairwise raw agreement
for a,b in itertools.combinations(['raghini','naveen','harsha','vinod'],2):
    ag=sum(codes[a][i]==codes[b][i] for i in range(1,38))
    print(a,b,ag,'/37')
print('all 4 incl vinod',fleiss(['raghini','naveen','harsha','vinod'],'YN?'))
# majority (teammates) ties->?
maj={}
for i in range(1,38):
    c=Counter(codes[k][i] for k in tm).most_common()
    maj[i]= c[0][0] if len(c)==1 or c[0][1]>c[1][1] else '?'
print('teammate majority',Counter(maj.values()))
print('non-Y items teammates:',{i:[codes[k][i] for k in tm] for i in range(1,38) if any(codes[k][i]!='Y' for k in tm)})
print('vinod N/?',[i for i in range(1,38) if codes['vinod'][i]!='Y'])
print('majority N items',[i for i in maj if maj[i]=='N'],'tie ?',[i for i in maj if maj[i]=='?'])
# round1 vs round2 vinod
r1={1:None}
mp={int(k):v for k,v in json.load(open('results/main/refusals_form_numbered.json')).items()}
rows=list(csv.DictReader(open('results/main/refusals.csv',encoding='utf-8')))
byid={r['assumption_id']:r for r in rows}
chg=[i for i in range(1,38) if byid[mp[i]]['coderA_user']!=codes['vinod'][i]]
print('vinod round1 vs round2 changed',len(chg),chg)
# write csv
out=list(csv.DictReader(open('results/main/refusals.csv',encoding='utf-8')))
fn=list(out[0].keys())+['r2_raghini','r2_naveen','r2_harsha','r2_vinod_not_blind','r2_teammate_majority']
for r in out:
    n=next((k for k,v in mp.items() if v==r['assumption_id']),None)
    for k,col in (('raghini','r2_raghini'),('naveen','r2_naveen'),('harsha','r2_harsha'),('vinod','r2_vinod_not_blind')):
        r[col]=codes[k][n] if n else 'n/a-after-repair'
    r['r2_teammate_majority']=maj[n] if n else 'n/a-after-repair'
with open('results/main/refusals.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=fn);w.writeheader();w.writerows(out)
