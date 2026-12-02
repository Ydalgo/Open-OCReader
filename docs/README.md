# Documentacion Tecnica — Open OCReader

> Suite 100 % local (offline / on-premise) de digitalizacion OCR, conversion ofimatica universal, RAG documental con citas verificables y deteccion de generacion por IA bajo licencia GNU GPL v3.0.
> Toda la documentacion sigue las reglas de [`AGENTS.md`](../AGENTS.md) y las plantillas de [`PLANTILLAS/`](PLANTILLAS/README.md).

---

## Mapa General de Documentacion

| Seccion | Proposito | Acceso directo |
| :--- | :--- | :--- |
| **Arquitectura Global** | Vision de capas, flujos extremo a extremo y mapa de `src/` | [`ARQUITECTURA.md`](ARQUITECTURA.md) |
| **Decisiones (ADRs)** | Por que se eligio cada arquitectura, motor y diseno | [`DECISIONES/README.md`](DECISIONES/README.md) |
| **Modulos del Sistema** | Responsabilidad, APIs publicas y funcionamiento de cada paquete | [`MODULOS/README.md`](MODULOS/README.md) |
| **Algoritmos y Heuristicas** | Formulas exactas, pesos, umbrales, ejemplos y limites | [`ALGORITMOS/README.md`](ALGORITMOS/README.md) |
| **Pruebas y Verificacion** | Estrategia, benchmarks de arranque y validaciones ejecutadas | [`PRUEBAS/estrategia_pruebas.md`](PRUEBAS/estrategia_pruebas.md) |
| **Ideas y Roadmap** | Propuestas pendientes, planificadas, implementadas y descartadas | [`IDEAS/README.md`](IDEAS/README.md) |
| **Historial de Cambios** | Evolucion cronologica consolidada (v0.1.0 a v0.3.2) | [`HISTORIAL/CHANGELOG.md`](HISTORIAL/CHANGELOG.md) |
| **Plantillas Oficiales** | Formatos obligatorios (`FICHA_TECNICA.md` y `FICHA_IDEA.md`) | [`PLANTILLAS/README.md`](PLANTILLAS/README.md) |

---

## Guias Operativas, Cumplimiento y Recursos

| Documento | Contenido |
| :--- | :--- |
| [`INSTALACION_Y_USO.md`](INSTALACION_Y_USO.md) | Instalacion en Windows/Linux/macOS, lanzadores y uso CLI/GUI |
| [`GUIA_DESPLIEGUE_SERVIDOR.md`](GUIA_DESPLIEGUE_SERVIDOR.md) | Despliegue FastAPI/Uvicorn, Docker, systemd y Nginx TLS 1.3 |
| [`CUMPLIMIENTO_IA_Y_LICENCIA.md`](CUMPLIMIENTO_IA_Y_LICENCIA.md) | EU AI Act, RGPD, ENS, licencia GNU GPL v3.0 y SHA-256 oficiales |
| [`FAQ.md`](FAQ.md) | Preguntas frecuentes de uso, hardware, modelos y privacidad |
| [`sbom_cyclonedx.json`](sbom_cyclonedx.json) | Inventario de componentes de software (SBOM CycloneDX 1.5) |
| [`screenshots/`](screenshots/gui_conversion.png) | Capturas de interfaz grafica |
