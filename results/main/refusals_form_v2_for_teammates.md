# Refusal check, round 2: 37 items (about 10 minutes)

**Please answer on your own.** Do not talk to anyone about the items, do not compare answers, and do not ask any AI. If you answered round 1, please do not look at your old answers. The question in this round is different.

## Background (simple version)
DriftWatch (our project) takes a sentence from a software decision document (an ADR), for example "this service gets a lot of traffic". It turns the sentence into a check that runs on live monitoring data.

The monitoring data has only three kinds of numbers, and only for the web service as a whole:
- **Latency**: how long the service takes to answer requests.
- **Traffic**: how many requests reach the service per second.
- **Errors**: what share of requests fail with a server error (HTTP 5xx).

For each of these 37 items DriftWatch **refused** to build a check. The "Operator reading" line shows the check that would have been built (a limit such as "at most 100 requests per second"). **Every item has an operator reading, so having one does not tell you anything.** Your job is to judge whether that check would actually test what the ADR sentence says.

## Your question for each item
**Would checking the operator reading on the live service tell us whether the ADR sentence is true?**

Go through these steps in order. Stop at the first step that gives an answer.

1. **Is the sentence about how the running system behaves?**
   If it is only about a design choice, a technology choice, code structure, a plan, a risk, or a team or business matter, answer **Y**.
2. **Is the thing it talks about one of the three numbers above, for the web service as a whole?**
   That means: how many requests arrive, how fast requests are answered, or how many requests fail with a server error.
   If it is about something else (a database's internal work, background jobs, queues, memory, page size, one type of message, one internal part that the service's request numbers cannot separate), answer **Y**.
3. **Can it be judged from the service's numbers right now, without comparing against something that is not running?**
   If the sentence only says one option is better, faster or more efficient than another option (for example "faster than the old design"), a single limit on today's service cannot test it: answer **Y**.
4. Otherwise, answer **N**: the sentence makes a claim about traffic, response time or server errors of the service, so a check (like the operator reading) would test it, and DriftWatch should have built one.

Notes:
- Do **not** judge whether the operator's number (100, 1 second, 1%) is the right number. Only judge whether this kind of check tests the sentence.
- Vague words ("a lot", "high", "fast") alone are **not** a reason to answer Y. The operator reading exists to turn vague words into a number.

Answers:
- **Y** = the refusal was reasonable (the check would not test the sentence).
- **N** = the refusal was wrong (the check would test the sentence).
- **?** = you really cannot decide. Please use it only when needed.

## Two worked examples (invented, not part of the 37)

**Example A (answer Y).** ADR says: "Splitting billing into its own service keeps the codebase easier to maintain." Operator reading: receives at most 100 requests per second.
Step 1: the sentence is about code structure and maintenance, not how the running system behaves. Answer **Y**. Counting requests per second says nothing about whether the code is easier to maintain.

**Example B (answer N).** ADR says: "The search page must stay quick even at the busiest time of day." Operator reading: keeps p95 response time under 1000 milliseconds.
Step 1: it is about runtime behaviour. Step 2: it is about how fast the service answers requests. Step 3: it is a claim about the service itself, not a comparison with another design. Answer **N**. "Quick" is vague, but the operator reading turns it into a number, so a check should have been built.

## How to reply
Send one line with all 37 answers, plus your name, for example:
`1Y 2N 3Y 4? ... 37N  - Name`

---

**1. THROUGHPUT**  
ADR says: A single pool would reduce the churn of making lots of small "fill up" transactions and also more effectively leverage the resources of the organization setting up the pool.  
Operator reading: receives at most 100 requests per second

**2. THROUGHPUT**  
ADR says: This task could be run safely online and can be scheduled on a recurring basis outside of peak traffic by an admin to ensure Cassandra acl consistency.  
Operator reading: handles no more than 6,000 requests per minute

**3. LATENCY**  
ADR says: The performances offered by server side rendering is more optimisable than with SPA as some pages can be rendered statically and caching can be applied to data & layout  
Operator reading: keeps p95 response time under 1000 milliseconds

**4. THROUGHPUT**  
ADR says: New off-chain matching engine provides superior throughput and extensibility  
Operator reading: stays under 360,000 requests an hour

**5. LATENCY**  
ADR says: performing a number of additional CQL queries for every row will be less efficient, and unnecessary for most users  
Operator reading: responds in under one second for at least 95% of requests

**6. THROUGHPUT**  
ADR says: get more throughput by leveraging new Transform Service  
Operator reading: keeps peak load below 100 RPS

**7. LATENCY**  
ADR says: a large page size will offer better performance if the whole dataset fits in a single page  
Operator reading: responds in under one second for at least 95% of requests

**8. THROUGHPUT**  
ADR says: As append message operations tend to be limited compared to message update operations, this is likely less critical.  
Operator reading: receives at most 100 requests per second

**9. THROUGHPUT**  
ADR says: We expect clients using the PUSH to lead to a drastic performance enhancement, as less data needs to be transmitted upon resynchronisation.  
Operator reading: receives at most 100 requests per second

**10. THROUGHPUT**  
ADR says: as there are no real users of the service there is less risk to migrating the service now rather than later  
Operator reading: receives at most 100 requests per second

**11. THROUGHPUT**  
ADR says: Likely start with unix domain sockets for their high throughput  
Operator reading: keeps peak load below 100 RPS

**12. THROUGHPUT**  
ADR says: It's also central to the user journey and thus has high traffic whilst receiving few updates for most of the day.  
Operator reading: keeps peak load below 100 RPS

**13. THROUGHPUT**  
ADR says: Broadcast `Event`s in `RabbitMQ`  
Operator reading: stays under 360,000 requests an hour

**14. LATENCY**  
ADR says: LCD and IBC will have a traffic/computation burden when there exists frequent power changes  
Operator reading: keeps its 95th-percentile response time at or below 1 second

**15. THROUGHPUT**  
ADR says: We avoid creating an endpoint on the server, therefore reducing the load we have to manage  
Operator reading: must not exceed 100 req/s

**16. THROUGHPUT**  
ADR says: While we are auto-scaling, we don't have a way to verify that it is sufficient to manage expected load  
Operator reading: handles no more than 6,000 requests per minute

**17. LATENCY**  
ADR says: The influx of migration jobs could overwhelm regular job execution - We should ensure that all data migration background jobs are executed in a separate Sidekiq queue.  
Operator reading: has a p95 latency no higher than 1s

**18. LATENCY**  
ADR says: but it could be an issue for the bindings code.  
Operator reading: keeps its 95th-percentile response time at or below 1 second

**19. THROUGHPUT**  
ADR says: CQL queries are simpler to write, and have been empirically shown to have higher throughput.  
Operator reading: must not exceed 100 req/s

**20. ERRORS**  
ADR says: We could rely on the EventBus reliability for building any feature in James.  
Operator reading: keeps server errors under one percent of traffic

**21. LATENCY**  
ADR says: Clearly we can save some latencies and resources by avoiding reading/computing expensive properties that had not been explicitly requested by the client.  
Operator reading: answers 95% of requests within 1,000 ms

**22. LATENCY**  
ADR says: Cassandra is a heavily write optimized NoSQL database. One can assume writes to be fast on top of Cassandra.  
Operator reading: has a p95 latency no higher than 1s

**23. THROUGHPUT**  
ADR says: retrieval of all balances for a single account is presumed to be more frequent  
Operator reading: must not exceed 100 req/s

**24. LATENCY**  
ADR says: Automatic code-splitting into individual load-on-demand modules is the default behaviour, which increases performance for initial page loads.  
Operator reading: has a p95 latency no higher than 1s

**25. LATENCY**  
ADR says: The risks of this have been partially mitigated by caching.  
Operator reading: answers 95% of requests within 1,000 ms

**26. LATENCY**  
ADR says: maintaining relatively low latency between transaction commit and unlock is important to avoid unnecessarily blocking other writers or sweep.  
Operator reading: responds in under one second for at least 95% of requests

**27. LATENCY**  
ADR says: We will be storing more fine grained values in our cache (Redis) - this will be a performance win for many reporting needs  
Operator reading: has a p95 latency no higher than 1s

**28. LATENCY**  
ADR says: Such a usage is non-performance critical for a MDA (Mail Delivery Agent) use case but might have a bigger impact for MTA (Mail Transfer Agent).  
Operator reading: responds in under one second for at least 95% of requests

**29. THROUGHPUT**  
ADR says: The expected added load to Cassandra is low, as the search is a simple Cassandra read.  
Operator reading: keeps peak load below 100 RPS

**30. LATENCY**  
ADR says: Amino has been shown to be an extremely large performance bottleneck in the Cosmos SDK  
Operator reading: answers 95% of requests within 1,000 ms

**31. LATENCY**  
ADR says: SSR has several benefits including improved load times and rendered HTML that search providers could crawl to index.  
Operator reading: keeps p95 response time under 1000 milliseconds

**32. THROUGHPUT**  
ADR says: This property is often displayed for message listing in JMAP clients, thus it is queried a lot.  
Operator reading: must not exceed 100 req/s

**33. LATENCY**  
ADR says: we use a single-threaded executor. This means that on average the additional latency we incur is about 0.5 RPCs on the lock service  
Operator reading: responds in under one second for at least 95% of requests

**34. LATENCY**  
ADR says: we will implement SolrCloud on a remote endpoint that all nodes can read and write to  
Operator reading: answers 95% of requests within 1,000 ms

**35. ERRORS**  
ADR says: This ensures that there is no unexcepted behaviour when performing a lazy-fetch of the database entity.  
Operator reading: succeeds (no HTTP 5xx) for at least 99% of requests

**36. LATENCY**  
ADR says: anyone else trying to acquire the lock can see the updates to the lock and keep retrying as long as the updates continue.  
Operator reading: keeps p95 response time under 1000 milliseconds

**37. THROUGHPUT**  
ADR says: There will be a natural ramp up in usage  
Operator reading: handles no more than 6,000 requests per minute
