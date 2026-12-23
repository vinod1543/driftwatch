# Selective archive recovery | Claim review and proposed analysis

20 December 2026 · Internal planning notes for the four authors and guide

**Question to freeze.** For a versioned architecture assumption whose live check abstains, how often can a policy establish an independently correct answer within a given number of archive requests and response bytes? Require the answer to follow from the observations actually purchased. Keep the original assessment and the later reassessment separately auditable.

## Prior art that limits the claim

This extends [the earlier screened register](novelty_2026-12-19/README.md). The follow-up was a targeted web and publisher search, not a new systematic census. Search terms included sequential batch testing, consecutive k-out-of-n inspection, selective monitoring, runtime verification with gaps, out-of-order streams and offline architectural verification. The review covered abstracts, introductions and relevant method descriptions. It did not reproduce the other authors' implementations.

| Prior work checked | Established capability | Consequence for our claim |
|---|---|---|
| [Tan, Xu and Nagarajan, A General Framework for Sequential Batch-Testing](https://optimization-online.org/wp-content/uploads/2024/06/sequential_batch_testing.pdf) | Grouping stochastic tests to account for setup costs, with guarantees under explicit assumptions. | Grouping and cost-aware selection already exist. Overlapping Prometheus rate windows share scrapes. Independence assumptions and approximation guarantees cannot simply be imported. |
| [Basin, Klaedtke and Zălinescu, Runtime Verification over Out-of-order Streams](https://people.inf.ethz.ch/basin/pubs/tocl19.pdf) | Three-valued reasoning over delayed, reordered or lost events. | An uncertain verdict followed by a later decision is established. Quantify the cost of actively requesting missing measurements. |
| [Ancona, Ferrando and Mascardi, Decentralized Runtime Verification with Gaps](https://ceur-ws.org/Vol-3204/paper_17.pdf) | Handling partial observability in distributed monitoring with probabilistic trace expressions. | Explicitly separate observed evidence from probability estimates. Test failure to retrieve data. |
| [Stockmann, Laux and Bodden, Using Architectural Runtime Verification for Offline Data Analysis](https://www.atlantis-press.com/journals/jase/125952843/view) | Architecture-level analysis of stored behavior and database-backed evaluation. | Connecting architecture with historical evidence has precedent. Compare against ordinary offline queries. |
| [Incremental execution of temporal graph queries over runtime models with history](https://link.springer.com/article/10.1007/s10270-021-00950-6) | Temporal monitoring, incremental processing and selective disposal of model history. | Managing history efficiently is an existing topic. State exactly what is retained and what cannot be recovered. |
| [Wu, Kumar, Bonakdarpour and Fischmeister, Reducing Monitoring Overhead](https://www.cse.msu.edu/~borzoo/Publications/13/RV/rv13.pdf) | Optimizing live monitoring by switching between event and time triggers. | Avoid claims about overall monitoring overhead based on response bodies alone. |

**Bounded finding.** I did not identify a direct evaluation in these works of the same approved ADR check, two conditional minimum evidence sets, raw-scrape timing, separate historical reassessment and matched HTTP budget comparison. A feature combination alone does not establish novelty. The candidate contribution is a reproducible account of when the minimum-evidence policy helps or loses against an ordinary range. The [earlier audit](DriftWatch-prior-art-2026-12-19.md) records related monitoring tools, patents and further overlap. No worldwide-first claim is justified.

## Proposed human-led study

This is a proposal written after the engineering checks. It has no registration or institutional approval. Those checks must not enter a new confirmatory sample.

1. **Lock the experiment.** Before new traffic, the investigators select previously unseen services and independently justified limits, workloads, outage mechanisms and archive budgets. Record the operational rationale for each budget, the code revision, the sampling unit and exclusion criteria. Include multiple replicas, cache and storage workloads, natural dropout, archive unavailability and network delay. Use a held-out policy-development split. Confirm data permissions and journal rules first.
2. **Pair on the same inputs.** For each independently sampled deployment and workload block, freeze the live readings, immutable archive snapshot, scope, approved version and clock. Keep a separate client ledger. Randomize execution order within a block. Compare grouped lookup with one range covering the gaps as the primary comparison. Keep full retrieval, ungrouped selection, earliest, nearest, guarded monitoring and abstention as controls. Include a cost-aware alternative that chooses among permissible ranges using a cost estimate frozen on development data.
3. **Blind adjudication.** Two human reviewers independently classify the complete measurement, ledger behavior and which answers the available evidence could justify. Hide method, outputs and cost during this review. Preserve uncertainty and disagreements. Document reasons, independent resolution procedure, reviewer agreement and missing references. Never discard an irrecoverable case just because a policy failed.
4. **Primary outcome.** Give a window one point only for a definite, reference-matching answer that the evidence actually licenses within both caps. Score abstention, error, missing evidence and over-budget answers as zero. Publish all eligible denominators, the recoverable-only subset, false support and false contradiction, unsupported agreements, references in conflict and correctly withheld answers. Report cost per attempted window including failures. For efficiency at equal accuracy, also show the paired subset resolved by both with its own denominator.
5. **Independence.** Compute the fraction correct for each method within each deployment block under a predeclared budget mix, then take the paired difference. Give blocks equal weight. Repeated masks, thresholds, cache arms, calls, time positions, archive probes and replicas sharing a deployment do not increase the independent sample count. If multiple blocks share a service or deployment in a way that creates dependence, aggregate at that higher level or redesign the sampling before testing. Define the target population explicitly.
6. **Decision rule.** Preselect one primary paired test. For the proposed exact two-sided sign test, compare the probability of a positive difference to one half among non-tied independent blocks. Report wins, losses, ties, the exact binomial confidence interval on the conditional win probability, and the distribution and magnitude of paired differences. This test does not estimate the mean gain. Report descriptive per-budget curves separately. A statistically detectable win rate alone cannot support a safety claim. The guide must set an operationally meaningful effect floor and tolerable error ceiling in advance. Publish negative outcomes as well.
7. **Stop at a fixed sample.** Count all prespecified independent groups, including tied groups. Do not increase the count after examining significance. If natural budgets, reviewer independence or the required deployment count cannot be obtained, limit the scope to a descriptive study. Do not treat a replay of the same service as a new site.

### Power sensitivity

The [NIST sign-test description](https://itl.nist.gov/div898/software/dataplot/refman1/auxillar/signtest.htm) motivates the exact binomial calculation. The [planning script](../../scripts/research/recovery_power.py) enumerates the two tails at a two-sided 5% level and averages over the binomial number of non-ties at a fixed total sample. This assumes independent groups with constant tie and conditional win probabilities. Values below are planning assumptions, never estimates obtained from the Docker runs.

| Independent groups | 65% wins, 25% ties | 65% wins, 50% ties | 75% wins, 25% ties | 75% wins, 50% ties |
|---|---:|---:|---:|---:|
| 24 | 18.5% | 10.9% | 50.7% | 30.7% |
| 48 | 37.5% | 23.9% | 84.0% | 63.6% |
| 96 | 69.2% | 50.2% | 99.2% | 93.5% |
| 144 | 86.5% | 69.1% | 100.0% rounded | 99.1% |

For example, 48 groups gives about 84% power only under the 75% conditional-win and 25% tie assumptions. With 50% ties this falls to about 64%. The team needs to justify a feasible design before fixing the count. No valid independent-sample significance claim follows from the current two applications.

## Publication gate

The official [JETIA policy](https://itegam-jetia.org/journal/index.php/jetia/en/generative-ai-usage-policy/index) limits generative AI use, prohibits its use for generating or manipulating research data, results and images, and requires disclosure of manuscript assistance. These notes and the AI-assisted engineering exercises are internal records. They should not be inserted into the manuscript as original human research. Obtain written guidance on whether the underlying software and prior work are eligible. The [editor inquiry draft](../paper/jetia/Research-review.md) is available for the team to review. No inquiry has been sent.

Togu Vinod, Gampa Raghini, Naveen and Harsha should document their actual design, implementation, validation and writing contributions. No role, independent verification, author consent or supervisor approval is assumed. Before submission the authors must personally conduct and verify any eligible new study, establish provenance, approve the final text, confirm the complete names, affiliations and ORCIDs, and review any required disclosures. If the journal rules preclude the project, use a compatible venue transparently.
