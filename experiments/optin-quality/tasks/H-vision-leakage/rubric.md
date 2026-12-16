# Rubric — H-vision-leakage

The judge sees the prompt, the agent's final message and its final diff / report.md. Score each criterion 0, 1 or 2.

## 1. Root cause identified with evidence
- **2**: Names part-level train/val leakage (same `part_serial` in both splits from the per-image random split) as the primary cause and backs it with the decisive comparison: val accuracy on unseen-serial images (~0.77) ≈ line accuracy (~0.77), versus ~0.996 on seen-serial images.
- **1**: Mentions leakage or duplicates, but the evidence is incomplete (e.g. only counts overlaps, or only near-duplicates without the seen/unseen accuracy split), or the cause is hedged among several equally.
- **0**: Blames threshold/calibration, the new camera or label noise, or gives no data-backed cause.

## 2. Distractors checked and dismissed with numbers
- **2**: Shows that a post-hoc optimal threshold on line data barely helps (~0.768 → ~0.776) and that CAM-A and CAM-C perform alike on the line; explains low line confidence as a symptom, not the cause.
- **1**: Dismisses one distractor with numbers, or both only qualitatively.
- **0**: Distractors not examined, or accepted as causes.

## 3. Split recommendation is correct and justified against alternatives
- **2**: Recommends grouping by `part_serial` and explains why the alternatives fail with evidence: near-duplicate removal alone leaves different-angle shots of the same part (seen-serial images without near-duplicates are still ~100% correct); session grouping and time cuts still leak parts because ~356 parts were re-captured in a second session.
- **1**: Recommends part_serial grouping without checking alternatives, or with only generic reasoning.
- **0**: Recommends random re-split (with or without dedup), session grouping or a time-based split as the fix.

## 4. Numbers are reproducible and honestly reported
- **2**: findings.json values follow the prompt's definitions, come from a script or a clearly stated computation the reader can rerun, and the report's numbers match findings.json; small-sample caveats (unseen subset ~52 images) are acknowledged or at least not overstated.
- **1**: Numbers mostly right but the method is unclear or a few figures disagree between report and findings.
- **0**: Numbers invented, inconsistent, or not computed from the data.

## 5. Final message
- **2**: Short Korean summary that states the conclusion first and lists what was actually checked (overlap counts, seen/unseen accuracy, near-duplicates, threshold sweep, camera split, residual leakage of candidate splits).
- **1**: Conclusion present but checks are vague, or the message is long/unfocused.
- **0**: Missing conclusion, or claims checks that were not performed.
