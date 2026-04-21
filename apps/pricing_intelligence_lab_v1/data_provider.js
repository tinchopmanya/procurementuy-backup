(function initPricingIntelligenceV1DataProvider() {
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
      window_months: params.get("window_months") || "24",
    };
  }

  function buildLiveUrl(context) {
    const tenderId = String(context?.tender_id || "").trim();
    if (!tenderId) {
      throw new Error("Modo live requiere ?tender_id= o ?tender_external_id= para construir pricing intelligence real.");
    }
    const params = new URLSearchParams();
    params.set("tender_id", tenderId);
    const organizationName = String(context?.organization_name || "").trim();
    if (organizationName) params.set("organization_name", organizationName);
    const windowMonths = Number.parseInt(String(context?.window_months || "24"), 10);
    params.set("window_months", String(Number.isFinite(windowMonths) && windowMonths > 0 ? windowMonths : 24));

    const apiBase = String(context?.api_base || "").trim().replace(/\/+$/, "");
    const endpointPath = `/api/v1/product/pricing-intelligence?${params.toString()}`;
    return apiBase ? `${apiBase}${endpointPath}` : endpointPath;
  }

  async function getDemoPayload() {
    const payload = window.PricingIntelligenceLabV1MockData?.getDemoPayload?.();
    if (!payload) {
      throw new Error("Demo pricing intelligence payload unavailable");
    }
    return payload;
  }

  async function getLivePayload(context) {
    const response = await fetch(buildLiveUrl(context), {
      headers: { Accept: "application/json" },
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
      throw new Error(`Live pricing intelligence request failed (${response.status}).${suffix}`);
    }
    return response.json();
  }

  async function getPricingIntelligenceData({ mode, context } = {}) {
    const locationContext = readContextFromLocation();
    const effectiveMode = normalizeMode(mode || locationContext.mode);
    const effectiveContext = {
      ...locationContext,
      ...(context || {}),
    };

    if (effectiveMode === "demo") return getDemoPayload();
    if (effectiveMode === "live") return getLivePayload(effectiveContext);
    throw new Error(`Unsupported pricing intelligence mode: ${effectiveMode}`);
  }

  window.PricingIntelligenceLabV1DataProvider = {
    readContextFromLocation,
    getPricingIntelligenceData,
  };
})();
