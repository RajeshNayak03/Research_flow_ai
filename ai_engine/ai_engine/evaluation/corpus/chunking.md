# Chunking notes

Fixed-size chunking splits text every N tokens with an overlap so that a sentence cut at a boundary still appears whole in one chunk. Starting values of 400 to 800 tokens with 50 to 100 tokens of overlap are common in retrieval-augmented generation experiments.

Chunks should not cross page boundaries when answers must cite a page number. Keeping the character offsets of each chunk inside its page lets an interface highlight the exact passage that supports a claim.

Scanned documents have no text layer. Optical character recognition must run before chunking, and its output should be flagged as uncertain because recognition errors change numbers and names.

Parent-child chunking indexes small chunks for precise matching but returns the larger parent section to the model, which gives the answer more surrounding context.
