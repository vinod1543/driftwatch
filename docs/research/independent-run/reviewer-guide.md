# Independent reviewer card

Open only the one HTML file sent to you. A modern browser works offline. You do not need Python or Docker. Check the code at the top against your assignment. Ask the coordinator if the file is wrong or the rule wording identifies a method. Work privately. Do not discuss answers before both reviews are returned.

1. Read the assumption, scope, quantity, direction, limit, step, persistence, freshness and minimum coverage. Open the measurement definition if needed. A condition of ≤ 5 means 5 complies.
2. Use the witness column and raw scrape times to label the telemetry. A sustained violation requires enough consecutive violating observations to span the required duration on both clocks. A single point spans zero elapsed seconds. Repeated raw times do not add elapsed time.
3. Apply the same service condition separately to the ledger. Record disagreement with telemetry. A dash is missing evidence. Never replace a missing value with zero.
4. Judge recoverability from the original readings plus retained archive, without assuming a particular lookup order or cost. Choose yes only if they can justify the definite telemetry answer. Choose no if the necessary evidence is demonstrably absent. Choose unknown if the evidence cannot establish that distinction.
5. Explain your judgment with offsets or observations. Include no personal details. Save progress before closing, then resume from that file if needed. Choose **Export completed review** after every window is complete. Return only the final JSON through your approved private channel.

**Decision guide.** A confirmed sustained violation warrants CONTRADICTED even if other parts of the window are missing. SUPPORTED requires enough fresh observations, no persistent violation and no possible hidden persistent violation. Select UNCERTAIN when you cannot justify either answer. Apply any additional evidence requirements agreed before the run.

Under the supplied check, time zero is the start of the window. Discard values with no matching raw scrape, non-advancing scrapes, pre-window or future scrapes and those older than the smaller of the staleness limit and 1.5 times the step. A gap over 1.5 steps on either clock interrupts a run. Divide accepted positions by all expected positions to check coverage. Consider whether the missing positions could complete a sustained breach. Respect the separately agreed method for judging the ledger.

The adjudicator receives a separate packet containing only disputed cases. Make a fresh judgment without seeing either original vote. Use the same return procedure.
