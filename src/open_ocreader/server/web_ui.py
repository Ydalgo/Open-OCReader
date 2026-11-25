"""
Interfaz Web PWA Responsiva y Accesible 100% Offline (cero dependencias CDN)
para acceder a Open OCReader Server desde navegadores de PC, tablet o móvil Android/iOS.
"""

WEB_UI_HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="theme-color" content="#1a5fb4" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <link rel="manifest" href="/manifest.webmanifest" />
  <link rel="icon" href="/icon.png" />
  <title>Open OCReader Web — OCR e IA Documental 100% Local</title>
  <style>
    :root {
      --bg: #f4f6f9;
      --card: #ffffff;
      --fg: #181a1f;
      --muted: #525866;
      --accent: #1a5fb4;
      --accent-fg: #ffffff;
      --ok: #1b6e2e;
      --border: #cfd6e1;
      --input-bg: #ffffff;
      --focus: #1a5fb4;
      --scale: 1;
      --font-main: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      --line-h: 1.5;
      --letter-sp: normal;
    }
    [data-theme="hc-dark"] {
      --bg: #000000;
      --card: #0c0c0c;
      --fg: #ffffff;
      --muted: #ffff00;
      --accent: #00ffff;
      --accent-fg: #000000;
      --ok: #00ff66;
      --border: #00ffff;
      --input-bg: #111111;
      --focus: #ffff00;
    }
    [data-theme="dyslexia"] {
      --bg: #faf6eb;
      --card: #fffdf7;
      --fg: #1f1d1a;
      --muted: #575047;
      --accent: #0b4f6c;
      --accent-fg: #ffffff;
      --ok: #1b5e20;
      --border: #bcae8e;
      --input-bg: #fffdf7;
      --focus: #0b4f6c;
      --font-main: Verdana, Geneva, Tahoma, sans-serif;
      --line-h: 1.75;
      --letter-sp: 0.03em;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--fg);
      font-family: var(--font-main);
      font-size: calc(16px * var(--scale));
      line-height: var(--line-h);
      letter-spacing: var(--letter-sp);
      padding-bottom: 72px;
    }
    .wrap { max-width: 980px; margin: 0 auto; padding: 12px; }
    .card {
      background: var(--card);
      border: 2px solid var(--border);
      border-radius: 10px;
      padding: 14px;
      margin-bottom: 12px;
    }
    header {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
    }
    h1 { font-size: 1.3em; margin: 0; }
    .sub { color: var(--muted); font-size: 0.85em; margin-top: 2px; }
    .row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .col { display: flex; flex-direction: column; gap: 8px; }
    button, select, input[type="text"], input[type="password"] {
      font: inherit;
      color: var(--fg);
      background: var(--input-bg);
      border: 2px solid var(--border);
      border-radius: 8px;
      padding: 8px 12px;
      min-height: 44px;
    }
    button { cursor: pointer; font-weight: 600; }
    button.primary { background: var(--accent); color: var(--accent-fg); border-color: var(--accent); }
    button:focus, select:focus, input:focus, textarea:focus {
      outline: 3px solid var(--focus);
      outline-offset: 1px;
    }
    button:disabled { opacity: 0.55; cursor: wait; }
    .tabs { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
    .tab-btn[aria-selected="true"] {
      background: var(--accent);
      color: var(--accent-fg);
      border-color: var(--accent);
    }
    .panel { display: none; }
    .panel.active { display: block; }
    .pick-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-bottom: 8px;
    }
    .pick-btn {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      border: 2px dashed var(--accent);
      border-radius: 8px;
      padding: 12px;
      font-weight: 700;
      background: var(--bg);
      cursor: pointer;
      min-height: 52px;
      text-align: center;
    }
    label.chk { display: inline-flex; align-items: center; gap: 6px; min-height: 40px; cursor: pointer; }
    textarea.out {
      width: 100%;
      min-height: 210px;
      font: inherit;
      background: var(--input-bg);
      color: var(--fg);
      border: 2px solid var(--border);
      border-radius: 8px;
      padding: 10px;
      resize: vertical;
    }
    .ref-card {
      border-left: 4px solid var(--accent);
      padding: 8px 10px;
      margin-top: 8px;
      background: var(--bg);
      border-radius: 4px;
      font-size: 0.9em;
    }
    .status { font-weight: 600; color: var(--ok); margin-top: 8px; word-break: break-word; }
    .error { font-weight: 600; color: #dc2626; margin-top: 8px; word-break: break-word; }
    .pair-box {
      margin-top: 8px;
      padding: 10px;
      border: 2px solid var(--border);
      border-radius: 8px;
      background: var(--bg);
      display: none;
      word-break: break-all;
    }
    .mobile-nav {
      display: none;
      position: fixed;
      bottom: 0; left: 0; right: 0;
      background: var(--card);
      border-top: 2px solid var(--border);
      padding: 6px 8px;
      z-index: 50;
      justify-content: space-around;
      gap: 6px;
    }
    .mobile-nav button { flex: 1; min-height: 44px; font-size: 0.88em; padding: 6px; }
    @media (max-width: 680px) {
      .tabs { display: none; }
      .mobile-nav { display: flex; }
      .pick-grid { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <header>
        <div>
          <h1>Open OCReader Web</h1>
          <div class="sub">OCR, Traducción e IA Documental 100% Local (PWA Móvil / Servidor)</div>
        </div>
        <div class="row" role="toolbar" aria-label="Accesibilidad y zoom">
          <button type="button" onclick="setZoom(-0.1)" aria-label="Reducir letra">A-</button>
          <button type="button" onclick="resetZoom()" id="zoomLbl">100%</button>
          <button type="button" onclick="setZoom(0.1)" aria-label="Ampliar letra">A+</button>
          <button type="button" onclick="toggleTheme('hc-dark')">Alto Contraste</button>
          <button type="button" onclick="toggleTheme('dyslexia')">Dislexia</button>
          <button type="button" onclick="speakOut()">🔊 Leer</button>
          <button type="button" onclick="stopSpeak()">⏹️</button>
        </div>
      </header>
      <div class="row" style="margin-top:10px;">
        <label for="apiKey">🔑 Sesión / Clave API:</label>
        <input type="password" id="apiKey" placeholder="Pega la clave (o usa enlace /pair)" style="flex:1;min-width:180px;" />
        <button type="button" class="primary" onclick="loginSession()">Conectar</button>
        <button type="button" onclick="checkHealth()">Estado</button>
        <button type="button" onclick="createPairLink()">📱 Vincular Móvil</button>
      </div>
      <div id="healthStatus" class="sub" style="margin-top:6px;"></div>
      <div id="pairBox" class="pair-box">
        <strong>Enlace rápido para móvil (válido 5 min, 1 solo uso):</strong>
        <div id="pairUrlText" style="margin:6px 0;font-family:monospace;"></div>
        <button type="button" onclick="copyPairUrl()">📋 Copiar enlace</button>
      </div>
    </div>

    <div class="card">
      <div class="pick-grid">
        <button type="button" class="pick-btn" onclick="document.getElementById('camInput').click()">📷 Hacer Foto (Cámara)</button>
        <button type="button" class="pick-btn" onclick="document.getElementById('fileInput').click()">📁 Elegir PDF o Imagen</button>
      </div>
      <div id="fileName" class="sub" style="text-align:center;margin-bottom:10px;">Ningún fichero seleccionado</div>
      <input type="file" id="camInput" accept="image/*" capture="environment" style="display:none;" onchange="onFilePicked(this)" />
      <input type="file" id="fileInput" accept=".pdf,image/*" style="display:none;" onchange="onFilePicked(this)" />

      <div class="tabs" role="tablist">
        <button type="button" class="tab-btn" role="tab" aria-selected="true" onclick="showTab(0)">📄 Convertir</button>
        <button type="button" class="tab-btn" role="tab" aria-selected="false" onclick="showTab(1)">🌐 Traducir Documento</button>
        <button type="button" class="tab-btn" role="tab" aria-selected="false" onclick="showTab(2)">🧠 IA, Lectura Fácil y Preguntas</button>
      </div>

      <!-- TAB 1: CONVERTIR -->
      <div id="tab0" class="panel active col">
        <div class="row">
          <label for="convFmt">Formato:</label>
          <select id="convFmt">
            <option value="pdf">PDF Buscable (Sandwich)</option>
            <option value="pdfa">PDF/A-2b (Archivo Público)</option>
            <option value="docx">Microsoft Word (.docx)</option>
            <option value="odt">LibreOffice (.odt)</option>
            <option value="xlsx">Excel (.xlsx)</option>
            <option value="ods">Calc (.ods)</option>
            <option value="csv">CSV (.csv)</option>
            <option value="epub">eBook (.epub)</option>
            <option value="txt">Texto (.txt)</option>
            <option value="json">JSON (.json)</option>
          </select>
          <label for="convComp">Compresión:</label>
          <select id="convComp">
            <option value="high">Alta calidad</option>
            <option value="balanced">Equilibrada</option>
            <option value="compact">Máxima compresión</option>
          </select>
        </div>
        <div class="row">
          <label class="chk"><input type="checkbox" id="convForceOcr" /> Forzar OCR</label>
          <label class="chk"><input type="checkbox" id="convGray" /> Escala de grises</label>
        </div>
        <button type="button" class="primary" onclick="runConvertJob()">🚀 Convertir y Descargar</button>
      </div>

      <!-- TAB 2: TRADUCIR DOCUMENTO -->
      <div id="tab1" class="panel col">
        <div class="row">
          <label for="trSrc">Origen:</label>
          <input type="text" id="trSrc" value="auto" style="width:120px;" />
          <label for="trDst">Destino:</label>
          <input type="text" id="trDst" value="Español" style="width:150px;" />
          <label for="trFmt">Formato:</label>
          <select id="trFmt">
            <option value="docx">Word (.docx)</option>
            <option value="odt">LibreOffice (.odt)</option>
            <option value="pdf">PDF</option>
            <option value="pdfa">PDF/A-2b</option>
            <option value="epub">eBook (.epub)</option>
            <option value="txt">Texto (.txt)</option>
          </select>
        </div>
        <div class="row">
          <label class="chk"><input type="checkbox" id="trLayout" checked /> Preservar diseño original</label>
          <label class="chk"><input type="checkbox" id="trGray" /> Escala de grises</label>
          <label class="chk"><input type="checkbox" id="trHw" /> Letra manuscrita</label>
        </div>
        <button type="button" class="primary" onclick="runTranslateDocJob()">🌐 Traducir y Descargar Documento</button>
      </div>

      <!-- TAB 3: IA Y LECTURA FACIL -->
      <div id="tab2" class="panel col">
        <div class="row">
          <label for="aiLang">Idioma respuesta:</label>
          <select id="aiLang">
            <option value="es">Español</option>
            <option value="en">English</option>
            <option value="sv">Svenska</option>
            <option value="fr">Français</option>
            <option value="de">Deutsch</option>
            <option value="pt">Português</option>
            <option value="it">Italiano</option>
          </select>
          <label class="chk"><input type="checkbox" id="aiHw" /> Letra manuscrita</label>
        </div>
        <div class="row">
          <button type="button" onclick="runAiJob('transcribe', 'text')">✍️ Transcribir</button>
          <button type="button" onclick="runAiJob('summarize', 'summary')">📝 Resumir</button>
          <button type="button" onclick="runAiJob('easy_read', 'easy_read')">♿ Lectura Fácil</button>
          <button type="button" onclick="runAiJob('anonymize', 'anonymized_text')">🔒 Anonimizar RGPD</button>
        </div>
        <div class="row">
          <input type="text" id="aiQ" placeholder="Pregunta directa sobre el documento..." style="flex:1;min-width:200px;" />
          <button type="button" class="primary" onclick="runAskJob(null)">💬 Preguntar</button>
        </div>
        <div class="row">
          <label for="expFmt">Exportar citas:</label>
          <select id="expFmt">
            <option value="docx">Word (.docx)</option>
            <option value="pdf">PDF</option>
            <option value="odt">LibreOffice (.odt)</option>
            <option value="epub">eBook (.epub)</option>
            <option value="md">Markdown (.md)</option>
            <option value="txt">Texto (.txt)</option>
          </select>
          <button type="button" onclick="runAskJob(document.getElementById('expFmt').value)">📥 Descargar Informe</button>
        </div>
        <textarea id="aiOut" class="out" placeholder="Aquí aparecerán las respuestas y el texto extraído..."></textarea>
        <div id="refsArea"></div>
      </div>

      <div id="opStatus" role="status" aria-live="polite"></div>
    </div>
  </div>

  <nav class="mobile-nav" aria-label="Navegación rápida móvil">
    <button type="button" class="tab-btn" aria-selected="true" onclick="showTab(0)">📄 Convertir</button>
    <button type="button" class="tab-btn" aria-selected="false" onclick="showTab(1)">🌐 Traducir</button>
    <button type="button" class="tab-btn" aria-selected="false" onclick="showTab(2)">🧠 IA / Chat</button>
  </nav>

<script>
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }

  let curScale = parseFloat(localStorage.getItem("ocr_scale") || "1");
  let curTheme = localStorage.getItem("ocr_theme") || "";
  let selectedFile = null;

  document.documentElement.style.setProperty("--scale", curScale);
  document.getElementById("zoomLbl").textContent = Math.round(curScale * 100) + "%";
  if (curTheme) document.documentElement.setAttribute("data-theme", curTheme);

  function setZoom(d) {
    curScale = Math.max(0.85, Math.min(1.8, +(curScale + d).toFixed(2)));
    localStorage.setItem("ocr_scale", curScale);
    document.documentElement.style.setProperty("--scale", curScale);
    document.getElementById("zoomLbl").textContent = Math.round(curScale * 100) + "%";
  }
  function resetZoom() { curScale = 1; setZoom(0); }
  function toggleTheme(name) {
    curTheme = (curTheme === name) ? "" : name;
    localStorage.setItem("ocr_theme", curTheme);
    if (curTheme) document.documentElement.setAttribute("data-theme", curTheme);
    else document.documentElement.removeAttribute("data-theme");
  }

  function showTab(n) {
    document.querySelectorAll(".tabs .tab-btn").forEach((b, i) => b.setAttribute("aria-selected", i === n ? "true" : "false"));
    document.querySelectorAll(".mobile-nav .tab-btn").forEach((b, i) => b.setAttribute("aria-selected", i === n ? "true" : "false"));
    document.querySelectorAll(".panel").forEach((p, i) => p.classList.toggle("active", i === n));
  }

  function authHeaders() {
    const k = document.getElementById("apiKey").value.trim();
    return k ? { "X-API-Key": k } : {};
  }

  async function loginSession() {
    const fd = new FormData();
    fd.append("api_key", document.getElementById("apiKey").value.trim());
    try {
      const r = await fetch("/api/v1/auth/session", { method: "POST", body: fd });
      if (!r.ok) throw new Error("Clave API incorrecta");
      document.getElementById("apiKey").value = "";
      setMsg("✓ Sesión segura conectada (cookie HttpOnly).", false);
      checkHealth();
    } catch (e) { setMsg("✗ " + e.message, true); }
  }

  async function createPairLink() {
    try {
      const r = await fetch("/api/v1/auth/pair-code", { method: "POST", headers: authHeaders() });
      const j = await r.json();
      if (!r.ok) throw new Error(j.detail || ("HTTP " + r.status));
      const fullUrl = window.location.origin + j.pair_path;
      document.getElementById("pairUrlText").textContent = fullUrl;
      document.getElementById("pairBox").style.display = "block";
    } catch (e) { setMsg("✗ No se pudo generar enlace: " + e.message, true); }
  }

  function copyPairUrl() {
    const txt = document.getElementById("pairUrlText").textContent;
    if (navigator.clipboard) navigator.clipboard.writeText(txt);
    setMsg("✓ Enlace de emparejamiento copiado.", false);
  }

  async function compressImageIfNeeded(file) {
    if (!file || !file.type.startsWith("image/") || file.size < 900 * 1024) return file;
    return new Promise((resolve) => {
      const img = new Image();
      const url = URL.createObjectURL(file);
      img.onload = () => {
        URL.revokeObjectURL(url);
        const maxDim = 2200;
        let w = img.width, h = img.height;
        if (w > maxDim || h > maxDim) {
          const ratio = Math.min(maxDim / w, maxDim / h);
          w = Math.round(w * ratio);
          h = Math.round(h * ratio);
        }
        const canvas = document.createElement("canvas");
        canvas.width = w; canvas.height = h;
        canvas.getContext("2d").drawImage(img, 0, 0, w, h);
        canvas.toBlob((blob) => {
          if (blob && blob.size < file.size) {
            const name = file.name.replace(/\.[^.]+$/, "") + ".jpg";
            resolve(new File([blob], name, { type: "image/jpeg" }));
          } else {
            resolve(file);
          }
        }, "image/jpeg", 0.88);
      };
      img.onerror = () => { URL.revokeObjectURL(url); resolve(file); };
      img.src = url;
    });
  }

  async function onFilePicked(inputEl) {
    const raw = inputEl.files[0];
    if (!raw) return;
    document.getElementById("fileName").textContent = "⏳ Optimizando imagen para subida rápida...";
    selectedFile = await compressImageIfNeeded(raw);
    const kb = Math.round(selectedFile.size / 1024);
    document.getElementById("fileName").textContent = `✓ ${selectedFile.name} (${kb} KB)`;
  }

  function setMsg(txt, isErr) {
    const el = document.getElementById("opStatus");
    el.className = isErr ? "error" : "status";
    el.textContent = txt;
  }

  function getPickedFile() {
    if (!selectedFile) { setMsg("Selecciona primero un PDF o haz una foto arriba.", true); return null; }
    return selectedFile;
  }

  async function checkHealth() {
    try {
      const r = await fetch("/api/v1/health", { headers: authHeaders() });
      const data = await r.json();
      const hw = data.hardware ? ` | ${data.hardware.backend.toUpperCase()} (${data.hardware.ai_tier})` : " (autentícate para ver hardware)";
      document.getElementById("healthStatus").textContent = `✓ Servidor v${data.version} activo${hw}`;
    } catch (e) {
      document.getElementById("healthStatus").textContent = "✗ Error conectando: " + e;
    }
  }

  async function downloadBlobResponse(resp, fallbackName) {
    if (!resp.ok) {
      let msg = "HTTP " + resp.status;
      try { const j = await resp.json(); msg = j.detail || msg; } catch (_) {}
      throw new Error(msg);
    }
    const cd = resp.headers.get("Content-Disposition") || "";
    const m = /filename="?([^"]+)"?/i.exec(cd);
    const fname = m ? m[1] : fallbackName;
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = fname; document.body.appendChild(a); a.click(); a.remove();
    URL.revokeObjectURL(url);
    return fname;
  }

  async function pollJobUntilDone(jobId, field, fallbackExt) {
    sessionStorage.setItem("ocr_active_job", JSON.stringify({ jobId, field, fallbackExt }));
    while (true) {
      await new Promise(r => setTimeout(r, 1200));
      const r = await fetch(`/api/v1/jobs/${jobId}`, { headers: authHeaders() });
      const j = await r.json();
      if (!r.ok) { sessionStorage.removeItem("ocr_active_job"); throw new Error(j.detail || ("HTTP " + r.status)); }
      if (j.status === "queued") {
        setMsg(`⏳ En cola (posición ${j.queue_position})...`, false);
      } else if (j.status === "running") {
        setMsg("⏳ Procesando en el servidor (puedes cambiar de pestaña sin perderlo)...", false);
      } else if (j.status === "error") {
        sessionStorage.removeItem("ocr_active_job");
        throw new Error(j.error || "Error en el trabajo");
      } else if (j.status === "done") {
        sessionStorage.removeItem("ocr_active_job");
        if (j.result_type === "file") {
          const dl = await fetch(`/api/v1/jobs/${jobId}/download`, { headers: authHeaders() });
          const fname = await downloadBlobResponse(dl, "resultado." + (fallbackExt || "pdf"));
          setMsg("✓ Descargado: " + fname, false);
        } else if (j.result_json) {
          if (field === "__ask__") {
            renderAskResult(j.result_json);
          } else {
            document.getElementById("aiOut").value = j.result_json[field] || "";
            setMsg("✓ Completado.", false);
          }
        }
        return;
      }
    }
  }

  async function submitJob(fd, field, fallbackExt) {
    const r = await fetch("/api/v1/jobs", { method: "POST", headers: authHeaders(), body: fd });
    const j = await r.json();
    if (!r.ok) throw new Error(j.detail || ("HTTP " + r.status));
    setMsg(`⏳ Trabajo encolado...`, false);
    await pollJobUntilDone(j.job_id, field, fallbackExt);
  }

  async function runConvertJob() {
    const f = getPickedFile(); if (!f) return;
    const fmt = document.getElementById("convFmt").value;
    const fd = new FormData();
    fd.append("file", f); fd.append("action", "convert");
    fd.append("format", fmt);
    fd.append("compression", document.getElementById("convComp").value);
    fd.append("force_ocr", document.getElementById("convForceOcr").checked);
    fd.append("grayscale", document.getElementById("convGray").checked);
    try { await submitJob(fd, null, fmt); } catch (e) { setMsg("✗ " + e.message, true); }
  }

  async function runTranslateDocJob() {
    const f = getPickedFile(); if (!f) return;
    const fmt = document.getElementById("trFmt").value;
    const fd = new FormData();
    fd.append("file", f); fd.append("action", "translate_doc");
    fd.append("source_lang", document.getElementById("trSrc").value);
    fd.append("target_lang", document.getElementById("trDst").value);
    fd.append("format", fmt);
    fd.append("preserve_layout", document.getElementById("trLayout").checked);
    fd.append("grayscale", document.getElementById("trGray").checked);
    fd.append("handwriting", document.getElementById("trHw").checked);
    try { await submitJob(fd, null, fmt); } catch (e) { setMsg("✗ " + e.message, true); }
  }

  async function runAiJob(action, field) {
    const f = getPickedFile(); if (!f) return;
    const fd = new FormData();
    fd.append("file", f); fd.append("action", action);
    fd.append("handwriting", document.getElementById("aiHw").checked);
    fd.append("lang", document.getElementById("aiLang").value);
    document.getElementById("refsArea").innerHTML = "";
    try { await submitJob(fd, field, null); } catch (e) { setMsg("✗ " + e.message, true); }
  }

  function renderAskResult(j) {
    document.getElementById("aiOut").value = j.answer || "";
    const area = document.getElementById("refsArea");
    area.innerHTML = "";
    (j.references || []).forEach(ref => {
      const d = document.createElement("div");
      d.className = "ref-card";
      const strong = document.createElement("strong");
      strong.textContent = `[${ref.doc_id} / ${ref.ref_id}] ${ref.file_name} — ${ref.section_path}`;
      const p = document.createElement("div");
      p.textContent = "«" + (ref.literal_text || "") + "»";
      d.appendChild(strong); d.appendChild(p); area.appendChild(d);
    });
    setMsg(`✓ Respuesta lista con ${(j.references || []).length} cita(s) literal(es).`, false);
  }

  async function runAskJob(exportFmt) {
    const f = getPickedFile(); if (!f) return;
    const q = document.getElementById("aiQ").value.trim();
    if (!q) { setMsg("Escribe una pregunta primero.", true); return; }
    const fd = new FormData();
    fd.append("file", f);
    fd.append("question", q);
    fd.append("handwriting", document.getElementById("aiHw").checked);
    fd.append("lang", document.getElementById("aiLang").value);
    if (exportFmt) {
      fd.append("export_format", exportFmt);
      setMsg("⏳ Generando informe con citas...", false);
      try {
        const r = await fetch("/api/v1/ai/ask", { method: "POST", headers: authHeaders(), body: fd });
        const outName = await downloadBlobResponse(r, "consulta_citas." + exportFmt);
        setMsg("✓ Informe exportado: " + outName, false);
      } catch (e) { setMsg("✗ " + e.message, true); }
      return;
    }
    fd.append("action", "ask");
    try { await submitJob(fd, "__ask__", null); } catch (e) { setMsg("✗ " + e.message, true); }
  }

  function speakOut() {
    if (!("speechSynthesis" in window)) { setMsg("Tu navegador no soporta lectura por voz.", true); return; }
    window.speechSynthesis.cancel();
    const txt = document.getElementById("aiOut").value.trim() || document.getElementById("opStatus").textContent;
    if (!txt) return;
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(txt));
  }
  function stopSpeak() { if ("speechSynthesis" in window) window.speechSynthesis.cancel(); }

  // Recuperar trabajo en curso si el móvil bloqueó pantalla o recargó
  window.addEventListener("load", () => {
    checkHealth();
    const saved = sessionStorage.getItem("ocr_active_job");
    if (saved) {
      try {
        const { jobId, field, fallbackExt } = JSON.parse(saved);
        if (jobId) pollJobUntilDone(jobId, field, fallbackExt).catch(e => setMsg("✗ " + e.message, true));
      } catch (_) {}
    }
  });
</script>
</body>
</html>
"""
