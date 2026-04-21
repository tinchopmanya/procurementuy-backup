(function initAwardPriceBenchmarkLabV1DataProvider() {
  const DEFAULT_WINDOW_MONTHS = 24;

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
      organization_name: params.get("organization_name") || "",
      window_months: params.get("window_months") || String(DEFAULT_WINDOW_MONTHS),
      supplier_tax_id: params.get("supplier_tax_id") || "",
      comparison_key: params.get("comparison_key") || "",
    };
  }

  function buildLiveUrl(context) {
    const tenderId = String(context?.tender_id || "").trim();
    if (!tenderId) {
      throw new Error("Modo live requiere ?tender_id= o ?tender_external_id= para construir el benchmark.");
    }

    const params = new URLSearchParams();
    params.set("tender_id", tenderId);

    const organizationName = String(context?.organization_name || "").trim();
    if (organizationName) params.set("organization_name", organizationName);

    const windowMonths = Number.parseInt(String(context?.window_months || DEFAULT_WINDOW_MONTHS), 10);
    params.set(
      "window_months",
      String(Number.isFinite(windowMonths) && windowMonths > 0 ? windowMonths : DEFAULT_WINDOW_MONTHS),
    );

    const supplierTaxId = String(context?.supplier_tax_id || "").trim();
    if (supplierTaxId) params.set("supplier_tax_id", supplierTaxId);

    const comparisonKey = String(context?.comparison_key || "").trim();
    if (comparisonKey) params.set("comparison_key", comparisonKey);

    const apiBase = String(context?.api_base || "").trim().replace(/\/+$/, "");
    const endpointPath = `/api/v1/product/award-price-benchmark?${params.toString()}`;
    return apiBase ? `${apiBase}${endpointPath}` : endpointPath;
  }

  async function getDemoPayload() {
    const payload = window.AwardPriceBenchmarkLabV1MockData?.getDemoPayload?.();
    if (!payload) {
      throw new Error("Demo award price benchmark payload unavailable");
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
      throw new Error(`Live award price benchmark request failed (${response.status}).${suffix}`);
    }

    return response.json();
  }

  async function getAwardPriceBenchmarkData({ mode, context } = {}) {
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

    throw new Error(`Unsupported award price benchmark mode: ${effectiveMode}`);
  }

  window.AwardPriceBenchmarkV1DataProvider = {
    DEFAULT_WINDOW_MONTHS,
    readContextFromLocation,
    getAwardPriceBenchmarkData,
  };
})();
