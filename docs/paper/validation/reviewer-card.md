# DriftWatch · Reviewer instructions

Your task is to decide what a set of CPU readings proves. Review each row independently. Use the numerical rule below, even if a different rule would be more useful for a particular server. Do not consult another reviewer, the software output or the coordinator's mapping.

1. Review the available-readings file first. The coordinator will provide the complete readings after you return your first decisions. Work on a copy. Keep the original file unchanged. Use the case ID to identify a row, since the order changes.
2. Each row covers 48 observations at five-minute intervals. The first is at minute 0, the last at minute 235. The `limit` column gives the CPU threshold for that row. A reading exactly at the limit complies. A question mark means missing. Never treat it as a zero.
3. Enter one of the three labels below in `decision`. Give a short reason in `reason_and_minutes` that someone else could verify. Preserve every numerical cell and the case ID. If the spreadsheet rounds the reading near the threshold, inspect the full underlying value before deciding.
4. Return the CSV privately to the coordinator. Record your review date, whether you previously saw the results and whether any item was ambiguous. Complete the second file independently without changing your first answers.

## Decision order

**CONTRADICTED** applies if four consecutive observed readings are strictly above the limit. Four readings at five-minute spacing cover 15 elapsed minutes. This takes priority over incomplete coverage elsewhere. Give the start and end minutes of a qualifying run.

**SUPPORTED** applies only if all three conditions hold. At least 44 of 48 positions are observed. At least one of the final two positions is observed. Every four-position interval contains at least one observed reading at or below the limit. Give the available count, latest minute and longest sequence without a known compliant reading.

**UNCERTAIN** applies in every other case. Identify the coverage shortfall, stale ending or a specific four-position interval where missing values could hide a breach.

## Practice examples

For a limit of 80, values 81, 84, 85 and 82 at minutes 20, 25, 30 and 35 prove a breach. If the minute-30 value is missing, those four positions alone cannot prove the breach. They also leave open the possibility of a breach. If the missing value instead becomes 80, that observation breaks the possible run. You still need to inspect the rest of the window before supporting the assumption.

These examples apply only to this regular five-minute CPU exercise. The PostgreSQL and irregular-clock experiments use different timing rules.
