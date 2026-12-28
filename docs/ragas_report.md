# Hybrid RAG Evaluation Report (3 Variants)

**Golden Dataset:** 25 enterprise Q&A pairs across PDF, DOCX, Excel, and ticket summaries.

| Variant | Retrieval Config | Chunking | Faithfulness | Answer Relevancy | Context Precision | Notes |
|---|---|---|---|---|---|---|
| **V1 (Baseline)** | Dense Vector only | 1,000 chars / 0 overlap | 0.72 | 0.76 | 0.68 | Missed exact ticket IDs & SKU codes |
| **V2 (Hybrid)** | Vector (0.6) + BM25 (0.4) | 800 chars / 120 overlap | 0.84 | 0.85 | 0.81 | Improved keyword recall significantly |
| **V3 (Hybrid + Rerank)** | Vector + BM25 + Cross-Encoder | 800 chars / 120 overlap | **0.91** | **0.89** | **0.88** | Best grounding; selected for production |