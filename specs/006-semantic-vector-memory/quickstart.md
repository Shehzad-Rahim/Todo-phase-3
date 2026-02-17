# Quickstart: Semantic Vector Memory

**Feature**: 006-semantic-vector-memory
**Prerequisites**: Phase 5 (AI Conversation Memory) fully operational

## Environment Setup

Add to `backend/.env`:

```bash
# Existing (unchanged)
OPENAI_API_KEY=sk-your-key-here

# New for Phase 6
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
SEMANTIC_MEMORY_TOP_K=5
```

Install new dependency:

```bash
cd backend
pip install pgvector>=0.3.0
```

## Verify pgvector

```bash
# Connect to your Neon database and enable pgvector
psql $DATABASE_URL -c "CREATE EXTENSION IF NOT EXISTS vector;"
psql $DATABASE_URL -c "SELECT extname FROM pg_extension WHERE extname = 'vector';"
# Should return: vector
```

## Start Server

```bash
cd backend
uvicorn app.main:app --reload
```

The server will auto-create the `embedding` column on the `message` table at startup.

## Test Semantic Memory

### 1. Create a conversation and send varied messages

```bash
# Get JWT token (via your auth flow)
TOKEN="your-jwt-token"

# Create conversation
CONV=$(curl -s -X POST http://localhost:8000/api/v1/conversations \
  -H "Authorization: Bearer $TOKEN" | jq -r '.conversation_id')

# Send messages on different topics
curl -s -X POST "http://localhost:8000/api/v1/conversations/$CONV/messages" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Create a task called Buy groceries"}'

curl -s -X POST "http://localhost:8000/api/v1/conversations/$CONV/messages" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Create a task called Prepare presentation for Monday"}'

curl -s -X POST "http://localhost:8000/api/v1/conversations/$CONV/messages" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Create a task called Fix the leaky faucet"}'

# Send many filler messages to push early ones out of the recent window
# (10+ messages to exceed CONVERSATION_MEMORY_WINDOW=10)

# Now reference the early topic
curl -s -X POST "http://localhost:8000/api/v1/conversations/$CONV/messages" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "What was that grocery task I created earlier?"}'
# The AI should recall "Buy groceries" via semantic retrieval even though
# it is no longer in the recent-10 window
```

### 2. Verify embeddings in database

```bash
psql $DATABASE_URL -c "
  SELECT id, role, LEFT(content, 50) AS content_preview,
    CASE WHEN embedding IS NOT NULL THEN 'YES' ELSE 'NO' END AS has_embedding
  FROM message
  WHERE conversation_id = $CONV
  ORDER BY created_at;
"
# User messages should have has_embedding=YES
# Assistant messages should have has_embedding=NO
```

### 3. Test debug endpoint

```bash
curl -s "http://localhost:8000/api/v1/conversations/$CONV/memory/debug?q=groceries" \
  -H "Authorization: Bearer $TOKEN" | jq .
# Should return retrieved_message_ids and similarity_scores
```

## Architecture Verification Checklist

- [ ] `embedding` column exists on `message` table (nullable)
- [ ] User messages have non-null embeddings after send
- [ ] Assistant messages have null embeddings
- [ ] Semantic retrieval returns relevant messages beyond the recent window
- [ ] Deduplication: messages in both semantic and recent results appear only once in context
- [ ] Embedding failure does not break the send pipeline (null embedding, fallback context)
- [ ] Cross-user similarity search returns no results from other users
- [ ] Phase 4 `/api/v1/ai/action` endpoint still works
- [ ] Phase 5 conversation endpoints still work
- [ ] Conversations without embeddings (pre-Phase 6) fall back to recent-window context
