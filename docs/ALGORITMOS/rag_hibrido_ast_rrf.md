# Algoritmo: RAG Hibrido AST + BM25Okapi + BGE-M3 (RRF)

## 1. Identificacion del componente

- **Nombre:** Busqueda Hibrida Reciprocal Rank Fusion sobre Arbol AST Documental
- **Identificador:** `ALG-RAG-RRF`
- **Version:** `2.0`
- **Fecha de creacion:** `2026-11-19`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/open_ocreader/ai/doc_tree.py`, `src/open_ocreader/ai/multi_doc_chat.py`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

Recuperar con precision los fragmentos mas relevantes de documentos largos o heterogeneos (PDFs, Excel, Word) combinando coincidencia exacta de terminos (codigos, NIF, importes) y similitud semantica multilingue, sin desbordar la ventana `n_ctx` y aislando los documentos marcados (`selected_paths` / `[DOC-N]`).

## 3. Analisis de alternativas y decisiones

Se eligio Reciprocal Rank Fusion (`RRF`) sobre puntuaciones brutas porque las escalas de BM25 (no acotada) y coseno (`[-1, 1]`) no son directamente comparables. Ver [`ADR-005`](../DECISIONES/ADR-005-rag-hibrido-ast-sqlite-wal-y-selector-docs.md).

## 4. Funcionamiento interno

1. `ArbolNodosDocumento.construir_desde_texto()` divide el texto en jerarquia `DOCUMENTO -> CAPITULO -> SECCION -> PARRAFO` con `max_chars_hoja = 1600`.
2. `IndiceBM25Doc` construye indice invertido en RAM (`tokenizar_texto` con normalizacion NFKD sin tildes).
3. Si `has_embeddings` es True, `_vec_matrix` normaliza L2 en `float32` para producto escalar BLAS `np.dot(self._vec_matrix, q)`.
4. `MultiDocumentChat.ask()` filtra primero por `selected_paths` y, si detecta `[DOC-N]` en la pregunta, restringe `target_docs` a ese documento.

## 5. Algoritmos y logica de decision

- **Nombre del algoritmo:** Fusion Hibrida RRF con Boost Estructural
- **Objetivo:** Ordenar los `top_k` nodos hoja (`top_k=6` para 1 documento, `top_k=4` por doc si >1; maximo 6 candidatos finales y `MAX_CONTEXT_CHARS = 8800`).
- **Variables y parametros:**
  - `k_rrf = 60.0`
  - `BM25`: `k1 = 1.5`, `b = 0.75`
  - `pool` por rama: `top_k * 4`
- **Ponderaciones y formula exacta (`doc_tree.py`):**
  Para cada nodo hoja `i`:
  - **Ranking lexico BM25 (posicion `r_bm25` 1-based):** `score[i] += 1.0 / (60.0 + r_bm25)`
  - **Ranking denso BGE-M3 (posicion `r_vec` 1-based):** `score[i] += 1.35 / (60.0 + r_vec)`
  - **Boost por solapamiento de simbolos (`solap = |tokens_q ∩ nodo.simbolos|`):** `score[i] += min(0.025, 0.004 * solap)`
  - **Boost por coincidencia en titulo del nodo:** `+0.015` si `tokens_q ∩ tokenizar_texto(nodo.titulo)`
  - **Boost ligero de cabecera inicial (`idx == 0`):** `+0.003`
- **Orden de ejecucion:** Filtro de alcance -> BM25 -> Vectorial BLAS -> Boosts -> Ordenacion `(-score, orden)` -> `minificar_texto_bpe()`.
- **Ejemplo practico:** Si un nodo aparece en rango `1` en BGE-M3 (`1.35/61 = 0.02213`), rango `2` en BM25 (`1.0/62 = 0.01613`) y coincide con el titulo (`+0.015`) y 2 simbolos (`+0.008`), su score final es `0.06126`.
- **Casos especiales:** Si falla el servidor de embeddings (`embed_texts` devuelve `None`), `RRF` degrada limpiamente a BM25 + Boost estructural sin error.
- **Limitaciones conocidas:** Si un nodo de tabla supera 1600 caracteres se parte respetando saltos de linea; por eso `office_loader.py` repite cabeceras cada 60 filas.

## 6. Eleccion tecnologica

- `numpy` (`float32` BLAS), `unicodedata` (normalizacion sin acentos), `re`.

## 7. Seguridad, rendimiento y mantenimiento

- Complejidad: `< 1 ms` en BM25 + `< 0.5 ms` en `np.dot` para documentos tipicos.
- `sanitize_llm_input()` aplicado al contexto ensamblado.

## 8. Integracion y pruebas

- Validado en `MultiDocumentChat` aislando `DOC-1` (`ventas_2026.xlsx`) frente a `DOC-2` (`contrato.docx`).

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-11-19 | AST + BM25 + BGE-M3 RRF | Contexto ilimitado | Precision hibrida |
| 2.0 | 2026-12-02 | Alcance estricto `selected_paths` y `[DOC-N]` | Consultas selectivas | Cero fugas entre docs |

## 10. Referencias y trazabilidad

- **ADRs:** [`ADR-005`](../DECISIONES/ADR-005-rag-hibrido-ast-sqlite-wal-y-selector-docs.md)
- **Modulos:** [`rag_ast_cache_y_chat.md`](../MODULOS/rag_ast_cache_y_chat.md)
