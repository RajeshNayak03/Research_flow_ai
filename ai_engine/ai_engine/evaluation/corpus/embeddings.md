# Embedding model notes

An embedding model maps text to a fixed-length vector so that passages with similar meaning end up close together. Bi-encoders such as BGE or E5 are trained with contrastive learning: a query is pulled towards its matching passage and pushed away from in-batch negatives, and hard negatives mined from a first-stage retriever make the training signal much stronger.

Vectors are usually normalised to unit length, so the dot product and cosine similarity give the same ranking. BGE-M3 produces 1024-dimensional dense vectors, accepts inputs of up to 8192 tokens and supports more than 100 languages, which lets one index serve queries written in a different language from the documents.

Some embedding models expect an instruction prefix on the query side only, for example asking the model to represent the sentence for searching relevant passages. Forgetting the prefix on queries, or adding it to documents, quietly lowers retrieval quality.

An index must only hold vectors from one model and one version. Mixing vectors from two models in the same collection makes similarity scores meaningless, so a model upgrade requires re-embedding the whole corpus into a new collection and switching over once it is complete.
