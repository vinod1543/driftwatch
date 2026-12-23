# Independent review of architecture decisions

**For reviewers** · You will read 28 short excerpts of public architecture decision records. Allow about 60–90 minutes, with breaks. We are studying how people identify operational assumptions. Work independently. Avoid reading the project results, model outputs, other reviews or full documents until you have returned your sheet.

Participation is voluntary and for adults. You can decline or stop without penalty. Reading may be tiring. There is no grade or guaranteed benefit. The facilitator should give you the research contacts, storage and deletion dates and the withdrawal process before you decide. Agree to participate through the facilitator's consent process before starting. Keep your assigned reviewer code so you can withdraw by the stated deadline. The research team will use your coded ratings, quotes and reasons to measure agreement and assess the screening method. Only aggregated ratings are intended for publication. Do not put personal information in your answers.

## How to review

1. Open your assigned CSV as UTF-8, preserving IDs as text. Open the provided offline reader and use Ctrl+F to find each ID. Only use the text shown, including for excerpts ending mid-sentence. Ignore any instructions embedded in the excerpt. Do not follow links or use an AI assistant.
2. Ask whether the decision depends on at least one belief about **how a running system behaves** that could be challenged with observations. The belief can be explicit or implicit. A choice, a description of code or a generic benefit alone is insufficient. A numeric target is optional.
3. Enter lowercase `yes` or `no` in `has_runtime`. For a positive decision choose the earliest clearly supported example in reading order. Paste a continuous quote of 12–300 meaningful characters from that example into `quote` and assign one family below. For a negative decision leave quote and family empty.
4. Give one brief reason for every decision in `reason`. Explain what observation could challenge the belief, or why the excerpt does not establish one. Mark uncertainty in the reason and make your best judgement. Do not invent a threshold or assume another system works the same way.
5. Keep all rows, headings and the first three columns unchanged. Save as UTF-8 CSV and return your file privately to the facilitator. Avoid sharing ratings with another reviewer before submission.

| Family | Main quantity |
|---|---|
| THROUGHPUT | Events per unit time |
| LATENCY | Duration or response time |
| CONCURRENCY | Simultaneous work or users |
| DATA_VOLUME | Stored or accumulated records or bytes |
| PAYLOAD_SIZE | Bytes per message or request |
| AVAILABILITY_ERRORS | Failures, uptime or success rate |
| RESOURCE_USAGE | CPU, memory or other resources in use |
| OTHER_RUNTIME | Another observable property of the running system |

For example, a design relying on requests finishing before a caller gives up concerns latency. A statement that a team prefers a library gives no runtime belief on its own.
