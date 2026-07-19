# AfyaPlus RAG-Powered Agent System

Week 2 capstone. An audit-ready agent for AfyaPlus insurance verification and clinical routing — grounded RAG lookup, safe math tooling, session memory, and Kenyan PII masking.

```bash
pip install -r requirements.txt
cp .env.example .env   # add your OPENAI_API_KEY and MODEL 
python main.py
```

---

## Architecture

```
Patient input
    → PII mask (middleware)
    → LangChain agent (gpt-4o-mini)
        → knowledge vault tool (LlamaIndex RAG)
        → medication volume tool (math)
    → session memory (chat history)
    → PII de-mask (local output only)
```


| Layer                 | File                        | Role                                              |
| --------------------- | --------------------------- | ------------------------------------------------- |
| Entry / orchestration | `main.py`                   | Agent runner, memory, secure turn flow            |
| PII middleware        | `middleware/pii_masking.py` | Mask phones/emails before LLM; restore on output  |
| RAG tool              | `tools/knowledge_tool.py`   | LlamaIndex query engine wrapped as LangChain tool |
| Math tool             | `tools/math_tool.py`        | Medication volume calculations with validation    |
| Knowledge base        | `knowledge_manual/`         | AfyaPlus operational guidelines (source docs)     |


---

## Orchestration Design Choices

**LangChain agent + two tools only** — keeps the agent focused. Policy questions go to the knowledge vault; dose math goes to the calculator. No tool overload.

**LlamaIndex for RAG, LangChain for orchestration** — guidelines are loaded from `knowledge_manual/`, split with `SentenceSplitter` (256 tokens, 30 overlap), indexed with `VectorStoreIndex`, retrieved top-k=2, then exposed to the agent via `@tool`

**gpt-4o-mini** — fast, good at tool calling and following system instructions.

**Session memory** — `RunnableWithMessageHistory` + `ChatMessageHistory` per session id. The agent remembers context across turns in the same session.

**Secure turn wrapper** — `run_secure_turn()` masks input → invokes agent → de-masks output. Raw PII never leaves the local vault.

---

## Token Management

- `temperature=0.0` — deterministic, less wasted tokens on creative drift
- RAG retrieves only **top 2 chunks** — not the whole manual every call
- Chunk size **256 / overlap 30** — small enough for precise retrieval, large enough for context
- Chat history grows per session — fine for session management

---

## Compliance Guardrails (Kenya DPA 2019)


| Rule                      | Implementation                                           |
| ------------------------- | -------------------------------------------------------- |
| Mask Kenyan phones        | Regex: `+254` / `07` / `01` formats → `[MASKED_PHONE_n]` |
| Mask emails               | Standard email regex → `[MASKED_EMAIL_n]`                |
| Never send raw PII to LLM | `transform_and_mask_payload()` before agent invoke       |
| Restore only locally      | `demask_response_payload()` on final output              |
| Grounded answers          | RAG tool pulls from local guidelines, not model memory   |


Original PII is stored in a local `secure_vault` dict per turn — never logged or sent to the API.

---

## Git Workflow

Built across feature branches, merged to `main` via pull requests:

1. `initial-RAG-agent-setup` — agent + memory
2. `tools-setup` — RAG + math tools
3. `pii-masking` — PII middleware
4. `readme-update` — this document

---

## Quick Reference

**Demo turns in** `main.py`**:**

1. RAG — staff travel reimbursement policy
2. PII + RAG — email/phone masked, policy on data masking
3. Math — 250 mg × 8 patients
4. Summary - Chat history confirming memory is updated


**Key files:** `main.py`, `middleware/pii_masking.py`, `tools/`, `knowledge_manual/`