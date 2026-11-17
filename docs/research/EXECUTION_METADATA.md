# Execution metadata and recovery contract

This is the P1b engineering/research-method design record. Synthetic acceptance
tests demonstrate execution behavior; their counts and durations are not research
accuracy, production reliability, or evidence of scientific novelty.

## Separate clocks

- Source `event_time`: when the underlying change or observation occurred.
- Source `retrieved_time` and declared `evidence_available_at`: acquisition and
  eligibility clocks in the existing offline input contract. Neither job creation
  nor a later retry rewrites these clocks.
- Input `knowledge_as_of`: the upper information boundary for that assessment.
  Legacy `cutoff_time` remains the lower decision boundary. Evidence must satisfy
  the legacy rules and the explicit upper availability boundary.
- Schedule `scheduled_for`: the nominal execution slot. `through` and `slot_count`
  describe a compressed range of missed slots. `created_at` records actual
  materialization. A missed slot is not a completed observation of zero traffic.
- Job `created_at`, `run_after`, `updated_at`: durable acceptance, next eligibility
  and latest state transition. `run_after` changes on retry; it is not the original
  submission or evidence time.
- Attempt `started_at`, `heartbeat_at`, `finished_at`: actual processing lifecycle.
  Preserve every attempt, including expired leases. Heartbeats prove recent lease
  ownership, not successful analysis or source availability.
- Outbox `created_at`, `run_after`, `delivered_at`: terminal-event creation, delivery
  eligibility and accepted delivery acknowledgment. The immutable event contains
  job ID, request fingerprint, attempt number, terminal result/error and recorded
  time. The stable event ID is the sink's idempotency key.
- Process heartbeat `last_seen_at`: infrastructure liveness only. An alive process
  can have failed jobs or an unavailable future connector. Process health never
  implies SUPPORTED or complete monitoring coverage.

All persisted timestamps use UTC (SQLite represents UTC without timezone storage;
the adapter restores explicit UTC on output). A deployment must synchronize its
database/application hosts. Clock uncertainty must be reported for distributed
experiments; a local test does not measure cross-host clock error.

## Reproducible runs and latency decomposition

Retain immutable submitted input, request SHA-256, schema/migration revision,
handler kind, source/build manifest, settings excluding credentials, schedule
windows, attempt records and terminal event IDs. Future collector/model phases
must extend this with source snapshots, collection runs, policy/model/prompt and
deployment identities before experiments can use them. P1b alone is not a complete
research replay system.

Report separately:

1. Collection delay: first verified availability minus source event time. The
   current synthetic fixture declares availability; do not present it as measured
   acquisition latency.
2. Scheduling/queue delay: first attempt start minus nominal schedule slot (or
   job acceptance for ad hoc runs). Report backlog/gap ranges separately.
3. Attempt processing duration: finish minus start for each recorded attempt.
   An unfinished/expired attempt is censored, not a successful duration.
4. Retry/recovery overhead: subsequent starts and wait intervals, with reasons and
   configured attempt limits. Do not collapse this into model inference time.
5. Dispatch delay: acknowledged delivery minus event creation. Current delivery
   is a durable **local receipt**, not email/webhook/user receipt. External sink
   instrumentation and its idempotency behavior belong to P5b.
6. End-to-end detection/notification delay: only after actual collection,
   evaluation and delivery clocks exist. Do not derive it from generator intent
   or substitute API liveness.

An explicitly requested replay keeps old attempts and terminal events. Its
`expected_attempt` guards stale operator requests and repeated identical requests
do not grant additional attempts. Each replay grants a bounded new attempt batch;
there is no automatic infinite retry. Editing a schedule is intentionally limited
to enable/disable: create a new schedule for changed input/specification so old
slots keep their original meaning.

## Failure and coverage interpretation

Queue processing and outbox transport are at least once. Lease tokens fence stale
workers from committing. Job result, attempt completion and terminal outbox event
commit in one transaction. The local sink uses a unique event ID for one durable
effect; arbitrary future external systems need their own idempotency contract.
No global exactly-once network-delivery guarantee is made.

The scheduler persists cursor, window and job in one transaction. It materializes
only a bounded catch-up horizon, compresses older slots into visible GAP ranges,
and leaves a capacity-blocked cursor pending. It does not manufacture historical
metric samples. Future connectors must separately record incomplete acquisition
and retrospective-source limitations. Recurring the frozen engineering assessment
does not fetch fresh repository data or app traffic.

Migrating existing v1 jobs preserves their input/result and uses their acceptance
time as initial `run_after`; it does not invent earlier attempt records or emit
retroactive notifications. Run history before that migration is explicitly absent.

Backup drills use newly created, isolated databases containing only engineering
fixtures. Compare all snapshot rows and migration revision after restore, then
resume a queued job. Record archive hash, actual dump/restore durations and the
deliberate post-snapshot record absent after restore. This demonstrates snapshot
recovery only; no point-in-time recovery, production RPO/RTO, or paper result is
claimed. Never restore over the current application or research database.
