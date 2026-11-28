(() => {
  const form = document.querySelector("#upload-form");
  const input = document.querySelector("#file-input");
  const dropzone = document.querySelector("#dropzone");
  const selected = document.querySelector("#selected-file");
  const preview = document.querySelector("#preview-image");
  const fileName = document.querySelector("#file-name");
  const fileSize = document.querySelector("#file-size");
  const removeButton = document.querySelector("#remove-file");
  const analyzeButton = document.querySelector("#analyze-button");
  const buttonLabel = document.querySelector("#button-label");
  const stateBadge = document.querySelector("#result-state");
  const emptyState = document.querySelector("#empty-state");
  const loadingState = document.querySelector("#loading-state");
  const errorState = document.querySelector("#error-state");
  const resultContent = document.querySelector("#result-content");
  const resultBanner = document.querySelector("#result-banner");
  const resultSymbol = document.querySelector("#result-symbol");
  const resultKicker = document.querySelector("#result-kicker");
  const resultTitle = document.querySelector("#result-title");
  let currentFile = null;
  let previewUrl = null;

  const setVisible = (element, visible) => { element.hidden = !visible; };
  const formatBytes = (size) => size < 1024 * 1024
    ? `${Math.max(1, Math.round(size / 1024))} Ko`
    : `${(size / 1024 / 1024).toFixed(1)} Mo`;
  const percent = (value) => Number.isFinite(Number(value))
    ? `${(Number(value) * 100).toFixed(1)} %`
    : "—";
  const delay = (ms) => new Promise((resolve) => window.setTimeout(resolve, ms));

  async function readJson(response) {
    let data;
    try {
      data = await response.json();
    } catch (_error) {
      throw new Error("Le serveur a renvoyé une réponse illisible. Réessayez.");
    }
    if (!response.ok) throw new Error(data.error || "Une erreur est survenue.");
    return data;
  }

  async function waitForAnalysis(jobId) {
    const deadline = Date.now() + 5 * 60 * 1000;
    let temporaryFailures = 0;
    while (Date.now() < deadline) {
      await delay(1800);
      try {
        const response = await fetch(`/api/analyze/${encodeURIComponent(jobId)}`);
        const result = await readJson(response);
        temporaryFailures = 0;
        if (result.status !== "processing") return result;
      } catch (error) {
        temporaryFailures += 1;
        if (temporaryFailures >= 4) throw error;
        await delay(1200);
      }
    }
    throw new Error("L’analyse prend trop de temps. Réessayez dans un instant.");
  }

  function resetResult() {
    setVisible(emptyState, true);
    setVisible(loadingState, false);
    setVisible(errorState, false);
    setVisible(resultContent, false);
    stateBadge.textContent = "EN ATTENTE";
    stateBadge.className = "result-state";
  }

  function chooseFile(file) {
    if (!file) return;
    const valid = /\.(jpe?g|png|webp|bmp|tiff?)$/i.test(file.name);
    if (!valid || !file.type.startsWith("image/")) {
      showError("Format non pris en charge", "Choisissez une image JPG, PNG, WEBP, BMP ou TIFF.");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      showError("Image trop volumineuse", "La taille maximale autorisée est de 10 Mo.");
      return;
    }
    currentFile = file;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = URL.createObjectURL(file);
    preview.src = previewUrl;
    preview.alt = `Aperçu de ${file.name}`;
    fileName.textContent = file.name;
    fileSize.textContent = formatBytes(file.size);
    setVisible(selected, true);
    setVisible(dropzone, false);
    analyzeButton.disabled = false;
    resetResult();
  }

  function showError(title, message) {
    setVisible(emptyState, false);
    setVisible(loadingState, false);
    setVisible(resultContent, false);
    setVisible(errorState, true);
    document.querySelector("#error-title").textContent = title;
    document.querySelector("#error-message").textContent = message;
    stateBadge.textContent = "ERREUR";
    stateBadge.className = "result-state rejected";
  }

  function showResult(data) {
    setVisible(emptyState, false);
    setVisible(loadingState, false);
    setVisible(errorState, false);
    setVisible(resultContent, true);
    resultBanner.className = "result-banner";
    document.querySelectorAll(".document-row").forEach((row) => { row.hidden = false; });
    document.querySelector("#quality-value").textContent = data.quality === "good" ? "Bonne" : data.quality === "bad" ? "À reprendre" : "—";
    document.querySelector("#quality-confidence").textContent = percent(data.quality_confidence);
    document.querySelector("#document-type").textContent = data.document_type || "—";
    document.querySelector("#type-confidence").textContent = percent(data.document_type_confidence);
    document.querySelector("#latency").textContent = `${Number(data.latency_ms || 0).toFixed(1)} ms`;

    if (data.status === "accepted") {
      resultSymbol.textContent = "✓";
      resultKicker.textContent = "QUALITÉ SUFFISANTE";
      resultTitle.textContent = `Type estimé : ${data.document_type}`;
      stateBadge.textContent = "ANALYSE TERMINÉE";
      stateBadge.className = "result-state complete";
    } else if (data.status === "rejected") {
      resultBanner.classList.add("bad");
      resultSymbol.textContent = "↻";
      resultKicker.textContent = "QUALITÉ INSUFFISANTE";
      resultTitle.textContent = "Essayez une image plus nette";
      stateBadge.textContent = "À REPRENDRE";
      stateBadge.className = "result-state rejected";
      document.querySelectorAll(".document-row").forEach((row) => { row.hidden = true; });
    } else {
      resultBanner.classList.add("error");
      resultSymbol.textContent = "!";
      resultKicker.textContent = "RÉSULTAT INDISPONIBLE";
      resultTitle.textContent = "L’image n’a pas pu être analysée";
      stateBadge.textContent = "ERREUR";
      stateBadge.className = "result-state rejected";
      document.querySelectorAll(".document-row").forEach((row) => { row.hidden = true; });
    }
  }

  input.addEventListener("change", () => chooseFile(input.files[0]));
  dropzone.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") { event.preventDefault(); input.click(); }
  });
  ["dragenter", "dragover"].forEach((type) => dropzone.addEventListener(type, (event) => {
    event.preventDefault(); dropzone.classList.add("dragover");
  }));
  ["dragleave", "drop"].forEach((type) => dropzone.addEventListener(type, (event) => {
    event.preventDefault(); dropzone.classList.remove("dragover");
  }));
  dropzone.addEventListener("drop", (event) => chooseFile(event.dataTransfer.files[0]));

  removeButton.addEventListener("click", () => {
    currentFile = null;
    input.value = "";
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = null;
    preview.removeAttribute("src");
    setVisible(selected, false);
    setVisible(dropzone, true);
    analyzeButton.disabled = true;
    resetResult();
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!currentFile) return;
    analyzeButton.disabled = true;
    analyzeButton.classList.add("busy");
    buttonLabel.textContent = "Analyse en cours…";
    setVisible(emptyState, false);
    setVisible(errorState, false);
    setVisible(resultContent, false);
    setVisible(loadingState, true);
    stateBadge.textContent = "EN COURS";
    stateBadge.className = "result-state";
    try {
      const body = new FormData();
      body.append("file", currentFile);
      const response = await fetch("/api/analyze", { method: "POST", body });
      const result = await readJson(response);
      const finalResult = result.job_id ? await waitForAnalysis(result.job_id) : result;
      showResult(finalResult);
    } catch (error) {
      showError("Analyse impossible", error.message || "Vérifiez votre connexion et réessayez.");
    } finally {
      analyzeButton.disabled = false;
      analyzeButton.classList.remove("busy");
      buttonLabel.textContent = "Analyser l’image";
    }
  });
})();
