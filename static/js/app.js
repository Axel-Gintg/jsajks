document.addEventListener("DOMContentLoaded", () => {
  const uploadArea = document.getElementById("upload-area");
  const fileInput = document.getElementById("file-input");
  const previewArea = document.getElementById("preview-area");
  const previewImage = document.getElementById("preview-image");
  const fileName = document.getElementById("file-name");
  const changeBtn = document.getElementById("change-btn");
  const analyzeBtn = document.getElementById("analyze-btn");
  const loadingSection = document.getElementById("loading-section");
  const resultsSection = document.getElementById("results-section");
  const newAnalysisBtn = document.getElementById("new-analysis-btn");

  let selectedFile = null;

  /* ---- Upload handling ---- */
  uploadArea.addEventListener("click", () => fileInput.click());

  uploadArea.addEventListener("dragover", (e) => {
    e.preventDefault();
    uploadArea.classList.add("drag-over");
  });
  uploadArea.addEventListener("dragleave", () =>
    uploadArea.classList.remove("drag-over")
  );
  uploadArea.addEventListener("drop", (e) => {
    e.preventDefault();
    uploadArea.classList.remove("drag-over");
    if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
  });

  fileInput.addEventListener("change", () => {
    if (fileInput.files.length) handleFile(fileInput.files[0]);
  });

  changeBtn.addEventListener("click", () => {
    fileInput.value = "";
    fileInput.click();
  });

  function handleFile(file) {
    selectedFile = file;
    const reader = new FileReader();
    reader.onload = (e) => {
      previewImage.src = e.target.result;
      fileName.textContent = file.name;
      uploadArea.style.display = "none";
      previewArea.style.display = "block";
      resultsSection.style.display = "none";
    };
    reader.readAsDataURL(file);
  }

  /* ---- Analyze ---- */
  analyzeBtn.addEventListener("click", async () => {
    if (!selectedFile) return;

    previewArea.style.display = "none";
    loadingSection.style.display = "block";
    resultsSection.style.display = "none";

    const formData = new FormData();
    formData.append("image", selectedFile);

    try {
      const res = await fetch("/analyze", { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) {
        alert(data.error || "Terjadi kesalahan.");
        resetUI();
        return;
      }
      renderResults(data);
    } catch (err) {
      alert("Gagal menghubungi server: " + err.message);
      resetUI();
    }
  });

  /* ---- Render Results ---- */
  function renderResults(data) {
    loadingSection.style.display = "none";
    resultsSection.style.display = "block";

    // Score
    const score = data.overall_score;
    const scoreValue = document.getElementById("score-value");
    const scoreCircle = document.getElementById("score-circle");
    scoreValue.textContent = Math.round(score);
    scoreCircle.className = "score-circle";
    if (score >= 50) scoreCircle.classList.add("score-high");
    else if (score >= 25) scoreCircle.classList.add("score-medium");
    else scoreCircle.classList.add("score-low");

    document.getElementById("verdict-text").textContent = data.overall_verdict;
    document.getElementById("verdict-desc").textContent = data.is_suspicious
      ? "Gambar ini menunjukkan tanda-tanda manipulasi berdasarkan analisis multi-teknik."
      : "Gambar ini tidak menunjukkan tanda-tanda manipulasi yang signifikan.";

    const original = data.original;
    const a = data.analyses;

    // ELA
    setDesc("ela-desc", a.ela);
    document.getElementById("ela-original").src = original;
    document.getElementById("ela-result").src = a.ela.image;
    renderDetails("ela-details", a.ela.details);

    // Copy-Move
    setDesc("cm-desc", a.copy_move);
    document.getElementById("cm-original").src = original;
    document.getElementById("cm-result").src = a.copy_move.image;
    renderDetails("cm-details", a.copy_move.details);

    // Noise
    setDesc("noise-desc", a.noise);
    document.getElementById("noise-original").src = original;
    document.getElementById("noise-result").src = a.noise.image;
    renderDetails("noise-details", a.noise.details);

    // Metadata
    setDesc("meta-desc", a.metadata);
    renderWarnings(a.metadata.warnings || []);
    renderMetadata(a.metadata.metadata || {});

    // Activate first tab
    activateTab("ela");
  }

  function setDesc(id, analysis) {
    const el = document.getElementById(id);
    el.textContent = analysis.description;
    el.className = "analysis-desc";
    el.classList.add(analysis.is_suspicious ? "suspicious" : "ok");
  }

  function renderDetails(containerId, details) {
    const container = document.getElementById(containerId);
    container.innerHTML = "";
    for (const [key, val] of Object.entries(details)) {
      const div = document.createElement("div");
      div.className = "detail-item";
      div.innerHTML = `<span class="detail-label">${key}</span><span class="detail-value">${val}</span>`;
      container.appendChild(div);
    }
  }

  function renderWarnings(warnings) {
    const container = document.getElementById("meta-warnings");
    container.innerHTML = "";
    warnings.forEach((w) => {
      const div = document.createElement("div");
      div.className = "warning-item";
      div.innerHTML = `<span class="warning-icon">⚠️</span><span>${w}</span>`;
      container.appendChild(div);
    });
  }

  function renderMetadata(meta) {
    const container = document.getElementById("meta-table");
    container.innerHTML = "";
    for (const [key, val] of Object.entries(meta)) {
      const row = document.createElement("div");
      row.className = "meta-row";
      row.innerHTML = `<div class="meta-key">${key}</div><div class="meta-val">${val}</div>`;
      container.appendChild(row);
    }
  }

  /* ---- Tabs ---- */
  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => activateTab(tab.dataset.tab));
  });

  function activateTab(name) {
    document.querySelectorAll(".tab").forEach((t) => {
      t.classList.toggle("active", t.dataset.tab === name);
    });
    document.querySelectorAll(".tab-content").forEach((tc) => {
      tc.classList.toggle("active", tc.id === `tab-${name}`);
    });
  }

  /* ---- Reset ---- */
  newAnalysisBtn.addEventListener("click", resetUI);

  function resetUI() {
    selectedFile = null;
    fileInput.value = "";
    previewArea.style.display = "none";
    loadingSection.style.display = "none";
    resultsSection.style.display = "none";
    uploadArea.style.display = "block";
  }
});
