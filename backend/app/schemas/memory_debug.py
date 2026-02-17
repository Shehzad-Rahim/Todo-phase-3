"""Schema for the semantic memory debug endpoint response."""

from pydantic import BaseModel


class MemoryDebugResponse(BaseModel):
    """Debug information about semantic retrieval for a given query.

    Matches the contract in contracts/memory-debug.yaml.
    """

    conversation_id: int
    query: str
    retrieved_message_ids: list[int]
    similarity_scores: list[float]
