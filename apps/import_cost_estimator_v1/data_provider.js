(function initImportCostEstimatorV1DataProvider() {
  function getSearchParams() {
    return new URLSearchParams(window.location.search || "");
  }

  function normalizeMode(mode) {
    const normalized = String(mode || "").trim().toLowerCase();
    if (normalized === "demo") return "demo";
    if (normalized === "live") return "live";
    return "live";
  }

  function readContextFromLocation() {
    const params = getSearchParams();
    return {
      mode: normalizeMode(params.get("mode")),
      api_base: params.get("api_base") || "",
      tender_id: params.get("tender_id") || params.get("tender_external_id") || "",
    };
  }

  function buildLiveUrl(context) {
    const tenderId = String(context?.tender_id || "").trim();
    if (!tenderId) {
      throw new Error("Modo live requiere ?tender_id= o ?tender_external_id= para observar contexto importador real.");
    }

    const params = new URLSearchParams();
    params.set("tender_id", tenderId);

    const apiBase = String(context?.api_base || "").trim().replace(/\/+$/, "");
    const endpointPath = `/api/v1/product/import-cost-estimator?${params.toString()}`;
    return apiBase ? `${apiBase}${endpointPath}` : endpointPath;
  }

  async function getDemoPayload() {
    const payload = window.ImportCostEstimatorV1MockData?.getDemoPayload?.();
    if (!payload) {
      throw new Error("Demo import cost estimator payload unavailable");
    }
    return payload;
  }

  async function getLivePayload(context) {
    const response = await fetch(buildLiveUrl(context), {
      headers: {
        Accept: "application/json",
      },
    });

    if (!response.ok) {
      let detail = "";
      try {
        const payload = await response.json();
        detail = payload?.detail?.detail || payload?.detail || payload?.message || "";
      } catch (error) {
        detail = "";
      }
      const suffix = detail ? ` ${detail}` : "";
      throw new Error(`Live import cost estimator request failed (${response.status}).${suffix}`);
    }

    return response.json();
  }

  async function getImportCostEstimatorData({ mode, context } = {}) {
    const locationContext = readContextFromLocation();
    const effectiveMode = normalizeMode(mode || locationContext.mode);
    const effectiveContext = {
      ...locationContext,
      ...(context || {}),
    };

    if (effectiveMode === "demo") {
      return getDemoPayload();
    }
    if (effectiveMode === "live") {
      return getLivePayload(effectiveContext);
    }
    throw new Error(`Unsupported import cost estimator mode: ${effectiveMode}`);
  }

  window.ImportCostEstimatorV1DataProvider = {
    readContextFromLocation,
    getImportCostEstimatorData,
  };
})();
