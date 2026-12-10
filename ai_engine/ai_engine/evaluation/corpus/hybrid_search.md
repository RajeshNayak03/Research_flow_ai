# Hybrid search notes

Keyword search ranks passages by exact term overlap. The BM25 function scores a passage higher when a query term is rare across the collection and frequent inside the passage, and it saturates term frequency through the parameter k1, commonly set between 1.2 and 2.0. The parameter b controls length normalisation; a value of 0.75 is a frequent default.

Dense retrieval encodes the query and each passage as vectors and compares them with cosine similarity. It finds paraphrases that share no words with the query, but it can miss exact identifiers such as product codes, gene names or error numbers.

Reciprocal rank fusion combines several ranked lists without needing comparable scores. Each document receives the sum of 1 divided by (k plus its rank) over every list it appears in. The constant k is usually 60, which keeps a single first place from dominating the fused order.

Approximate nearest neighbour indexes make dense search fast. HNSW builds a layered proximity graph; the parameter ef controls how many candidates are explored at query time, trading recall for latency.
