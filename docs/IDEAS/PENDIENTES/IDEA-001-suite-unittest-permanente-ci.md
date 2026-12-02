# IDEA-001: Suite `unittest` Permanente en `tests/` e Integracion CI

## 1. Identificacion de la idea

- **Titulo:** Suite `unittest` Permanente en `tests/` e Integracion CI
- **Identificador:** `IDEA-001`
- **Fecha de propuesta:** `2026-12-02`
- **Estado:** Pendiente
- **Prioridad estimada:** Alta
- **Area del sistema afectada:** Calidad, `tests/`, `.github/workflows/`

## 2. Origen y motivacion

**¿De donde surge la idea?**
Durante la documentacion retroactiva se constato que el repositorio no cuenta aun con un directorio `tests/` persistente.
**¿Que necesidad o mejora aborda?**
Aportar pruebas de regresion versionadas ejecutables con `unittest` antes de cada commit o compilacion MSI/EXE.

## 3. Descripcion de la propuesta

Convertir las baterias de verificacion de seguridad, `office_loader`, `MultiDocumentChat`, `AIDetector` y arranque diferido en modulos `tests/test_*.py` sin dependencias de red.

## 4. Beneficios esperados

- Deteccion automatica de regresiones en arranque, validacion de formatos y aislamiento `[DOC-N]`.

## 5. Riesgos, coste y dependencias

- Complejidad baja; requiere mocks deterministas para `llama-server` y `QT_QPA_PLATFORM=offscreen` en CI.

## 6. Alternativas o enfoques posibles

Usar `unittest` (stdlib) frente a `pytest` para no anadir dependencias extra al entorno embebido de Open OCReader.

## 7. Criterio de activacion o cierre

- **Condiciones para pasar a planificacion:** Aprobacion para crear la carpeta `tests/` en la raiz del proyecto.
- **Referencias vinculadas:** [`estrategia_pruebas.md`](../../PRUEBAS/estrategia_pruebas.md)
