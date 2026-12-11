# Agentic retrieval notes

Classic retrieval-augmented generation retrieves once and answers. Agentic RAG lets a planner decide what to search for, inspect the results and search again when the evidence is thin. LangGraph models such a workflow as a state machine whose nodes read and update a shared state object.

Corrective RAG grades the retrieved passages before generation. When the grader finds them irrelevant or ambiguous, the system rewrites the query or falls back to another source, such as web or academic search, instead of answering from weak evidence.

Every loop costs latency and tokens, so agent workflows need hard limits: a maximum number of retrieval rounds, a recursion limit on the graph and a budget for model calls. When the limit is reached the system should report insufficient evidence rather than keep searching.

Human-in-the-loop checkpoints pause the graph before expensive or risky steps. A common example is showing the research plan to the user for approval before any searching starts, then resuming from the saved state once the plan is accepted or edited.
