# Knowledge graph notes

A knowledge graph stores entities as nodes and relationships as typed edges, for example a paper that uses a method, a method evaluated on a dataset, or an author who wrote a paper. Graph queries answer multi-hop questions, such as which datasets were used by papers citing a given study, that are hard for passage retrieval alone.

Building the graph usually combines named entity recognition with relationship extraction by a language model. Extracted edges are noisy, so each edge should keep its provenance: the document, page and passage it came from, which lets a user open the source and check it.

GraphRAG builds an entity graph over the corpus, groups it into communities with a clustering algorithm such as Leiden, and writes a summary for each community. Global questions about the whole collection are then answered from the community summaries rather than from individual passages.

Neo4j is a popular graph database and is queried with Cypher, a declarative language in which patterns are drawn with parentheses for nodes and arrows for relationships.
