(() => {
  const copy = {
    ru: {
      system: "СИСТЕМА ГОТОВА", eyebrow: "КОМПЬЮТЕРНОЕ ЗРЕНИЕ / ДОКУМЕНТЫ",
      heroTitle: "Документ.<br><span>Под микроскопом.</span>",
      intro: "Два этапа анализа изображения: сначала качество, затем предполагаемый тип документа.",
      qualityStep: "КАЧЕСТВО", typeStep: "ТИП ДОКУМЕНТА", pipelineLabel: "ПОСЛЕДОВАТЕЛЬНЫЙ АНАЛИЗ",
      imageLabel: "ВХОДНОЕ ИЗОБРАЖЕНИЕ", uploadTitle: "Загрузить документ", dropTitle: "Перетащите изображение сюда",
      or: "или", browse: "выберите файл", fileLimit: "ОДНО ИЗОБРАЖЕНИЕ · ДО 10 МБ", analyze: "НАЧАТЬ АНАЛИЗ",
      privacy: "Изображение анализируется временно и удаляется после обработки.", outputLabel: "РЕЗУЛЬТАТ ОБРАБОТКИ",
      resultTitle: "Аналитическая сводка", waiting: "ОЖИДАНИЕ", emptyTitle: "Нет данных для анализа",
      emptyText: "Загрузите изображение, чтобы запустить последовательную проверку.",
      loadingTitle: "Анализ выполняется", loadingText: "Проверка качества перед определением типа документа.",
      errorTitle: "Не удалось выполнить анализ", errorText: "Проверьте изображение и попробуйте ещё раз.",
      qualityValueLabel: "Качество изображения", qualityConfidence: "Уверенность в качестве",
      typeValueLabel: "Предполагаемый тип", typeConfidence: "Уверенность в типе", processingTime: "Время обработки",
      disclaimer: "Модель оценивает изображение. Она не проверяет подлинность документа или личность владельца.",
      supported: "КЛАССЫ ДОКУМЕНТОВ", indicative: "ОЦЕНКА МОДЕЛИ", inn: "ИНН", innDesc: "Налоговый номер",
      passport: "Паспорт", passportDesc: "Документ личности", snilsDesc: "Страховой документ",
      footerProject: "УЧЕБНЫЙ ПРОЕКТ ПО КОМПЬЮТЕРНОМУ ЗРЕНИЮ", footerNote: "Результаты являются оценкой модели.",
      chooseFile: "Выберите изображение.", badFormat: "Формат не поддерживается. Используйте JPG, PNG, WEBP, BMP или TIFF.",
      tooLarge: "Размер изображения не должен превышать 10 МБ.", busy: "АНАЛИЗ ИДЁТ…", processing: "ОБРАБОТКА",
      acceptedKicker: "КАЧЕСТВО ДОСТАТОЧНОЕ", acceptedTitle: "Тип документа: {type}", completed: "ГОТОВО",
      rejectedKicker: "НИЗКОЕ КАЧЕСТВО", rejectedTitle: "Сделайте более чёткое фото", retry: "ПОВТОРИТЬ",
      unavailableKicker: "НЕТ РЕЗУЛЬТАТА", unavailableTitle: "Не удалось проанализировать изображение",
      error: "ОШИБКА", longWait: "Анализ занимает больше времени. Попробуйте ещё раз немного позже.",
      unreadable: "Сервер вернул некорректный ответ. Попробуйте ещё раз.",
      imageAlt: "Предварительный просмотр документа", remove: "Удалить изображение"
    },
    en: {
      system: "SYSTEM READY", eyebrow: "COMPUTER VISION / DOCUMENTS",
      heroTitle: "Your document.<br><span>Under the lens.</span>",
      intro: "Two image-analysis stages: image quality first, then the predicted document type.",
      qualityStep: "IMAGE QUALITY", typeStep: "DOCUMENT TYPE", pipelineLabel: "SEQUENTIAL ANALYSIS",
      imageLabel: "INPUT IMAGE", uploadTitle: "Upload a document", dropTitle: "Drop an image here",
      or: "or", browse: "choose a file", fileLimit: "ONE IMAGE · UP TO 10 MB", analyze: "START ANALYSIS",
      privacy: "The image is processed temporarily and deleted after analysis.", outputLabel: "ANALYSIS OUTPUT",
      resultTitle: "Analysis readout", waiting: "STANDBY", emptyTitle: "No image data yet",
      emptyText: "Upload an image to start the two-stage check.", loadingTitle: "Analysis in progress",
      loadingText: "Checking image quality before estimating the document type.",
      errorTitle: "Analysis could not be completed", errorText: "Check the image and try again.",
      qualityValueLabel: "Image quality", qualityConfidence: "Quality confidence",
      typeValueLabel: "Predicted document type", typeConfidence: "Type confidence", processingTime: "Processing time",
      disclaimer: "This model estimates image quality and document type. It does not verify document authenticity or identity.",
      supported: "SUPPORTED DOCUMENT CLASSES", indicative: "MODEL ESTIMATE", inn: "INN", innDesc: "Tax identification number",
      passport: "Passport", passportDesc: "Identity document", snilsDesc: "Insurance document",
      footerProject: "ACADEMIC COMPUTER VISION PROJECT", footerNote: "Results are model estimates.",
      chooseFile: "Choose an image first.", badFormat: "Unsupported format. Use JPG, PNG, WEBP, BMP, or TIFF.",
      tooLarge: "The image must be no larger than 10 MB.", busy: "ANALYZING…", processing: "PROCESSING",
      acceptedKicker: "QUALITY ACCEPTABLE", acceptedTitle: "Predicted type: {type}", completed: "COMPLETE",
      rejectedKicker: "LOW IMAGE QUALITY", rejectedTitle: "Please take a clearer photo", retry: "RETAKE IMAGE",
      unavailableKicker: "NO RESULT", unavailableTitle: "The image could not be analyzed",
      error: "ERROR", longWait: "Analysis is taking longer than expected. Please try again later.",
      unreadable: "The server returned an unreadable response. Please try again.",
      imageAlt: "Document preview", remove: "Remove image"
    }
  };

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
  const resultTitleText = document.querySelector("#result-title-text");
  let currentFile = null;
  let previewUrl = null;
  let language = localStorage.getItem("docucheck-language") === "en" ? "en" : "ru";

  const t = (key) => copy[language][key];
  const setVisible = (element, visible) => { element.hidden = !visible; };
  const delay = (ms) => new Promise((resolve) => window.setTimeout(resolve, ms));
  const number = (value, digits = 1) => new Intl.NumberFormat(language === "ru" ? "ru-RU" : "en-US", {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits
  }).format(Number(value));
  const percent = (value) => Number.isFinite(Number(value)) ? `${number(Number(value) * 100)} %` : "—";
  const documentNames = {
    INN: { ru: "ИНН", en: "INN" }, PASSPORT: { ru: "Паспорт", en: "Passport" },
    SNILS: { ru: "СНИЛС", en: "SNILS" }
  };

  function applyLanguage() {
    document.documentElement.lang = language;
    document.querySelectorAll("[data-i18n]").forEach((element) => {
      element.textContent = t(element.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-html]").forEach((element) => {
      element.innerHTML = t(element.dataset.i18nHtml);
    });
    const toggle = document.querySelector("#language-toggle");
    toggle.textContent = language === "ru" ? "EN" : "РУС";
    toggle.setAttribute("aria-label", language === "ru" ? "Switch language to English" : "Переключить язык на русский");
    preview.alt = t("imageAlt");
    removeButton.setAttribute("aria-label", t("remove"));
    document.title = language === "ru" ? "DocuCheck — Система анализа документов" : "DocuCheck — Document Analysis System";
    if (analyzeButton.classList.contains("busy")) buttonLabel.textContent = t("busy");
    if (loadingState.hidden === false) stateBadge.textContent = t("processing");
  }

  document.querySelector("#language-toggle").addEventListener("click", () => {
    language = language === "ru" ? "en" : "ru";
    localStorage.setItem("docucheck-language", language);
    applyLanguage();
    if (resultContent.hidden === false && window.lastAnalysis) showResult(window.lastAnalysis);
  });

  async function readJson(response) {
    let data;
    try { data = await response.json(); }
    catch (_error) { throw new Error(t("unreadable")); }
    if (!response.ok) throw new Error(t("error"));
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
    throw new Error(t("longWait"));
  }

  function resetResult() {
    setVisible(emptyState, true);
    setVisible(loadingState, false);
    setVisible(errorState, false);
    setVisible(resultContent, false);
    stateBadge.textContent = t("waiting");
    stateBadge.className = "result-state";
  }

  function chooseFile(file) {
    if (!file) return;
    const valid = /\.(jpe?g|png|webp|bmp|tiff?)$/i.test(file.name);
    if (!valid || !file.type.startsWith("image/")) {
      showError(t("errorTitle"), t("badFormat"));
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      showError(t("errorTitle"), t("tooLarge"));
      return;
    }
    currentFile = file;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = URL.createObjectURL(file);
    preview.src = previewUrl;
    preview.alt = `${t("imageAlt")}: ${file.name}`;
    fileName.textContent = file.name;
    fileSize.textContent = new Intl.NumberFormat(language === "ru" ? "ru-RU" : "en-US", { maximumFractionDigits: 1 }).format(file.size / 1024) + " KB";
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
    stateBadge.textContent = t("error");
    stateBadge.className = "result-state rejected";
  }

  function showResult(data) {
    window.lastAnalysis = data;
    setVisible(emptyState, false);
    setVisible(loadingState, false);
    setVisible(errorState, false);
    setVisible(resultContent, true);
    resultBanner.className = "result-banner";
    document.querySelectorAll(".document-row").forEach((row) => { row.hidden = false; });
    document.querySelector("#quality-value").textContent = data.quality === "good" ? (language === "ru" ? "Хорошее" : "Good") : data.quality === "bad" ? (language === "ru" ? "Низкое" : "Poor") : "—";
    document.querySelector("#quality-confidence").textContent = percent(data.quality_confidence);
    const type = documentNames[data.document_type]?.[language] || data.document_type || "—";
    document.querySelector("#document-type").textContent = type;
    document.querySelector("#type-confidence").textContent = percent(data.document_type_confidence);
    document.querySelector("#latency").textContent = `${number(Number(data.latency_ms || 0))} ms`;

    if (data.status === "accepted") {
      resultSymbol.textContent = "✓";
      resultKicker.textContent = t("acceptedKicker");
      resultTitleText.textContent = t("acceptedTitle").replace("{type}", type);
      stateBadge.textContent = t("completed");
      stateBadge.className = "result-state complete";
    } else if (data.status === "rejected") {
      resultBanner.classList.add("bad");
      resultSymbol.textContent = "↻";
      resultKicker.textContent = t("rejectedKicker");
      resultTitleText.textContent = t("rejectedTitle");
      stateBadge.textContent = t("retry");
      stateBadge.className = "result-state rejected";
      document.querySelectorAll(".document-row").forEach((row) => { row.hidden = true; });
    } else {
      resultBanner.classList.add("error");
      resultSymbol.textContent = "!";
      resultKicker.textContent = t("unavailableKicker");
      resultTitleText.textContent = t("unavailableTitle");
      stateBadge.textContent = t("error");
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
    buttonLabel.textContent = t("busy");
    setVisible(emptyState, false);
    setVisible(errorState, false);
    setVisible(resultContent, false);
    setVisible(loadingState, true);
    stateBadge.textContent = t("processing");
    stateBadge.className = "result-state";
    try {
      const body = new FormData();
      body.append("file", currentFile);
      const response = await fetch("/api/analyze", { method: "POST", body });
      const result = await readJson(response);
      const finalResult = result.job_id ? await waitForAnalysis(result.job_id) : result;
      showResult(finalResult);
    } catch (error) {
      showError(t("errorTitle"), error.message || t("errorText"));
    } finally {
      analyzeButton.disabled = false;
      analyzeButton.classList.remove("busy");
      buttonLabel.textContent = t("analyze");
    }
  });

  applyLanguage();
})();
