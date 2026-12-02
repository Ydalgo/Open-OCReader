# ADR-005: RAG Hibrido AST + SQLite WAL y Selector Estricto de Documentos `[DOC-N]`

> **Regla Fundamental:** Explica como funciona la indexacion documental sin limite de paginas, la cache SQLite WAL por SHA-256 y el aislamiento estricto por documentos marcados y menciones `[DOC-N]`.

## 1. Identificacion del componente

- **Nombre:** Motor RAG Hibrido (AST + BM25 + BGE-M3 RRF) y Chat Multi-Documento con Selector
- **Identificador:** `ADR-005`
- **Version:** `2.0`
- **Fecha de creacion:** `2026-11-19`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/ai/doc_tree.py`, `src/open_ocreader/ai/doc_cache.py`, `src/open_ocreader/ai/multi_doc_chat.py`, `src/open_ocreader/formats/conversation_exporter.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
1. Los LLMs locales tienen ventana de contexto limitada (`n_ctx = 4096..8192`), insuficiente para PDFs o libros Excel extensos.
2. En sesiones con varios documentos cargados (`[DOC-1]`, `[DOC-2]`, ...), si el usuario preguntaba por `[DOC-1]` o queria centrarse en un subconjunto, el motor seguia recuperando nodos de todos los documentos cargados.

**¿Por que es necesario?**
Evitar desbordamientos de contexto, respuestas lentas y contaminacion cruzada entre documentos no seleccionados.

**Objetivo principal:**
Indexar cada documento en un Arbol AST jerarquico persistido en SQLite WAL (`cache/doc_ast_cache.db`) y garantizar que cada consulta atienda **unicamente** a los documentos marcados en la UI y/o citados explicitamente como `[DOC-N]`.

## 3. Analisis de alternativas y decisiones

**Soluciones consideradas:**
1. **Enviar texto completo truncado al LLM:** Pierde el 80 % de documentos largos y no escala a multiples archivos.
2. **Base vectorial externa (Chroma/Qdrant/FAISS):** Anade dependencias pesadas y procesos adicionales.
3. **Arbol AST + BM25Okapi + Embeddings `BGE-M3` en SQLite WAL comprimida (`zstd`/`zlib`) + filtrado `selected_paths` / `[DOC-N]`:** Cero servicios externos, re-apertura en milisegundos por SHA-256 y control exacto de alcance.

**Solucion elegida:**
Alternativa 3 (arquitectura adaptada de `GuarIdA` y ampliada en v0.3.2 con `selected_paths` y parser de `[DOC-N]`).

## 4. Funcionamiento interno

1. **Indexacion:** `DocumentIndexCache.get(path, mode_key="chat_smart")` busca `{sha256}:{mode_key}` en `cache/doc_ast_cache.db`. Si no existe, extrae texto (`DocumentLoader.extract_text_smart`), construye `ArbolNodosDocumento`, vectoriza nodos hoja con `BGE-M3` si esta activo y guarda comprimido (`zstd` o `zlib`).
2. **Filtrado de alcance en `MultiDocumentChat.ask(..., selected_paths=...)`:**
   - Filtra `self.documents` al subconjunto marcado en `selected_paths`.
   - Detecta menciones explicitas `re.findall(r"\[?\bDOC[-_\s]?(\d+)\b\]?", question, re.IGNORECASE)` y, si coinciden con IDs activos, restringe `target_docs` exclusivamente a esos `DOC-N`.
   - Inyecta `ACTIVE SCOPE FOR THIS QUESTION ONLY: ...` e instruye al LLM a ignorar hechos de turnos previos pertenecientes a otros documentos.

## 5. Algoritmos y logica de decision

Ver ficha detallada [`rag_hibrido_ast_rrf.md`](../ALGORITMOS/rag_hibrido_ast_rrf.md) con formulas exactas de `IndiceBM25Doc` (`k1=1.5, b=0.75`), similitud coseno BLAS `float32`, RRF (`k_rrf=60.0`, peso vectorial `1.35`) y compresion BPE (`minificar_texto_bpe`).

## 6. Eleccion tecnologica

- **SQLite 3 en modo WAL (`PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL;`)**: concurrencia segura sin bloqueos.
- **`zlib` / `zstandard` + `numpy`**: compresion 75-85 % en disco y producto escalar rapido en RAM.

## 7. Seguridad, rendimiento y mantenimiento

- **Seguridad:** `sanitize_llm_input()` neutraliza delimitadores de prompt injection antes de enviar extractos al modelo; `cache/` aislado de git.
- **Rendimiento:** `top_k = 6` si hay 1 documento objetivo o `top_k = 4` por documento si hay varios; tope `MAX_CONTEXT_CHARS = 8800`.

## 8. Integracion y pruebas

- Verificado con `MultiDocumentChat` simulado sobre `.xlsx` (`DOC-1`) y `.docx` (`DOC-2`): tanto con `selected_paths=[xlsx]` como con ambos marcados + pregunta `"Según [DOC-1]..."`, el prompt al LLM incluyo exclusivamente extractos de `DOC-1` y cero de `DOC-2`.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-11-19 | AST + BM25/BGE-M3 RRF + SQLite WAL | Contexto ilimitado offline | Base RAG |
| 2.0 | 2026-12-02 | `selected_paths`, filtro `[DOC-N]`, `active_doc_ids` | Evitar mezcla de documentos | Aislamiento estricto |

## 10. Referencias y trazabilidad

- **Modulos relacionados:** [`rag_ast_cache_y_chat.md`](../MODULOS/rag_ast_cache_y_chat.md)
- **Algoritmos relacionados:** [`rag_hibrido_ast_rrf.md`](../ALGORITMOS/rag_hibrido_ast_rrf.md)
