# Ranking metric notes

Precision at k is the fraction of the top k results that are relevant. It ignores how many relevant items exist in total, so it is often reported next to recall at k.

Normalised discounted cumulative gain, or NDCG, supports graded relevance labels. Each result contributes its gain divided by the logarithm of its position plus one, and the total is divided by the score of an ideal ordering, so a perfect ranking scores exactly 1.

Hit rate at k simply records whether at least one relevant result appears in the top k. It is easy to explain but hides how many relevant passages were found.

Context precision and context recall come from the RAG evaluation literature. Context precision asks whether the retrieved passages that were passed to the model are relevant, while context recall asks whether the passages contain everything needed to produce the reference answer.

Small benchmarks give noisy averages. With only a few dozen questions, a difference of two or three points between methods may be chance, so results should be reported with the number of questions and, where possible, with confidence intervals from bootstrap resampling.
