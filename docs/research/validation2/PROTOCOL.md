# Follow-up pilot design · 14 December 2026

Lock the following rules before examining pilot measurements. This is an internal design record,
not a third-party preregistration. Do not change the paper or overwrite historical results.

## Repository transfer

Use Backstage, Grafana OATS, Microsoft Agent Governance Toolkit and Oak Open Curriculum Ecosystem.
These are a convenience sample of public projects with numbered ADRs outside the entire
Su manifest. Pin commits, select at most eight Markdown decisions per project by seeded
hash rank of the path, excluding templates and indexes. No filtering on the result.
Check exact document hashes against the original manifest. Read up to 4,000 characters
of each decision using the existing screen-v1 prompt, local qwen2.5:1.5b-instruct at
temperature zero. Count failures, verified quotes, runtime candidates and recognised
numeric bound patterns. Record the full denominator even if an output fails.
No operator context, invented labels or mapping to Sock Shop. A verified substring
is evidence of traceability only. Semantic accuracy requires human ratings.

## Second application and controlled comparison

Run an isolated Nginx reverse proxy in front of go-httpbin. Compare matched requests
with cache bypassed vs enabled under two workloads, repeated key and unique keys.
Use ten independent key namespaces per workload, 20 requests per arm per block,
counterbalance arm order and give both arms the same path sequence. Include the first
miss. Check HTTP success and equal response content within each matched request.
The claim is that caching reduces origin calls by at least 50% without changing responses.
The unit of comparison is a paired block, not an individual request. Count origin
contacts via upstream status, cross-check client cache status with server logs, and
report wall-clock latency descriptively. Require all blocks, no missing labels, same workload
and clean responses. Use a paired block bootstrap interval and abstain when it spans
the target. Include an intentionally incomplete pair as a negative control.

Exercise DriftWatch on the actual deployment with Prometheus. Use 5 s evaluation
steps, 15 s persistence, 10 s rate window, 40 s lookback, 80% coverage, 8 s freshness.
Run three repetitions of cache bypass and repeated-key cache traffic in parallel,
each at two requests/s. Evaluate an upper bound of one origin request/s against
the observed client cache status, and a missing-environment control. Collect a separate
scrape interruption after traffic stops to check abstention on the formerly supported arm.
Compare V1 and V2 on the same windows. These accelerated settings are for this test only.

## Human evidence

Collect independent semantic ratings before exposing benchmark adaptations or predictions.
Run a counterbalanced within-participant comparison with different task forms for
manual monitoring and DriftWatch. Keep participant records local and separate from
pilot measurements. No participants or human outcomes are assumed.
