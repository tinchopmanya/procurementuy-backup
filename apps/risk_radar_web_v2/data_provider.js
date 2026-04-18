(function initRiskRadarV2DataProvider() {
  function readSearchParams() {
    return new URLSearchParams(window.location.search || "");
  }

  function currentMode(explicitMode) {
    if (explicitMode) return explicitMode;
    return readSearchParams().get("mode") || "live";
  }

  function buildApiUrl(path) {
    const params = readSearchParams();
    const apiBase = (params.get("api_base") || "").replace(/\/$/, "");
    return `${apiBase}${path}`;
  }

  async function fetchJson(path) {
    const response = await fetch(buildApiUrl(path), {
      headers: { Accept: "application/json" },
    });
    if (!response.ok) {
      let detail = `HTTP ${response.status}`;
      try {
        const payload = await response.json();
        detail = payload?.detail?.detail || payload?.detail || detail;
      } catch (_error) {
        // noop
      }
      throw new Error(String(detail));
    }
    return response.json();
  }

  async function getRiskRadarV2Data({ mode } = {}) {
    const effectiveMode = currentMode(mode);
    if (effectiveMode === "demo") {
      return window.RiskRadarV2MockData?.getDemoPayload?.();
    }
    if (effectiveMode !== "live") {
      throw new Error(`Unsupported risk-radar-v2 mode: ${effectiveMode}`);
    }

    const params = readSearchParams();
    const tenderId = params.get("tender_id");
    if (!tenderId) {
      throw new Error("Live risk radar requires ?tender_id=...");
    }
    return fetchJson(`/api/v1/product/risk-radar?tender_id=${encodeURIComponent(tenderId)}`);
  }

  window.RiskRadarV2DataProvider = {
    currentMode,
    getRiskRadarV2Data,
  };
})();
