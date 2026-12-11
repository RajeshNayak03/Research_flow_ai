# Citation verification notes

A citation is only useful if the cited passage actually supports the sentence it is attached to. Verification starts with cheap deterministic checks: every cited identifier must exist in the retrieved evidence, and every number in a claim, such as a sample size or a percentage, should appear in the cited text.

After the deterministic checks, a natural language inference model or a judge model labels each claim as entailed, neutral or contradicted by its evidence. Judges are fallible, so their verdicts are a signal for review rather than proof.

Citation precision is the share of citations that support their claim. Citation recall, sometimes called citation completeness, is the share of factual claims that carry at least one supporting citation. A report can score well on one and badly on the other, so both should be measured.

When a claim fails verification the system can retrieve again with a more targeted query, rewrite the claim more cautiously, or remove it and list it as a limitation. Unsupported claims must never be silently kept in the final report.
