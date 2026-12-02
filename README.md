<p align="center">
  <img src="ico/Open_OCReader.png" alt="Open OCReader Logo" width="140"/>
</p>

<h1 align="center">Open OCReader 📄🔍🧠</h1>

<p align="center">
  <a href="https://www.gnu.org/licenses/gpl-3.0.html"><img src="https://img.shields.io/badge/Licencia-GNU%20GPL%20v3.0-blue.svg" alt="Licencia GNU GPL v3.0"/></a>
  <img src="https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue" alt="Python"/>
  <img src="https://img.shields.io/badge/plataforma-windows%20%7C%20linux%20%7C%20macos-lightgrey" alt="Plataformas"/>
  <img src="https://img.shields.io/badge/Privacidad-100%25%20Offline-success" alt="100% Offline"/>
  <a href="docs/CUMPLIMIENTO_IA_Y_LICENCIA.md"><img src="https://img.shields.io/badge/Normativa-EU%20AI%20Act%20%7C%20RGPD%20%7C%20ENS-brightgreen" alt="Cumplimiento Normativo"/></a>
  <a href="SECURITY.md"><img src="https://img.shields.io/badge/Seguridad-Endurecida-informational" alt="Seguridad"/></a>
  <a href="https://paypal.me/ydalgo"><img src="https://img.shields.io/badge/Apoyar-PayPal-00457C?logo=paypal&logoColor=white" alt="Apoyar vía PayPal"/></a>
</p>

**Open OCReader** es una suite de código abierto, ligera, **100% local (offline)** y endurecida para la digitalización fiel de documentos, el reconocimiento de **letra manuscrita** y el análisis documental mediante Inteligencia Artificial.

> 🛡️ **Arquitectura e Ingeniería que comparto con mi otro proyecto, [GuarIdA](https://github.com/Ydalgo/GuarIdA)**:
> El motor de contexto sin límite de páginas (**Árbol de Nodos Documental AST**, **Compresión BPE**, **Búsqueda Híbrida RRF BM25 + BGE-M3**, **Persistencia Segregada SQLite WAL comprimida por SHA-256**, **Reutilización de KV Cache** y **Observación Dinámica de Hardware**) viene directamente de las investigaciones, ADRs y código de **[GuarIdA](https://github.com/Ydalgo/GuarIdA)** (*Guardián de Identidad y Asistencia con IA Local Soberana*, que aún estoy desarrollando). ¡Te invito a pasarte por allí, dejarle una ⭐ si te gusta y seguir cómo va creciendo!

---

## 📑 Índice

- [🖼️ Capturas de Pantalla](#-capturas-de-pantalla)
- [📁 Estructura del Proyecto y Scripts en Raíz](#-estructura-del-proyecto-y-scripts-en-raíz)
- [📦 ¿Qué versión descargar en GitHub? (4 Modos Claros)](#-qué-versión-descargar-en-github-4-modos-claros)
- [🌟 Arquitectura en Tres Pilares](#-arquitectura-en-tres-pilares)
- [⚖️ Cumplimiento Normativo de IA y Privacidad](#-cumplimiento-normativo-de-ia-y-privacidad-empresas-y-administración-pública)
- [🖥️ Requisitos de Hardware](#-requisitos-de-hardware-independientes-por-modo)
- [📥 Instalación y Uso según tu Sistema Operativo](#-instalación-y-uso-según-tu-sistema-operativo)
- [🌐 Modo Servidor API REST](#-modo-servidor-api-rest-para-clientes-web)
- [💻 Uso desde Terminal (CLI)](#-uso-desde-terminal-cli)
- [🛠️ Tecnologías Utilizadas, Créditos y Agradecimiento Personal](#-tecnologías-utilizadas-créditos-y-agradecimiento-personal)
- [❤️ Apoya el proyecto](#-apoya-el-proyecto)
- [📄 Licencia Libre (Copyleft) y Autoría](#-licencia-libre-copyleft-y-autoría)

---

## 🖼️ Capturas de Pantalla

| Conversión Estructural (10 Formatos y PDF/A-2b) | Traducción Fiel de Documentos a Fichero |
| :---: | :---: |
| ![Conversión Estructural](docs/screenshots/gui_conversion.png) | ![Traducción de Documentos](docs/screenshots/gui_translate.png) |

| Chat Multi-Documento con Citas (AST + BGE-M3 + Exportación) | IA Local, Manuscritos y Preguntas con Referencias Literales |
| :---: | :---: |
| ![Chat Multi-Documento](docs/screenshots/gui_chat.png) | ![IA Local y Preguntas](docs/screenshots/gui_ia.png) |

---

## 📁 Estructura del Proyecto y Scripts en Raíz

```text
Open OCReader/
├── Instalar.bat              # Instalador solvente Windows (prepara Python 3.12 embebido + deps si faltan)
├── Iniciar.bat               # Arranca la aplicación de escritorio (EXE, Python embebido o auto-instalación)
├── Iniciar_Servidor.bat      # Arranca el Servidor API REST + Web Móvil (puerto 8000)
├── Compilar_EXE.bat          # Compila Open_OCReader.exe (PyInstaller / Nuitka)
├── Crear_Portable.bat        # Genera Open_OCReader-Portable-win64.zip (todo preparado)
├── Crear_Instalador_MSI.bat  # Genera el kit empresarial offline (.msi + offline_repo/)
├── Limpiar_y_Reinstalar.bat  # Limpia cachés/builds y reinstala llama.cpp y dependencias
├── src/                      # Código fuente en Python (ocr_tool.py, ocr_server.py, open_ocreader/)
├── scripts/
│   ├── windows/              # Bootstrapper PowerShell, build_exe.py, build_portable.py, build_msi.py
│   └── linux/                # Scripts .sh de instalación, compilación y servicio systemd
├── runtime/                  # (Auto-generado) Python 3.12 embebido aislado para Windows sin Python previo
├── bin/                      # Binarios portables de llama.cpp (GPU Vulkan / Metal / CPU)
├── models/                   # Modelos GGUF locales (Qwen3-VL-4B/2B + mmproj + BGE-M3)
├── offline_repo/             # Repositorio offline (wheels, binarios, modelos y Python embebido)
├── dist/                     # Paquetes generados (Portable .zip, EXE y Enterprise Kit .msi)
├── deploy/                   # Configuración Nginx TLS 1.3 (host y Docker)
├── Dockerfile                # Imagen Docker endurecida (usuario no-root) para el servidor REST + Web
├── docker-compose.yml        # Orquestación Docker (`open-ocreader-server` + perfil opcional `tls`)
├── requirements.txt          # Dependencias completas de escritorio + servidor
├── requirements-server.txt   # Dependencias headless ligeras para servidor Linux/Docker
├── ico/                      # Icono oficial (.ico y .png)
├── samples/                  # Documentos de muestra para pruebas
├── docs/                     # Guías de instalación, cumplimiento normativo y licencia
└── SECURITY.md               # Política y controles de ciberseguridad
```

## 📦 ¿Qué versión descargar en GitHub? (4 Modos Claros)

| Opción | Qué descargar / ejecutar | Para quién es | Requisitos previos |
| :--- | :--- | :--- | :--- |
| **A. Portable (Todo preparado)** | `Open_OCReader-Portable-win64.zip` *(GitHub Releases)* | Usuarios de Windows 10/11 que quieren **descargar, descomprimir y usar** sin instalar nada | **Ninguno** (sin Python ni admin) |
| **B. Desde cero (Código fuente)** | `git clone` o `Source code (.zip)` + doble clic en **`Instalar.bat`** | Quienes quieren el código fuente o compilar sus propios paquetes | **Ninguno** (`Instalar.bat` descarga Python 3.12 embebido si no hay Python) |
| **C. Instalador `.msi` Offline** | `Open_OCReader_Enterprise_Kit.zip` *(Releases)* o **`Crear_Instalador_MSI.bat`** | Empresas, AAPP, GPO / Intune / SCCM y PCs **sin Internet** (*air-gapped*) | **Ninguno** en el PC destino |
| **D. Servidor API + Web Móvil** | **`Iniciar_Servidor.bat`** (Win), `instalar_servicio.sh` (Linux) o **`docker compose up -d`** | Uso en red local / intranet desde cualquier navegador de móvil o PC | Docker o arranque directo con script |

> 💡 **Cero dependencia de Python global**: En Windows, todos los scripts de la raíz (`Instalar.bat`, `Iniciar.bat`, `Iniciar_Servidor.bat`, `Compilar_EXE.bat`, `Crear_Portable.bat`, `Crear_Instalador_MSI.bat`) detectan automáticamente si tienes Python 3.10–3.12 y, si **no está instalado**, descargan y configuran **Python 3.12 embebido** en `runtime\python\` (o desde `offline_repo\python_embed\` si estás sin red).

---

## 🌟 Arquitectura en Tres Pilares

1. **Pilar 1: Digitalización y Conversión Universal (`RapidOCR` + Detección Inteligente PDF)**
   - **Detección página por página de PDFs ya buscables**: si un PDF ya contiene texto embebido, omite el OCR innecesario (extracción directa en milisegundos) con opción *"Forzar OCR"* si se desea re-escanear.
   - **10 formatos de salida**: **PDF Buscable (Sandwich)**, **PDF/A-2b** (estándar oficial de archivo para Administraciones Públicas), **Word (`.docx`) y OpenDocument (`.odt`) con recreación visual fiel** (conservando fondos, imágenes, colores y cuadros de texto editables), **Excel (`.xlsx`)**, **OpenDocument Calc (`.ods`)**, **CSV (`.csv`)**, **eBook EPUB 3 (`.epub`)**, **Texto (`.txt`)** y **JSON (`.json`)**.
   - **Compresión PDF y Escala de grises**: niveles *Alta calidad*, *Equilibrada* y *Máxima compresión* + conversión a blanco y negro.

2. **Pilar 2: Inteligencia Documental Local vinculada al Hardware (`llama.cpp` + `Qwen3-VL` + `BGE-M3`)**
   - **Perfiles automáticos según Hardware (`ultra_light` / `light` / `standard` / `pro`)**: mide la RAM real y la GPU (**Vulkan**, **Apple Metal** o **CPU**) para elegir automáticamente `Qwen3-VL-4B` o `Qwen3-VL-2B` (Apache 2.0), el contexto `n_ctx` seguro y activar `BGE-M3` (MIT, bajo demanda o residente) con protección anti-OOM.
   - **Árbol de Nodos AST + Búsqueda Híbrida RRF (`BGE-M3` + `BM25Okapi`) + Compresión BPE** *(inspirado en GuarIdA)*: poda el contexto de documentos largos (50–300+ páginas), recicla la **KV Cache** (`cache_prompt`) y guarda el índice en **SQLite WAL comprimido (`zstd`/`zlib`) por SHA-256**.
   - **✍️ OCR Manuscrito**, **🌐 Traducción a cualquier idioma**, **🔒 Anonimización RGPD híbrida**, **📝 Resúmenes ejecutivos Map-Reduce AST** y **💬 Preguntas (Q&A)**.

3. **Pilar 3: Herramientas PDF (`pikepdf` + `PyMuPDF` + `OpenCV`)**
   - **🔓 Desbloqueo de PDFs** (eliminación de restricciones de copia/impresión o desencriptación con contraseña autorizada; sin fuerza bruta).
   - **✍️ Borrado de firmas digitales** (campos `/Sig`, bloqueos `DocMDP` y sellos visuales).
   - **🧽 Limpieza de marcas de agua** (anotaciones `/Watermark`, capas OCG, texto específico y limpieza OpenCV en escaneos).
   - **🗜️ Optimización directa** (compresión, escala de grises y conversión a PDF/A-2b). Desactivable por política ENS con `OPEN_OCREADER_DISABLE_PDF_TOOLS=1`.

4. **♿ Accesibilidad Universal y Diseño Elástico Responsivo (`accessibility.py`)**
   - **Maquetación elástica sin recortes**: barras de herramientas fluidas multi-fila, grillas adaptativas, etiquetas de pestañas dinámicas y scroll vertical inteligente ante cualquier resolución, escala HiDPI o nivel de zoom.
   - **Accesibilidad Visual**: zoom global de toda la interfaz (`90%–180%` con `A-`/`A+`/`Ctrl++`), temas **Alto Contraste WCAG AAA (>15:1)** claro/oscuro, y **síntesis de voz 100% offline** (SAPI/PowerShell en Windows, `spd-say`/`espeak-ng` en Linux, `say` en macOS) con guía de voz y botón **`🔊 Leer`**.
   - **Accesibilidad Cognitiva y Dislexia**: tipografía amigable (`OpenDyslexic` / `Verdana` + interlineado amplio), fondo crema cálido anti-estrés visual y botón **`♿ Lectura Fácil`** en IA Local adaptado a la norma **UNE 153101 EX**.
   - **Accesibilidad Motora y Teclado**: objetivos clicables ampliados (anti-temblor), perfiles rápidos en 1 clic desde **`♿ Accesibilidad`** (`Alt+A` / `F2`) y atajos globales (`Alt+1..6`, `Ctrl+Shift+L`, `Ctrl+Shift+H`, `Ctrl+O`, `Ctrl+Enter`).

---

## ⚖️ Cumplimiento Normativo de IA y Privacidad (Empresas y Administración Pública)

**Open OCReader** ha sido diseñado bajo el principio de **privacidad y seguridad desde el diseño** para facilitar su despliegue legal en **Administraciones Públicas y empresas**:

* **🇪🇺 EU AI Act (Reglamento (UE) 2024/1689)**: Herramienta auxiliar documental de **riesgo mínimo/limitado** con separación transparente entre OCR determinista e IA generativa. Se requiere **supervisión humana (*Human-in-the-Loop*)** de toda salida generada por IA antes de su uso oficial o legal.
* **🇪🇺 RGPD y 🇪🇸 LOPDGDD**: Procesamiento **100% local (on-premise / offline)** sin transferencias internacionales de datos ni envío a servidores externos. Incluye anonimización asistida.
* **🇪🇸 Esquema Nacional de Seguridad (ENS)**: Apto para redes aisladas (*air-gapped*) con verificación criptográfica SHA-256, logs auditables y API autenticada.
* **🇺🇸 / 🌐 Estándares Internacionales (NIST AI RMF, HIPAA, CCPA/CPRA, ISO/IEC 42001)**: Arquitectura abierta, auditable y sin telemetría.

Consulta el detalle completo en **[docs/CUMPLIMIENTO_IA_Y_LICENCIA.md](docs/CUMPLIMIENTO_IA_Y_LICENCIA.md)** y la política de seguridad en **[SECURITY.md](SECURITY.md)**.

---

## 🖥️ Requisitos de Hardware (Independientes por Modo)

Como los dos pilares de **Open OCReader** funcionan de manera independiente, los requisitos dependen de si solo necesitas digitalización rápida o si además activas la IA local:

| Componente | Modo 1: Digitalización Rápida *(RapidOCR)* | Modo 2: IA Local y Manuscritos *(Qwen3-VL-4B)* |
| :--- | :--- | :--- |
| **Procesador (CPU)** | Cualquier x64 / ARM64 de 2 núcleos | Mínimo 4 núcleos / **Recomendado 8+ núcleos** |
| **Memoria RAM** | Mínimo **2 GB** / Recomendado 4 GB | Mínimo **8 GB** (~5 GB libres) / **Recomendado 16 GB** |
| **Tarjeta Gráfica (GPU)** | **No requerida** (100% CPU en ~1s/pág.) | Opcional (corre en CPU). **Recomendada GPU Vulkan** (NVIDIA/AMD/Intel ≥6 GB) o **Apple Metal** |
| **Espacio en Disco** | ~350 MB | **~4 GB adicionales** (`models/` ~2,9 GB + `bin/` ~30 MB) |
| **Conexión a Internet** | Solo para instalar | Solo en la primera descarga del modelo (luego **100% offline**) |

---

## 📥 Instalación y Uso según tu Sistema Operativo

### 🪟 Windows (Sin necesidad de tener Python instalado)

* **Opción A — Portable (Todo preparado)**:
  1. Descarga **`Open_OCReader-Portable-win64.zip`** desde **[GitHub Releases](https://github.com/Ydalgo/Open-OCReader/releases)** y descomprímelo.
  2. Haz doble clic en **`Open_OCReader.exe`** o **`Iniciar.bat`** (o **`Iniciar_Servidor.bat`** para el modo servidor).
* **Opción B — Desde el código fuente (`git clone` o `Source code.zip`)**:
  1. Haz doble clic en **`Instalar.bat`** (descarga Python 3.12 embebido en `runtime\python\` si falta e instala las dependencias).
  2. Haz doble clic en **`Iniciar.bat`** para abrir la aplicación.
  3. Opcional: ejecuta **`Compilar_EXE.bat`**, **`Crear_Portable.bat`** o **`Crear_Instalador_MSI.bat`** desde la raíz.
* **Opción C — Despliegue Empresarial Offline (`.msi`)**:
  - Ejecuta **`Crear_Instalador_MSI.bat`** para generar `dist\Open_OCReader_Enterprise_Kit\` con el `.msi` y `offline_repo\` (binarios, modelos, wheels y Python embebido).
* **Opción D — Servidor API REST + Web PWA Móvil (Docker / Red Local)**:
  - **Control en 1 comando**: usa **`Servidor_Control.bat`** (Windows) o **`./ocreader-ctl.sh {start|stop|restart|status|logs|update|key} [--https]`** (Linux).
  - **PWA Móvil con Cámara y Trabajos Asíncronos**: abre `/app` en Android/iOS (añadible a pantalla de inicio), comprime fotos automáticamente en el móvil, empareja por enlace `/pair` con cookie `HttpOnly` y conserva los trabajos en curso aunque se bloquee la pantalla.
  ```bash
  # Modo HTTP local / LAN (puerto 8000)
  docker compose up -d

  # Modo HTTPS automático con Caddy (puerto 8443 — recomendado para cámara móvil y PWA)
  docker compose --profile https up -d

  # Con GPU Vulkan (Intel/AMD) o NVIDIA en Linux:
  docker compose -f docker-compose.yml -f docker-compose.gpu-vulkan.yml up -d
  docker compose -f docker-compose.yml -f docker-compose.gpu-nvidia.yml up -d
  ```
  > 📱 **Acceso remoto seguro sin abrir puertos**: instala [Tailscale](https://tailscale.com/) en el servidor y en tu móvil para acceder por VPN cifrada desde 4G/5G con HTTPS automático.

### 🐧 Linux

```bash
git clone https://github.com/Ydalgo/Open-OCReader.git
cd Open-OCReader
chmod +x scripts/linux/*.sh
./scripts/linux/instalar.sh
./scripts/linux/iniciar.sh
```
* **Compilar binario independiente**: `./scripts/linux/compilar.sh`
* **Instalar como servicio `systemd`**: `./scripts/linux/instalar_servicio.sh`

---

## 🌐 Modo Servidor API REST (para clientes web)

> 📖 Consulta la guía completa paso a paso de puesta en marcha, puertos configurables, TLS 1.3 y variables SIEM en **[docs/GUIA_DESPLIEGUE_SERVIDOR.md](docs/GUIA_DESPLIEGUE_SERVIDOR.md)**.

```bash
# Arrancar servidor en localhost (Swagger UI en http://127.0.0.1:8000/docs)
python src/ocr_server.py --host 127.0.0.1 --port 8000

# Arrancar en red local (autogenera clave X-API-Key si no se define OPEN_OCREADER_API_KEY)
python src/ocr_server.py --host 0.0.0.0 --port 8000
```

---

## 💻 Uso desde Terminal (CLI)

```bash
# Abrir interfaz gráfica (Drag & Drop, Ctrl+V, sin consola CMD)
python src/ocr_tool.py

# Conversión estructural (PDF Sandwich, Excel, Word, TXT, JSON)
python src/ocr_tool.py samples/factura_prueba.png
python src/ocr_tool.py samples/factura_prueba.png -f xlsx

# Inteligencia Artificial local
python src/ocr_tool.py carta_manuscrita.jpg -m
python src/ocr_tool.py contrato.pdf --ai summarize
python src/ocr_tool.py manual_en.pdf --ai translate
python src/ocr_tool.py nomina.pdf --ai anonymize
python src/ocr_tool.py factura.png --ai ask --question "¿Cuál es el total?"

# Mantenimiento y actualizaciones sin desinstalar
python src/ocr_tool.py --clear-cache
python src/ocr_tool.py --clear-logs
python src/ocr_tool.py --check-update
python src/ocr_tool.py --update
```

---

## 🛠️ Tecnologías Utilizadas, Créditos y Agradecimiento Personal

> **Un mensaje mío (Ydalgo):**
> *Este proyecto no existiría sin el trabajo brutal y generoso de muchísimos desarrolladores, investigadores y comunidades de software libre de todo el mundo. Si has participado en cualquiera de estas herramientas o librerías, **te agradezco de corazón** que las compartas en abierto para que pueda construir cosas libres, privadas y útiles para cualquiera.*

### 🐍 Lenguajes y Sistemas Operativos
* **[Python](https://www.python.org/)**: Lenguaje principal que orquesta toda la aplicación (núcleo OCR, interfaz gráfica dual con **Qt 6 / `PySide6`** como motor principal y **`Tkinter`** como respaldo automático, CLI, API REST, Web Móvil, mantenimiento y gobernanza). Elegido por su claridad, ecosistema científico y portabilidad multiplataforma.
* **C / C++**: Lenguaje en el que están escritos los motores de alto rendimiento subyacentes (`llama.cpp`, `ONNX Runtime`, `OpenCV`, `PDFium`) y al que **Nuitka** compila la aplicación para distribuir ejecutables nativos rápidos y autónomos.
* **Batch / PowerShell y Bash / `systemd`**: Scripts nativos de automatización, instalación, compilación y servicios del sistema.
* **Sistemas Operativos soportados**: **Windows**, **GNU/Linux** y **macOS**, con detección automática de aceleración gráfica mediante **[Vulkan](https://www.vulkan.org/)**, **Apple Metal** o **CPU**.

### 🔍 Motor de Digitalización Estructural
* **[RapidOCR](https://github.com/RapidAI/RapidOCR) y [ONNX Runtime](https://onnxruntime.ai/)**:
  * **RapidOCR** es un motor OCR de código abierto derivado de PaddleOCR, diseñado para extraer texto con coordenadas geométricas exactas a gran velocidad en CPU sin dependencias pesadas.
  * **ONNX Runtime** (Microsoft) es el motor de inferencia multiplataforma en C++ que ejecuta los modelos neuronales de RapidOCR con optimizaciones de procesador (AVX2/SIMD).
* **Procesamiento Documental, PDF Avanzado e Imagen**:
  * **[pypdfium2](https://github.com/pypdfium2-team/pypdfium2)** (Google PDFium), **[pypdf](https://pypdf.readthedocs.io/)**, **[pikepdf](https://pikepdf.readthedocs.io/)** (basado en **[QPDF](https://qpdf.sourceforge.io/)** — MPL-2.0) y **[PyMuPDF](https://pymupdf.readthedocs.io/)** (Artifex — AGPL-3.0) para lectura rápida sin OCR, PDF/A-2b, desbloqueo, firmas y marcas de agua.
  * **[pdf2docx](https://github.com/ArtifexSoftware/pdf2docx)**, **[python-docx](https://python-docx.readthedocs.io/)** y **[openpyxl](https://openpyxl.readthedocs.io/)** para generación fiel de Word, ODT, Excel, ODS, CSV y EPUB 3.
  * **[ReportLab](https://www.reportlab.com/)**, **[OpenCV](https://opencv.org/)**, **[Pillow](https://python-pillow.org/)** y **[psutil](https://github.com/giampaolo/psutil)** para PDF Sandwich, *inpainting* de fondos, escala de grises y telemetría de hardware.

### 🧠 Motor de Inteligencia Artificial Local
* **[llama.cpp](https://github.com/ggml-org/llama.cpp)**: Extraordinario motor de inferencia en C/C++ impulsado por Georgi Gerganov y la comunidad `ggml-org`. Ejecuta tanto los modelos VLM como el servidor de embeddings en formato **GGUF** 100% en local sobre CPU, Vulkan, CUDA y Metal.
* **[Qwen3-VL-4B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF) y [Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF)** ([Qwen Team — Alibaba](https://qwenlm.github.io/), licencia **Apache 2.0**): Familia multimodal (Visión + Lenguaje) escalada automáticamente según la RAM del equipo para manuscritos, traducción, resúmenes, Q&A y anonimización RGPD.
* **[BGE-M3](https://huggingface.co/gpustack/bge-m3-GGUF)** ([BAAI — Beijing Academy of Artificial Intelligence](https://github.com/FlagOpen/FlagEmbedding), licencia **MIT**): Modelo multilingüe de embeddings de última generación utilizado para la búsqueda híbrida (Vectorial + BM25 RRF) sobre el Árbol de Nodos AST.
* **[Hugging Face](https://huggingface.co/)**: Plataforma abierta que aloja y distribuye los modelos oficiales GGUF con verificación criptográfica SHA-256.

### 🛡️ Reconocimiento Especial y Proyecto Hermano: GuarIdA

Un pilar fundamental de la arquitectura y la ingeniería de contexto de **Open OCReader** proviene directamente de las investigaciones, diseños y código desarrollados en el proyecto hermano **[GuarIdA](https://github.com/Ydalgo/GuarIdA)** (*Guardián de Identidad y Asistencia Documental con IA Local Soberana*):

* **Repositorio oficial**: **[https://github.com/Ydalgo/GuarIdA](https://github.com/Ydalgo/GuarIdA)**
* **Componentes estructurales y algoritmos transferidos desde GuarIdA**:
  1. **Árbol de Nodos Documental (AST)** (`doc_tree.py`): Descomposición jerárquica y semántica de documentos extensos (secciones, títulos, tablas y bloques OCR) con asignación de rutas de contexto, eliminando el límite de ventana de contexto del LLM.
  2. **Compresión de Vocabulario BPE y Minificación** (`chunking.py`, `doc_tree.py`): Algoritmos de condensación sintáctica para maximizar la densidad informativa por token en modelos de lenguaje pequeños (SLM) y medianos.
  3. **Recuperación Híbrida RRF (Reciprocal Rank Fusion)** (`doc_tree.py`, `multi_doc_chat.py`): Fusión calibrada de ranking léxico (`BM25Okapi`) con similitud vectorial densa (`BGE-M3`) para búsqueda precisa sin alucinaciones.
  4. **Caché Persistente en SQLite WAL con Compresión** (`doc_cache.py`): Indexación única por huella criptográfica SHA-256 del fichero, persistida en SQLite en modo WAL con compresión `zstd`/`zlib`, permitiendo reapertura instantánea de sesiones y proyectos sin reindexar.
  5. **Telemetría y Observación Dinámica de Hardware** (`hardware.py`): Diagnóstico en tiempo real de RAM, VRAM y aceleración gráfica (Vulkan/Metal/CPU) con asignación dinámica de perfiles (`ultra_light`, `light`, `standard`, `pro`) y salvaguardas contra OOM.
  6. **Reutilización de KV Cache (`cache_prompt`)**: Optimización del tiempo a primer token (TTFT) en diálogos multivuelta.

> 🌟 **¿Te interesa la Inteligencia Artificial Local, Soberana y Privada?**
> Te invito a pasarte por **[GuarIdA](https://github.com/Ydalgo/GuarIdA)**, conocer lo que estoy armando y dejarle una ⭐ si te llama la atención. Todavía está en desarrollo activo (aún no lo he terminado), pero de ahí han salido muchas de las piezas clave que hoy hacen funcionar a Open OCReader. ¡Te agradezco mucho cualquier apoyo, idea o estrella!

### 🌐 Servidor API, Compilación Nativa y Seguridad Continua
* **[FastAPI](https://fastapi.tiangolo.com/)**, **[Uvicorn](https://www.uvicorn.org/)** y **[Nginx](https://nginx.org/)**: Base del modo servidor REST endurecido, documentación interactiva Swagger UI y despliegue con cifrado **TLS 1.3** (ahora también listo en **Docker**).
* **[Nuitka](https://nuitka.net/)** y **[PyInstaller](https://pyinstaller.org/)**: Herramientas de compilación con las que empaqueto Open OCReader en ejecutables independientes para ordenadores sin Python instalado.
* **[GitHub Dependabot](https://github.com/dependabot)**: Te agradezco un montón el trabajo constante vigilando las dependencias (`requirements.txt` y `requirements.lock.txt`), avisándome de vulnerabilidades (CVEs) y preparando las actualizaciones automáticas para mantener Open OCReader siempre seguro y al día.

---

## ❤️ Apoya el proyecto

**Open OCReader** es y seguirá siendo **100% gratuito, libre (GNU GPL v3.0) y sin telemetría**. Si te ahorra tiempo en tu día a día, en tu empresa o en la Administración Pública y quieres contribuir de forma voluntaria a mantener el desarrollo del proyecto, puedes hacerlo a través de PayPal:

[![Apoyar vía PayPal](https://img.shields.io/badge/Apoyar%20el%20proyecto-PayPal-00457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/ydalgo)

También ayudas muchísimo dejando una ⭐ en el repositorio, compartiendo el proyecto o abriendo un [Issue](https://github.com/Ydalgo/Open-OCReader/issues) con mejoras o sugerencias. ¡Muchas gracias!

---

## 📄 Licencia Libre (Copyleft) y Autoría

**Open OCReader** es **Software Libre** distribuido bajo la licencia **[GNU General Public License v3.0 (GNU GPL v3.0)](https://www.gnu.org/licenses/gpl-3.0.html)**:

* **Libertad de uso**: Libre para uso personal, corporativo y en la Administración Pública.
* **Mención obligatoria**: Cualquier reproducción, distribución o trabajo derivado debe mantener el reconocimiento expreso a los autores originales.
* **Copyleft fuerte (Compartir Igual)**: Si reproduces, modificas o distribuyes una versión basada en Open OCReader, **estás obligado a publicar tu versión derivada también como código libre bajo la misma licencia GNU GPL v3.0**. No se permite cerrar el código en un producto privativo.
* **Exención de Responsabilidad sobre la IA e Integridad de Pesos**: Open OCReader integra modelos abiertos de terceros (`Qwen3-VL` y `BGE-M3`). El creador y colaboradores **NO alteran, entrenan ni modifican los pesos neuronales originales** (se ejecutan en sus versiones oficiales GGUF con verificación criptográfica SHA-256). Los autores no asumen responsabilidad alguna por las respuestas, redacciones o expresiones que pueda formular el modelo de IA. Conforme al EU AI Act, el usuario final debe revisar y validar humanamente (*Human-in-the-Loop*) toda salida antes de su uso oficial.

* **Autores**:
  * **[Ydalgo](https://github.com/Ydalgo)** — Creador y mantenedor del proyecto
  * **[Antigravity](https://deepmind.google/)** (Google DeepMind) — Asistente de arquitectura, seguridad y desarrollo
  * **[GitHub Dependabot (`dependabot[bot]`)](https://github.com/dependabot)** — Vigilancia automatizada de vulnerabilidades y mantenimiento continuo de dependencias seguras (`pip`)

* **Documentación y Colaboración**:
  * Guía de instalación: [docs/INSTALACION_Y_USO.md](docs/INSTALACION_Y_USO.md)
  * Despliegue de servidor API: [docs/GUIA_DESPLIEGUE_SERVIDOR.md](docs/GUIA_DESPLIEGUE_SERVIDOR.md)
  * Preguntas Frecuentes (FAQ): [docs/FAQ.md](docs/FAQ.md)
  * Cumplimiento IA y Licencia: [docs/CUMPLIMIENTO_IA_Y_LICENCIA.md](docs/CUMPLIMIENTO_IA_Y_LICENCIA.md)
  * Seguridad: [SECURITY.md](SECURITY.md) | Historial de cambios: [CHANGELOG.md](CHANGELOG.md)
  * ¿Quieres colaborar o reportar un fallo? Abre un [Issue](https://github.com/Ydalgo/Open-OCReader/issues) o una [Pull Request](https://github.com/Ydalgo/Open-OCReader/pulls).
