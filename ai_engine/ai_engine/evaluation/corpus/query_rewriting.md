# Query rewriting notes

Users often type short or ambiguous questions. Query rewriting asks a language model to produce a few alternative phrasings, and retrieval runs once per phrasing before the result lists are fused. Multi-query retrieval of this kind raises recall because each wording reaches different passages.

Query decomposition splits a compound question into simpler sub-questions, for example separating "compare the methods and the datasets of these two papers" into one question about methods and one about datasets. Each sub-question is answered from its own evidence and the parts are combined at the end.

HyDE, short for hypothetical document embeddings, asks the model to write an imagined answer and embeds that text instead of the question, because an answer looks more like the target passage than a question does. The generated text may contain invented facts, so it can guide the search but must never be shown or cited as evidence.

Rewrites should be checked against the original intent. The final reranking step is best done against the user's original question so that a drifting rewrite cannot promote passages about a different topic.
