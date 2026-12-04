RAG pipeline (to build in Phase 1): ingestion/ loads HR policy and SOP documents, chunks and embeds
them into Postgres (pgvector); retrieval/ does similarity search + reranking with tenant filtering.
