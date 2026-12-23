"""Standalone public metadata audit. Python 3.11+, no account or keys required.
Run from a fresh directory. --collect uses the network. --screen is offline.
Raw responses with abstracts stay in a local temporary cache, not in the exports.
"""
import argparse
import csv
import hashlib
import html
import json
import re
import tempfile
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

CACHE = Path(tempfile.gettempdir()) / "DriftWatch-prior-art-20261219"
CACHE.mkdir(exist_ok=True)
OA = "https://api.openalex.org/works"
FIELDS = "id,title,publication_year,doi,primary_location,abstract_inverted_index,cited_by_count"
QUERIES = {
"OpenAlex": [
'"architectural decision" AND ("runtime monitoring" OR "runtime verification" OR "runtime evidence")',
'("architecture decision records" OR "architectural decision records") AND (validation OR monitoring OR conformance OR violation)',
'"architectural assumptions" AND (validity OR validation OR monitoring OR managing)',
'("architectural hypotheses" OR "architectural hypothesis") AND (software OR engineering)',
'("runtime verification" OR "runtime monitoring") AND ("incomplete traces" OR "missing events" OR "partial information")',
'("runtime verification" OR "temporal logic") AND ("partial observability" OR "missing observations" OR "gaps") AND monitoring',
'("runtime verification" OR "temporal logic") AND ("optimal proofs" OR "minimal explanations" OR "minimal witnesses" OR "selective monitoring")',
'("monitoring" OR "verification") AND ("minimal observations" OR "minimum observations" OR "minimum number of observations") AND (temporal OR verification)',
'("monitoring" AND "partial results") AND (telemetry OR distributed OR "time series")',
'"service level" AND (monitorability OR "missing metrics" OR "incomplete monitoring" OR "missing telemetry")',
'("telemetry" OR "observability") AND ("retroactive sampling" OR "retrospective sampling" OR "on-demand retrieval" OR "selective retrieval")',
'"PromQL" AND (verification OR translation OR testing OR correctness OR "natural language")',
'("design-time assumptions" OR "architectural assumptions") AND (runtime OR "run-time" OR monitoring)',
'("monitoring" AND "metric temporal logic") AND (explanations OR "incomplete information" OR uncertainty)',
'("data acquisition" OR "query cost") AND ("incomplete data" OR "missing values") AND (adaptive OR optimal OR minimum)',
'"stochastic boolean function evaluation" OR "stochastic function certification"',
'"consecutive-k-out-of-n" AND (inspection OR diagnosis OR testing OR certification)',
'("telemetry" OR "time series") AND "missing data" AND (observability OR "cloud monitoring" OR "service level objectives")',
'"architectural decisions" AND ("monitoring rules" OR "monitoring data" OR "runtime data" OR "runtime metrics")',
'("runtime verification" OR "monitoring temporal") AND ("minimum cost" OR "minimal cost" OR "selective monitoring" OR "cost-aware")',
'("architecture decision records" OR "architectural decision records") AND (telemetry OR "runtime monitoring" OR Prometheus OR "missing data" OR "time series")',
'("architectural assumptions" OR "architectural decisions") AND ("missing telemetry" OR "incomplete traces" OR "evidence recovery" OR "partial telemetry")',
'("temporal logic" OR "runtime verification") AND ("active sensing" OR "active monitoring" OR "querying sensors" OR "observation costs")',
'("architectural drift" OR "architecture erosion") AND ("runtime" OR "monitoring")',
'("formalization" OR "formalisation") AND "distinguishing traces" AND requirements',
'("time series" OR "metrics") AND ("data backfill" OR "metric backfill" OR "backfilling") AND (monitoring OR alerts)',
'("runtime verification" OR "runtime monitoring") AND ("lossy" OR "uncertain traces" OR "sparse observations" OR "event loss")',
'("assumptions" OR "architectural decisions") AND "software architecture" AND ("continuous experimentation" OR "hypothesis engineering" OR "continuous validation")',
],
"Crossref": [
"architecture decision records assumption monitoring verification",
"architectural assumptions validation management software architecture",
"architectural decision violation runtime monitoring service based systems",
"runtime verification incomplete traces partial information event gaps",
"optimal selective monitoring temporal logic minimum observations",
"monitoring temporal logic explanations proof minimal traces",
"retrospective sampling telemetry on demand distributed tracing",
"service level agreement monitorability missing data",
"stochastic boolean function evaluation optimal testing certificates",
"architectural hypothesis engineering software architecture uncertainty",
"runtime monitoring gaps incomplete telemetry out of order streams",
"prometheus query monitoring alert rules testing PromQL validation",
"activating runtime monitors minimum cost sensors partial observation",
"software architecture decision records checking conformance drift",
"selective data acquisition incomplete information query answers missing values",
"architectural decision runtime feedback traceability monitoring rules",
],
"DataCite": [
'titles.title:"architectural assumptions"','titles.title:"architectural decision records"',
'titles.title:"architecture decision records"','titles.title:"runtime verification" AND (gaps OR "partial information" OR "incomplete traces")',
'titles.title:PromQL','titles.title:"selective monitoring"','titles.title:"architectural decisions" AND (runtime OR monitoring OR violation)',
'titles.title:"runtime verification" AND (uncertainty OR observation OR "missing events")',
],
"Google Patents": [
'"architectural decisions" "runtime monitoring" software architecture',
'"architecture decision records" monitoring software compliance',
'"architectural assumptions" software monitoring validation',
'"missing data points" "alarm" metric threshold monitoring cloud',
'"missing telemetry" "threshold" monitoring retrieving',
'"time series" "backfill" telemetry monitoring missing samples alerts',
'"monitoring" "partial results" metrics distributed monitoring missing nodes',
'"runtime verification" "missing events" monitoring',
'"missing data" "service level agreement" monitoring violation',
'"retroactive" "telemetry" trace retrieval distributed systems sampling',
'"missing metrics" "alarm" data point monitoring cloud',
'"consecutive" "missing samples" alarm time series threshold',
],
"GitHub": [
'"architecture decision records" monitoring in:name,description,readme prometheus',
'"architectural assumptions" in:name,description,readme monitoring',
'"architectural drift" ADR in:name,description',
'"decision records" conformance in:name,description',
'"architectural hypothesis" in:name,description,readme',
'"runtime verification" "missing events" in:name,description,readme',
'"alert rules" testing PromQL in:name,description',
'"architecture decision records" "runtime monitoring" in:name,description,readme',
'ADR "architectural" violation in:name,description',
],
}
# Identification for forward/backward searches, never assume the first hit.
SEEDS=[
'Decisions Models and Monitoring A Lifecycle Model for the Evolution of Service Based Systems',
'Towards requirements aware systems Run time resolution of design time assumptions',
'Runtime Verification for Timed Event Streams with Partial Information',
'Explainable Online Monitoring of Metric Temporal Logic',
'The Benefit of Hindsight Tracing Edge Cases in Distributed Systems',
'ArchHypo Managing Software Architecture Uncertainty Using Hypotheses Engineering',
'Evaluating Large Language Models for Detecting Architectural Decision Violations',
'Uncertainty in runtime verification A survey',
'Detecting Architectural Erosion using Runtime Verification',
'Selective Monitoring',
'Runtime Verification of Temporal Properties over Out of Order Data Streams',
'Monitoring Assumptions in Assume Guarantee Contracts',
]
def make_url(src,q):
    if src=="OpenAlex":
        return OA+"?"+urlencode(dict(filter="title_and_abstract.search:"+q,select=FIELDS,per_page=100))
    if src=="Crossref":
        return "https://api.crossref.org/works?"+urlencode({"query.title":q,"rows":50,"select":"title,DOI,URL,published,abstract"})
    if src=="DataCite":
        return "https://api.datacite.org/dois?"+urlencode({"query":q,"page[size]":50})
    if src=="Google Patents":
        return "https://patents.google.com/xhr/query?url="+quote(urlencode({"q":q,"num":50}),safe="")+"&exp="
    if src=="GitHub":
        return "https://api.github.com/search/repositories?"+urlencode(dict(q=q,per_page=50))
def norm(s):
    return re.sub("[^a-z0-9]","",unicodedata.normalize("NFKD",s.lower()).encode("ascii","ignore").decode())
def cached(url):
    return CACHE/(hashlib.sha256(url.encode()).hexdigest()+".json")
def fetch(url):
    p=cached(url)
    if not p.exists():
        req=Request(url,headers={"User-Agent":"DriftWatch-LiteratureReview/1.0"})
        with urlopen(req,timeout=27) as r:
            s=r.read()
            json.loads(s)
            p.write_bytes(s)
    return json.loads(p.read_bytes())
def execute(src,qs):
    log=[]
    def task(name,q,url,mode):
        was_cached=cached(url).exists()
        r=dict(id=name,source=src,mode=mode,query=q,url=url,status="ok",retrieved=0)
        try:
            res=fetch(url)
            if src=='Google Patents' and 'results' not in res: raise ValueError('unexpected response')
            if src=='OpenAlex' and mode=='seed':
                matches=[x for x in res['results'] if norm(x.get('title') or '')==norm(q)]
                if not matches:r["status"]="No exact title"
                r['retrieved']=len(matches)
            else:r['retrieved']=sum(1 for _ in parse(src,res))
        except Exception as ex:
            r["status"]=str(ex)[:160]
            res=None
        log.append(r)
        print(name,r["status"],r['retrieved'],flush=True)
        if not was_cached:time.sleep({"GitHub":6.5,"Google Patents":2,"Crossref":1.1}.get(src,0.65))
        return res
    for i,q in enumerate(qs,1):
        task(src[:2].upper()+str(i).zfill(2),q,make_url(src,q),"keyword")
    if src=="OpenAlex":
        for i,q in enumerate(SEEDS,1):
            label='S'+str(i).zfill(2)
            url=OA+"?"+urlencode(dict(search=q,per_page=10,select="id,title,cited_by_count,referenced_works,doi"))
            res=task(label,q,url,'seed')
            if not res: continue
            matches=[x for x in res['results'] if norm(x.get('title') or '')==norm(q)]
            if not matches:continue
            seed=max(matches,key=lambda x:x['cited_by_count'])
            key=seed['id'].split('/')[-1]
            ref_ids=[x.split('/')[-1] for x in seed['referenced_works'][:100]]
            for tag,expr in [('forward','cites:'+key),('backward','openalex:'+'|'.join(ref_ids))]:
                if not ref_ids and tag=='backward':continue
                params=dict(filter=expr,per_page=100,select=FIELDS)
                if tag=='forward':params['sort']='cited_by_count:desc'
                task(label+tag[0].upper(),q+' ['+key+']',OA+"?"+urlencode(params),tag)
    return log
def plain(t):
    return ' '.join(html.unescape(re.sub('<[^>]+>',' ',str(t or ''))).split())
def parse(src,data):
    if src=="OpenAlex":
        for r in data['results']:
            words=sorted((j,w) for w,pos in (r.get('abstract_inverted_index') or {}).items() for j in pos)
            yield r.get('title'),r.get('publication_year'),r['doi'] or r['id'],' '.join(w for j,w in words)
    if src=="Crossref":
        for r in data['message']['items']:
            yield (r.get('title') or [''])[0],r.get('published',{}).get('date-parts',[[None]])[0][0],r['URL'],r.get('abstract','')
    if src=="DataCite":
        for r in data['data']:
            a=r['attributes']
            yield (a.get('titles') or [{}])[0].get('title'),a.get('publicationYear'),'https://doi.org/'+r['id'],' '.join(x['description'] for x in a.get('descriptions',[]) if x['descriptionType']=='Abstract')
    if src=="Google Patents":
        for c in data['results'].get('cluster',[]):
            for r in c.get('result',[]):
                a=r.get('patent')
                if a:yield a.get('title'),(a.get('publication_date') or '')[:4],'https://patents.google.com/'+r['id'],a.get('snippet')
    if src=="GitHub":
        for r in data['items']:yield r['full_name'],r['created_at'][:4],r['html_url'],r.get('description')
def tsv(path,rows):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t')
        w.writeheader()
        for row in rows:
            w.writerow({k:("'"+str(v) if str(v).startswith(('=','+','-','@')) else v) for k,v in row.items()})
def collect():
    with ThreadPoolExecutor(max_workers=5) as pool:
        runs=[pool.submit(execute,k,q) for k,q in QUERIES.items()]
        log=[row for run in runs for row in run.result()]
    tsv("queries.tsv",log)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--collect',action='store_true')
    parser.add_argument('--screen',action='store_true')
    args=parser.parse_args()
    if args.collect:collect()
    if args.screen:
        from screen import screen
        screen()
