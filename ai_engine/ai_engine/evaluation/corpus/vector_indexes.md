# Vector index notes

Exact nearest neighbour search compares the query with every stored vector, which is accurate but grows linearly with the collection. Approximate indexes give up a little accuracy for large speed gains.

IVF indexes cluster the vectors with k-means and only scan the few clusters closest to the query; the nprobe setting decides how many clusters are visited. Product quantization compresses each vector into short codes by splitting it into sub-vectors and replacing each with the id of its nearest centroid, cutting memory use by an order of magnitude at some cost in accuracy.

Qdrant stores a payload next to every point and can filter on payload fields during the graph search rather than afterwards. Filtering inside the search matters for multi-tenant systems: applying a tenant filter only after retrieving the top results can return too few results, or in a buggy implementation leak another tenant's passages.

An embedded vector database runs inside the application process and keeps its files on local disk, so it needs no separate server. The trade-off is that only one process can open the storage at a time.
