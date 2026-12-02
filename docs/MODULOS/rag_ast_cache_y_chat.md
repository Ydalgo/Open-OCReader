# Modulo: RAG AST, Cache SQLite WAL y Chat Multi-Documento

## 1. Identificacion del componente

- **Nombre:** Arbol AST Documental, Cache SQLite WAL y Chat Multi-Documento
- **Identificador:** `MOD-RAG-CHAT`
- **Version:** `0.3.2`
- **Fecha de creacion:** `2026-11-19`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/ai/doc_tree.py`, `src/open_ocreader/ai/doc_cache.py`, `src/open_ocreader/ai/multi_doc_chat.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

Permitir chatear simultaneamente con decenas de documentos (PDF, Excel, Word, imagenes) sin desbordar el `n_ctx` del modelo, evitando re-indexar ficheros ya procesados y permitiendo consultar un subconjunto exacto de documentos marcados o citados con `[DOC-N]`.

## 3. Analisis de alternativas y decisiones

Se eligio un arbol jerarquico AST en memoria combinado con persistencia SQLite WAL comprimida por SHA-256 frente a bases vectoriales externas. Ver [`ADR-005`](../DECISIONES/ADR-005-rag-hibrido-ast-sqlite-wal-y-selector-docs.md).

## 4. Funcionamiento interno

- **`doc_tree.py`:** `ArbolNodosDocumento.construir_desde_texto()` genera nodos `DOCUMENTO -> CAPITULO -> SECCION -> PARRAFO` (`max_chars_hoja=1600`), construye `IndiceBM25Doc` y matriz vectorial normalizada `float32`; `buscar_nodos_relevantes()` aplica fusion RRF hibrida y `minificar_texto_bpe()` compacta el texto.
- **`doc_cache.py`:** `DocumentIndexCache` gestiona `cache/doc_ast_cache.db` con dos tablas SQLite:
  - `documentos_ast(cache_key TEXT PRIMARY KEY, file_sha256 TEXT, file_name TEXT, mode_key TEXT, compresion TEXT, texto_blob BLOB, arbol_blob BLOB, nodos_count INTEGER, updated_at TEXT)` con indice `idx_doc_sha`.
  - `chat_projects(name TEXT PRIMARY KEY, files_json TEXT, updated_at TEXT)`.
- **`multi_doc_chat.py`:** `MultiDocumentChat` mantiene `documents`, `history` (`MAX_HISTORY_TURNS = 4`), `turn_records` (`ChatTurnRecord` con `active_doc_ids`), `get_document_id_map()` y `ask(question, response_lang, progress_cb, selected_paths)`.

## 5. Algoritmos y logica de decision

Ver [`rag_hibrido_ast_rrf.md`](../ALGORITMOS/rag_hibrido_ast_rrf.md).

## 6. Eleccion tecnologica

- `sqlite3` (modo WAL), `zlib` / `zstandard`, `numpy`, `json`.

## 7. Seguridad, rendimiento y mantenimiento

- **Seguridad:** `sanitize_llm_input()` sobre contexto y pregunta; deduplicacion por SHA-256.
- **Rendimiento:** Compresion 75-85 % de `texto_blob` y `arbol_blob`; vectorizacion opcional redondeada a 5 decimales.

## 8. Integracion y pruebas

- Validado aislamiento estricto de `selected_paths` y deteccion `[DOC-1]` sobre documentos `.xlsx` y `.docx` reales.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 0.3.0 | 2026-11-19 | `doc_tree.py`, `doc_cache.py`, `multi_doc_chat.py` | RAG multi-documento | Escalado sin limite de paginas |
| 0.3.2 | 2026-12-02 | `selected_paths`, filtro `[DOC-N]`, `active_doc_ids` | Consultas selectivas exactas | Cero mezcla de fuentes |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-005`](../DECISIONES/ADR-005-rag-hibrido-ast-sqlite-wal-y-selector-docs.md)
- **Algoritmos:** [`rag_hibrido_ast_rrf.md`](../ALGORITMOS/rag_hibrido_ast_rrf.md)
