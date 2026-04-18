(function initCompetitorConcentrationLabV1DataProvider() {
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

  async function getCompetitorConcentrationData({ mode } = {}) {
    const effectiveMode = currentMode(mode);
    if (effectiveMode === "demo") {
      const payload = window.CompetitorConcentrationLabV1MockData?.getDemoPayload?.();
      if (!payload) {
        throw new Error("Demo competitor concentration payload unavailable");
      }
      return payload;
    }

    if (effectiveMode !== "live") {
      throw new Error(`Unsupported competitor concentration mode: ${effectiveMode}`);
    }

    const params = readSearchParams();
    const tenderId = params.get("tender_id");
    const organizationName = params.get("organization_name");
    const windowMonths = params.get("window_months") || "24";

    if (!tenderId && !organizationName) {
      throw new Error("Live competitor concentration requires ?tender_id=... or ?organization_name=...");
    }

    const query = new URLSearchParams();
    if (tenderId) query.set("tender_id", tenderId);
    if (organizationName) query.set("organization_name", organizationName);
    query.set("window_months", windowMonths);

    return fetchJson(`/api/v1/product/competitor-concentration?${query.toString()}`);
  }

  window.CompetitorConcentrationV1DataProvider = {
    currentMode,
    getCompetitorConcentrationData,
  };
})();
