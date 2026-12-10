# Reranking notes

A bi-encoder embeds the query and the passage separately, so passage vectors can be computed once and stored. A cross-encoder instead reads the query and the passage together in one forward pass and outputs a single relevance score. Cross-encoders are more accurate but too slow to run over a whole collection, so they are applied only to the top candidates returned by a first-stage retriever.

A typical funnel retrieves about one hundred candidates, fuses them, reranks the top twenty with a cross-encoder and keeps eight passages for the answer prompt. These numbers are starting points to tune, not fixed rules.

Rerankers output raw logits for many models. A threshold on the logit can drop passages that are clearly irrelevant, which lets the system answer that it found insufficient evidence instead of forcing an answer from weak context.
