# Refusal check: 37 items (about 10 minutes)

**Please answer on your own, without asking anyone or any AI.** We need your independent judgment.

## Background
DriftWatch (our project) reads an assumption from a real software decision document (ADR), such as "this service gets a lot of traffic". It turns the assumption into a check that is run on live monitoring data. The monitoring data only has three kinds of numbers: how fast requests are answered (latency), how many requests arrive per second (traffic), and how many requests fail with a server error (5xx).

For these 37 items DriftWatch **refused** to build a check, and gave a reason. The "Operator reading" is the plain-language limit a human operator had already decided to test (for example "at most 100 requests per second").

## Your question for each item
Given the operator reading, was the refusal reasonable?

- **Y** = reasonable. The ADR sentence is about something latency, request-rate or 5xx metrics cannot test.
- **N** = wrong refusal. The operator reading already gave a clear limit, so DriftWatch should have built the check.
- **?** = you cannot decide.

## How to reply
Send one line, for example: `1Y 2N 3Y 4? ...` for all 37 items, plus your name.

---

**1. THROUGHPUT**  
ADR says: A single pool would reduce the churn of making lots of small "fill up" transactions and also more effectively leverage the resources of the organization setting up the pool.  
Operator reading: receives at most 100 requests per second  
Model's refusal reason: The assumption describes architectural benefits (churn reduction, resource leverage) that are not measurable via request duration or request count metrics.

**2. THROUGHPUT**  
ADR says: This task could be run safely online and can be scheduled on a recurring basis outside of peak traffic by an admin to ensure Cassandra acl consistency.  
Operator reading: handles no more than 6,000 requests per minute  
Model's refusal reason: The assumption refers to operational safety, scheduling, and administrative tasks related to Cassandra ACL consistency, which are not measurable via request duration metrics.

**3. LATENCY**  
ADR says: The performances offered by server side rendering is more optimisable than with SPA as some pages can be rendered statically and caching can be applied to data & layout  
Operator reading: keeps p95 response time under 1000 milliseconds  
Model's refusal reason: The assumption describes architectural properties (optimisability, static rendering, caching strategies) which are qualitative and cannot be measured by request duration metrics.

**4. THROUGHPUT**  
ADR says: New off-chain matching engine provides superior throughput and extensibility  
Operator reading: stays under 360,000 requests an hour  
Model's refusal reason: The assumption refers to 'superior throughput and extensibility', which are qualitative architectural attributes that cannot be measured by the provided request duration metrics.

**5. LATENCY**  
ADR says: performing a number of additional CQL queries for every row will be less efficient, and unnecessary for most users  
Operator reading: responds in under one second for at least 95% of requests  
Model's refusal reason: The assumption refers to the efficiency of database query patterns (CQL queries per row) which cannot be measured using the provided request_duration_seconds metrics, as these metrics track HTTP request latency rather than intern…

**6. THROUGHPUT**  
ADR says: get more throughput by leveraging new Transform Service  
Operator reading: keeps peak load below 100 RPS  
Model's refusal reason: The assumption 'get more throughput by leveraging new Transform Service' describes a performance goal or architectural benefit rather than a measurable constraint on the 'catalogue' service's current behavior that can be validate…

**7. LATENCY**  
ADR says: a large page size will offer better performance if the whole dataset fits in a single page  
Operator reading: responds in under one second for at least 95% of requests  
Model's refusal reason: The assumption relates to page size and dataset fitment, which are internal memory/caching characteristics not exposed by the provided request duration metrics.

**8. THROUGHPUT**  
ADR says: As append message operations tend to be limited compared to message update operations, this is likely less critical.  
Operator reading: receives at most 100 requests per second  
Model's refusal reason: The assumption refers to the relative frequency or criticality of 'append message' versus 'update message' operations, which are not distinguishable via the provided request_duration_seconds metrics.

**9. THROUGHPUT**  
ADR says: We expect clients using the PUSH to lead to a drastic performance enhancement, as less data needs to be transmitted upon resynchronisation.  
Operator reading: receives at most 100 requests per second  
Model's refusal reason: The assumption describes a qualitative expectation regarding performance enhancement due to data transmission efficiency, which cannot be measured by the provided request duration metrics.

**10. THROUGHPUT**  
ADR says: as there are no real users of the service there is less risk to migrating the service now rather than later  
Operator reading: receives at most 100 requests per second  
Model's refusal reason: The assumption concerns the presence of 'real users' and the risk associated with migration timing, which are qualitative business and project management factors that cannot be measured by request duration metrics.

**11. THROUGHPUT**  
ADR says: Likely start with unix domain sockets for their high throughput  
Operator reading: keeps peak load below 100 RPS  
Model's refusal reason: The assumption concerns the choice of transport protocol (Unix domain sockets vs. TCP/IP), which is a structural/architectural decision that cannot be measured or verified using request duration metrics.

**12. THROUGHPUT**  
ADR says: It's also central to the user journey and thus has high traffic whilst receiving few updates for most of the day.  
Operator reading: keeps peak load below 100 RPS  
Model's refusal reason: The assumption refers to 'high traffic' and 'few updates', which are qualitative descriptions of traffic volume and deployment frequency. Neither 'traffic volume' (in terms of high/low) nor 'update frequency' can be mapped to the…

**13. THROUGHPUT**  
ADR says: Broadcast `Event`s in `RabbitMQ`  
Operator reading: stays under 360,000 requests an hour  
Model's refusal reason: The assumption concerns the use of RabbitMQ for broadcasting events, which is an architectural implementation detail that cannot be measured using request duration metrics.

**14. LATENCY**  
ADR says: LCD and IBC will have a traffic/computation burden when there exists frequent power changes  
Operator reading: keeps its 95th-percentile response time at or below 1 second  
Model's refusal reason: The assumption refers to 'LCD' and 'IBC' components and 'power changes', which are not represented in the provided request duration metrics.

**15. THROUGHPUT**  
ADR says: We avoid creating an endpoint on the server, therefore reducing the load we have to manage  
Operator reading: must not exceed 100 req/s  
Model's refusal reason: The assumption concerns architectural design choices (avoiding endpoint creation) which cannot be measured by request duration metrics.

**16. THROUGHPUT**  
ADR says: While we are auto-scaling, we don't have a way to verify that it is sufficient to manage expected load  
Operator reading: handles no more than 6,000 requests per minute  
Model's refusal reason: The assumption expresses a lack of verification capability regarding auto-scaling sufficiency, which is a qualitative statement about system observability and design rather than a measurable performance bound on the provided requ…

**17. LATENCY**  
ADR says: The influx of migration jobs could overwhelm regular job execution - We should ensure that all data migration background jobs are executed in a separate Sidekiq queue.  
Operator reading: has a p95 latency no higher than 1s  
Model's refusal reason: The assumption concerns architectural separation of background job queues (Sidekiq), which cannot be verified using request duration metrics for the 'front-end' service.

**18. LATENCY**  
ADR says: but it could be an issue for the bindings code.  
Operator reading: keeps its 95th-percentile response time at or below 1 second  
Model's refusal reason: The assumption refers to 'bindings code', which is a structural or implementation detail that cannot be measured using request duration metrics.

**19. THROUGHPUT**  
ADR says: CQL queries are simpler to write, and have been empirically shown to have higher throughput.  
Operator reading: must not exceed 100 req/s  
Model's refusal reason: The assumption makes a qualitative claim about the simplicity of CQL queries and a comparative performance claim that cannot be verified using the provided request duration metrics, which only measure latency and request counts f…

**20. ERRORS**  
ADR says: We could rely on the EventBus reliability for building any feature in James.  
Operator reading: keeps server errors under one percent of traffic  
Model's refusal reason: The assumption refers to the reliability of an 'EventBus' component, which is not represented in the provided metric catalogue. The operator's interpretation regarding HTTP 5xx error rates for the 'catalogue' service is unrelated…

**21. LATENCY**  
ADR says: Clearly we can save some latencies and resources by avoiding reading/computing expensive properties that had not been explicitly requested by the client.  
Operator reading: answers 95% of requests within 1,000 ms  
Model's refusal reason: The assumption describes a design strategy regarding resource usage and computational efficiency ('avoiding reading/computing expensive properties') which cannot be measured by request duration metrics alone.

**22. LATENCY**  
ADR says: Cassandra is a heavily write optimized NoSQL database. One can assume writes to be fast on top of Cassandra.  
Operator reading: has a p95 latency no higher than 1s  
Model's refusal reason: The assumption concerns the performance characteristics of a Cassandra database, which is an external dependency not covered by the provided 'front-end' service metrics.

**23. THROUGHPUT**  
ADR says: retrieval of all balances for a single account is presumed to be more frequent  
Operator reading: must not exceed 100 req/s  
Model's refusal reason: The assumption describes the relative frequency of a specific business operation ('retrieval of all balances') which cannot be mapped to the available request duration metrics.

**24. LATENCY**  
ADR says: Automatic code-splitting into individual load-on-demand modules is the default behaviour, which increases performance for initial page loads.  
Operator reading: has a p95 latency no higher than 1s  
Model's refusal reason: The assumption describes a code-splitting strategy and its intended effect on initial page load performance, which cannot be measured by request duration metrics for the 'front-end' service.

**25. LATENCY**  
ADR says: The risks of this have been partially mitigated by caching.  
Operator reading: answers 95% of requests within 1,000 ms  
Model's refusal reason: The assumption refers to the effectiveness of a caching strategy, which is a qualitative architectural property that cannot be measured by the provided request duration metrics.

**26. LATENCY**  
ADR says: maintaining relatively low latency between transaction commit and unlock is important to avoid unnecessarily blocking other writers or sweep.  
Operator reading: responds in under one second for at least 95% of requests  
Model's refusal reason: The assumption refers to internal database transaction mechanics (commit and unlock latency) which are not exposed by the provided request_duration_seconds metrics, which only measure external HTTP/service request latency.

**27. LATENCY**  
ADR says: We will be storing more fine grained values in our cache (Redis) - this will be a performance win for many reporting needs  
Operator reading: has a p95 latency no higher than 1s  
Model's refusal reason: The assumption describes a change in caching strategy and expected performance benefits, which cannot be measured by the provided request duration metrics.

**28. LATENCY**  
ADR says: Such a usage is non-performance critical for a MDA (Mail Delivery Agent) use case but might have a bigger impact for MTA (Mail Transfer Agent).  
Operator reading: responds in under one second for at least 95% of requests  
Model's refusal reason: The assumption discusses the performance impact of a use case (MDA vs MTA) which is a qualitative architectural property that cannot be measured by request duration metrics.

**29. THROUGHPUT**  
ADR says: The expected added load to Cassandra is low, as the search is a simple Cassandra read.  
Operator reading: keeps peak load below 100 RPS  
Model's refusal reason: The assumption refers to the 'added load to Cassandra', which is a database-side metric not present in the provided catalogue of service-level request metrics.

**30. LATENCY**  
ADR says: Amino has been shown to be an extremely large performance bottleneck in the Cosmos SDK  
Operator reading: answers 95% of requests within 1,000 ms  
Model's refusal reason: The assumption refers to a performance bottleneck in a specific SDK component ('Amino') which cannot be mapped to the available service-level request duration metrics.

**31. LATENCY**  
ADR says: SSR has several benefits including improved load times and rendered HTML that search providers could crawl to index.  
Operator reading: keeps p95 response time under 1000 milliseconds  
Model's refusal reason: The assumption describes qualitative benefits of Server-Side Rendering (SSR) such as SEO indexing and perceived load time improvements, which cannot be measured by the provided request duration metrics.

**32. THROUGHPUT**  
ADR says: This property is often displayed for message listing in JMAP clients, thus it is queried a lot.  
Operator reading: must not exceed 100 req/s  
Model's refusal reason: The assumption describes a qualitative usage pattern ('queried a lot') which cannot be mapped to a specific quantitative threshold or performance metric provided in the catalogue.

**33. LATENCY**  
ADR says: we use a single-threaded executor. This means that on average the additional latency we incur is about 0.5 RPCs on the lock service  
Operator reading: responds in under one second for at least 95% of requests  
Model's refusal reason: The assumption describes internal implementation details (single-threaded executor) and theoretical latency overhead (0.5 RPCs on a lock service) which cannot be measured using the provided request_duration_seconds metrics.

**34. LATENCY**  
ADR says: we will implement SolrCloud on a remote endpoint that all nodes can read and write to  
Operator reading: answers 95% of requests within 1,000 ms  
Model's refusal reason: The assumption concerns the architectural choice of a database technology (SolrCloud) and its deployment topology, which cannot be measured by request duration metrics.

**35. ERRORS**  
ADR says: This ensures that there is no unexcepted behaviour when performing a lazy-fetch of the database entity.  
Operator reading: succeeds (no HTTP 5xx) for at least 99% of requests  
Model's refusal reason: The assumption refers to 'unexpected behaviour' during a 'lazy-fetch' of a database entity, which is a qualitative statement about code logic and database interaction patterns that cannot be measured by request duration or error …

**36. LATENCY**  
ADR says: anyone else trying to acquire the lock can see the updates to the lock and keep retrying as long as the updates continue.  
Operator reading: keeps p95 response time under 1000 milliseconds  
Model's refusal reason: The assumption describes a behavioral property of a distributed locking mechanism (visibility of updates and retry logic) which cannot be measured by request duration metrics.

**37. THROUGHPUT**  
ADR says: There will be a natural ramp up in usage  
Operator reading: handles no more than 6,000 requests per minute  
Model's refusal reason: The assumption 'There will be a natural ramp up in usage' describes a qualitative trend or business expectation rather than a measurable performance bound or technical constraint that can be evaluated against the provided request…
