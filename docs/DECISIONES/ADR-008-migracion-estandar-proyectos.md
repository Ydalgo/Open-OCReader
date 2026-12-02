# ADR-008: Migracion al Estandar de Estructura de Proyectos (`estandar-proyectos`)

## 1. Identificacion del componente

- **Nombre:** Estandarizacion de estructura de carpetas y rutas del repositorio
- **Identificador:** `ADR-008`
- **Version:** `1.0`
- **Fecha de creacion:** `2026-12-02`
- **Ultima modificacion:** `2026-12-02`
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `docs/DECISIONES/ADR-008-migracion-estandar-proyectos.md`
- **Responsable:** Ydalgo / Equipo Open OCReader

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
El repositorio mantenia carpetas heredadas en la raiz (`scripts/`, `deploy/`, `ico/`, `samples/`, `bin/`, `models/`, `cache/`, `logs/`, `config/`, `offline_repo/`) mezclando herramientas, recursos versionados, datos locales efimeros y compilaciones en `dist/`, ademas de carecer de una suite `unittest` permanente en `tests/`.

**Objetivo principal:**
Alinear `Open OCReader` con el estandar global `estandar-proyectos`, separando de forma explicita el codigo versionado (`src/`, `tests/`, `herramientas/`, `recursos/`, `docs/`) de los artefactos locales no versionados (`runtime/`, `binarios/`, `datos/`, `compilaciones/`).

## 3. Analisis de alternativas y decisiones

| Opcion | Descripcion | Ventajas | Desventajas | Decision |
| :--- | :--- | :--- | :--- | :--- |
| **A: Mantener estructura heredada** | Conservar `scripts/`, `ico/`, `bin/`, `models/`, `cache/`, `logs/` | Cero cambios en lanzadores | Diverge del estandar global y mezcla artefactos en la raiz | Descartada |
| **B: Migracion estricta sin fallback** | Mover carpetas y eliminar soporte a rutas antiguas | Codigo mas corto | Romperia instalaciones MSI o portables previas con `bin/` o `models/` | Descartada |
| **C: Migracion completa con fallback en `paths.py`** | Migrar carpetas al estandar y mantener respaldo de lectura en `paths.py` / `gui_common.py` | 100 % conforme con `estandar-proyectos` y retrocompatible | Requiere actualizar `.bat`, `.sh`, `.spec`, Docker y CI/CD | **Elegida** |

## 4. Funcionamiento interno

1. **Zonas versionadas en raiz:**
   - `src/`: codigo fuente Python sin cambios de raiz de paquete.
   - `tests/`: suite permanente `unittest` (`test_paths_and_startup.py`, `test_office_and_chat.py`, `test_ai_detector.py`).
   - `herramientas/`: antiguos `scripts/` y `deploy/` (`windows/`, `linux/`, `deploy/`, `generate_sbom.py`).
   - `recursos/`: antiguos `ico/` y `samples/` (`recursos/ico/`, `recursos/samples/`).
   - `docs/`: documentacion estandar bajo `estandar-documentacion`.
2. **Zonas locales ignoradas en `.gitignore`:**
   - `runtime/`: interprete portable (`runtime/python/`).
   - `binarios/`: ejecutables externos (`llama.cpp`).
   - `datos/`: `modelos/`, `cache/`, `logs/`, `config/`, `offline_repo/`.
   - `compilaciones/`: artefactos finales listos para GitHub Releases (`Portable` y `Enterprise_Kit`), manteniendo `dist/` y `build/` como temporales de empaquetado.
3. **Resolucion retrocompatible:** `src/open_ocreader/paths.py`, `logger.py`, `doc_cache.py`, `runtime_manager.py` y `gui_common.py` priorizan las rutas estandar y conservan fallback de lectura si una instalacion previa ya almaceno activos en `bin/`, `models/` o `ico/`.

## 5. Algoritmos y logica de decision

`resolve_asset_dir(folder_name)` evalua en orden:
1. Variable de entorno `OPEN_OCREADER_DATA_DIR`.
2. Ruta primaria estandar (`binarios/` o `datos/modelos/`) y ruta heredada (`bin/` o `models/`) bajo `<app_base_dir>` o su padre cuando se ejecuta desde `dist/` o `compilaciones/`.
3. Ruta compartida de maquina en `%PROGRAMDATA%\Open OCReader\` (primaria y heredada).
4. Si `<app_base_dir>` es escribible, devuelve la ruta primaria estandar; en caso contrario usa `%LOCALAPPDATA%\Open OCReader\`.

## 6. Eleccion tecnologica

- `.gitignore` y `.dockerignore` alineados con `gitignore.template` de `estandar-proyectos`.
- `unittest` de la biblioteca estandar Python 3.12 para `tests/`.
- `PyInstaller` / `Nuitka` / `WiX Toolset v5` depositando paquetes de release en `compilaciones/`.

## 7. Seguridad, rendimiento y mantenimiento

- **Seguridad:** `.gitignore` bloquea `runtime/`, `binarios/`, `datos/`, `compilaciones/`, `dist/`, `build/`, `*.db`, `*.sqlite*`, `*.log`, `.env*`, `*.pem`, `*.key` y credenciales.
- **Mantenimiento:** Toda la logica de rutas queda centralizada en `src/open_ocreader/paths.py`, facilitando auditorias futuras.

## 8. Casos especiales y limitaciones

- En instalaciones Docker existentes que monten volumenes antiguos (`./models`, `./config`), el usuario debe actualizar su `docker-compose.yml` o mover las carpetas locales a `./datos/modelos` y `./datos/config`.
- Los lanzadores `.bat` en raiz y `ocreader-ctl.sh` permanecen en raiz como puntos de entrada de usuario final, delegando los scripts tecnicos a `herramientas/`.

## 9. Pruebas y verificacion

- Compilacion estatica (`py_compile`) sobre todos los modulos y scripts de `herramientas/` con salida 0.
- Suite `python -m unittest discover -s tests -v`: 7/7 pruebas superadas (`test_paths_and_startup.py`, `test_office_and_chat.py`, `test_ai_detector.py`).
- Comprobacion de `git status --short`: ninguna carpeta local (`runtime/`, `binarios/`, `datos/`, `compilaciones/`) aparece pendiente de seguimiento.

## 10. Historial de cambios y referencias

- **2026-12-02:** Creacion de ADR-008 y ejecucion completa de la migracion a `estandar-proyectos`.
- Referencias: [`AGENTS.md`](../../AGENTS.md), [`docs/ARQUITECTURA.md`](../ARQUITECTURA.md), [`docs/PRUEBAS/estrategia_pruebas.md`](../PRUEBAS/estrategia_pruebas.md).
