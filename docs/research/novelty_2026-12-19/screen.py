"""Reproducible metadata triage, not a full-text classifier or proof of absence."""
from search import CACHE, cached, csv, json, norm, parse, plain, re, tsv
from collections import Counter, defaultdict

# A match is a screening flag. It does not imply the work implements a feature.
PATTERNS = {
    'ADR': r'\barchitectur(?:e|al) (?:decision|design decision|assumption|hypothes|drift|erosion|conformance)|\bdesign time assumptions?|\badr[s]?\b.{0,35}\barchitect|\barchhypo',
    'Monitor':r'\bmonitor\w*|\brun ?time\b|\btelemetr\w*|\bobservability|\bprometheus\b|\bpromql\b|\bslo[s]?\b|\balert(?:s|ing)?\b',
    'Missing':r'\b(?:missing|uncertain|uncertainty|incomplet\w*|partial|observation gap|gaps?|unknown|unobserved|abstain\w*|absence|imperfect|unavailable|lossy|out of order|loss of data|event loss|absent|lost events?|unreliable)\b',
    'Target':r'\b(?:selective|minimum|minimal\w*|fewest|recover\w*|retriev\w*|query cost|reconstruct\w*|probing|backfill\w*|retrospective sampling|retroactive sampling|certificate\w*|adaptive sampling|on demand|sensor selection|data acquisition|cost of observation\w*|targeted|optimal\w*)\b',
    'Threshold':r'\b(?:persistence|temporal logic|consecutive|breach\w*|violation\w*|condition\w*|threshold\w*|verdict\w*|service level|sl[oa]s?|alarm\w*|alert\w*)\b',
    'Cost':r'\b(?:queries|read requests|bytes|overhead|query cost|access cost|communication cost|retrieval cost|budget\w*|number of (?:probes|observations|queries|requests)|traffic cost|observation cost|bandwidth|storage cost|sampling cost)\b',
}
def doi(url):
    return re.sub(r'^https?://(?:dx\.)?doi\.org/', '', url.lower()) if re.match(r'^https?://(?:dx\.)?doi\.org/',url,re.I) else ''
def screen():
    with open("queries.tsv",encoding="utf-8-sig") as f:
        log=list(csv.DictReader(f,delimiter="\t"))
    sorter={}
    raw=[]
    def root(x):
        if sorter[x]!=x:sorter[x]=root(sorter[x])
        return sorter[x]
    def union(k1,k2):
        sorter.setdefault(k1,k1)
        sorter.setdefault(k2,k2)
        a,b=root(k1),root(k2)
        if a!=b:sorter[b]=a
    for run in log:
        if run['mode']=='seed' or run['status']!='ok':continue
        src=run['source']
        typ={'Google Patents':'Patent','GitHub':'Repository'}.get(src,'Scholarly')
        for pos,(t,year,url,a) in enumerate(parse(src,json.loads(cached(run['url']).read_bytes())),1):
            t=plain(t)
            if not t or not url:continue
            key=doi(url) or url.lower()
            titlekey='title:'+norm(t) if typ=='Scholarly' and len(norm(t))>=18 else key
            union(key,titlekey)
            raw.append((key,src,typ,t,year,url,plain(a),run['id'],pos))
    groups=defaultdict(list)
    for row in raw:groups[root(row[0])].append(row)
    output=[]
    detail={}
    matches=[]
    for index,group in enumerate(groups.values(),1):
        key,src,typ,t,year,url,ab,_,_=max(group,key=lambda x:(bool(doi(x[5])),len(x[6])))
        s=' '.join(set(x[3]+' '+x[6] for x in group))
        text=re.sub(r'[^a-z0-9]+',' ',s.lower())
        flags={name for name,pat in PATTERNS.items() if re.search(pat,text)}
        hit='ADR Monitor Missing Target'.split()
        priority=('A' if set(hit)<=flags else
                  'B' if (set(['ADR','Monitor'])<=flags and ('Missing' in flags or 'Target' in flags)) or
                      set('Monitor Missing Target Threshold'.split())<=flags else
                  'C' if set(['ADR','Monitor'])<=flags or set('Monitor Missing Target'.split())<=flags else 'D')
        rid="R%04d"%index
        output.append(dict(id=rid,screen=priority,kind=typ,title=t,year=year,url=url,
                           metadata_text='yes' if any(x[6] for x in group) else 'title only',
                           signals=' '.join(k for k in PATTERNS if k in flags),
                           queries=' '.join(sorted(set(x[7] for x in group))),
                           hits=len(group)))
        detail[rid]=max((x[6] for x in group),key=len)
        for x in group:
            matches.append(dict(record=rid,query=x[7],rank=x[8],source=x[1],url=x[5],title=x[3],year=x[4]))
    tsv('records.tsv',sorted(output,key=lambda x:(x["screen"],x["id"])))
    tsv('hits.tsv',matches)
    (CACHE/'metadata_text.json').write_text(json.dumps(detail),encoding="utf8")
    print('hits',len(matches),'records',len(output),'by type',Counter(x['kind'] for x in output))
    print('screen',Counter(x['screen'] for x in output),'text available',Counter(x['metadata_text'] for x in output))
    print('source hits',Counter(x['source'] for x in matches))
if __name__=='__main__':screen()
