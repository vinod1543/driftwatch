"""Second pass. Append controls and citation searches to the first pass once."""
from search import csv, execute, tsv
import search

extra = [
    '("runtime traceability" OR "run-time traceability") AND (requirements OR architecture)',
    '"non-functional requirements" AND "runtime monitoring" AND (traceability OR assumptions)',
    '"runtime verification" AND ("lossy event" OR "lossy traces" OR "incomplete evidence")',
    '("monitoring" OR "data acquisition") AND ("alert-preserving" OR "decision-preserving" OR "query-preserving") AND ("time series" OR telemetry)',
    '("runtime monitoring" OR "distributed monitoring") AND ("communication cost" OR "monitoring cost" OR "message complexity") AND (uncertainty OR temporal OR incomplete)',
    '("dynamic monitoring" OR "runtime verification") AND ("selective instrumentation" OR "adaptive instrumentation" OR "event reconstruction" OR "trace reconstruction")',
    '("runtime assumptions" OR "design time assumptions") AND ("non functional requirements" OR "software architecture" OR "service level")',
    '("database" OR "time series") AND ("certain answers" OR "possible worlds") AND ("query cost" OR "missing values" OR "acquisition cost")',
    '"service level" AND ("retroactive sampling" OR "selective tracing" OR "adaptive tracing" OR "tail-based sampling")',
    '("runtime verification" OR "monitoring") AND ("lossy event streams" OR "trace gaps" OR "disagreeing logs")',
]
search.SEEDS = [
    'The Interplay of Design and Runtime Traceability for Non-Functional Requirements',
    'Monitoring Compliance Policies over Incomplete and Disagreeing Logs',
    'Optimal Runtime Verification of Finite State Properties over Lossy Event Streams',
    'Alert-Preserving Lossy Compression of Monitoring Time Series',
    'Sound Distributed Runtime Verification under Incomplete Evidence',
    'Exploiting Assumptions for Effective Monitoring of Real-Time Properties under Partial Observability',
]
with open('queries.tsv', encoding='utf-8-sig') as f:
    rows = [r for r in csv.DictReader(f,delimiter='\t') if not r['id'].startswith('X')]
follow = execute('OpenAlex',extra)
for r in follow:
    r['id']='X'+r['id']
tsv("queries.tsv",rows+follow)
