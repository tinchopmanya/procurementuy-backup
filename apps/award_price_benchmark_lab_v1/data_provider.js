(function initAwardPriceBenchmarkLabV1DataProvider() {
  function readSearchParams() {
    return new URLSearchParams(window.location.search || "");
  }

  function currentMode(explicitMode) {
    if (explicitMode) return explicitMode;
    const params = readSearchParams();
    return params.get("mode") || "live";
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

  async function getAwardPriceBenchmarkData({ mode } = {}) {
    const effectiveMode = currentMode(mode);
    if (effectiveMode === "demo") {
      const payload = window.AwardPriceBenchmarkLabV1MockData?.getDemoPayload?.();
      if (!payload) {
        throw new Error("Demo award price benchmark payload unavailable");
      }
      return payload;
    }

    if (effectiveMode !== "live") {
      throw new Error(`Unsupported award price benchmark mode: ${effectiveMode}`);
    }

    const params = readSearchParams();
    const tenderId = params.get("tender_id");
    const organizationName = params.get("organization_name");
    const supplierTaxId = params.get("supplier_tax_id");
    const windowMonths = params.get("window_months") || "24";

    if (!tenderId && !organizationName) {
      throw new Error("Live benchmark requires ?tender_id=... or ?organization_name=...");
    }

    const query = new URLSearchParams();
    if (tenderId) query.set("tender_id", tenderId);
    if (organizationName) query.set("organization_name", organizationName);
    if (supplierTaxId) query.set("supplier_tax_id", supplierTaxId);
    query.set("window_months", windowMonths);

    return fetchJson(`/api/v1/product/award-price-benchmark?${query.toString()}`);
  }

  window.AwardPriceBenchmarkV1DataProvider = {
    currentMode,
    getAwardPriceBenchmarkData,
  };
})();
