# Retrieval evaluation notes

Recall at k measures the share of relevant passages that appear in the top k results. Mean reciprocal rank averages one divided by the rank of the first relevant result, so it rewards putting a relevant passage first.

Faithfulness measures whether each claim in a generated answer is supported by the passages it cites. It is usually estimated by splitting the answer into atomic claims and checking each one with a natural language inference model or a judge model, both of which can be wrong.

A benchmark should compare keyword, dense, hybrid and reranked retrieval on the same corpus and the same questions. Questions with no answer in the corpus test whether the system abstains instead of inventing a response.
