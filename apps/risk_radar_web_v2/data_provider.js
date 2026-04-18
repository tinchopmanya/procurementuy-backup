(function initRiskRadarV2DataProvider() {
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
      throw new Error("Modo live requiere ?tender_id= o ?tender_external_id= para cargar risk radar real.");
    }
    const params = new URLSearchParams();
    params.set("tender_id", tenderId);
    const apiBase = String(context?.api_base || "").trim().replace(/\/+$/, "");
    const endpointPath = `/api/v1/product/risk-radar?${params.toString()}`;
    return apiBase ? `${apiBase}${endpointPath}` : endpointPath;
  }

  async function getRiskRadarV2Data({ mode, context } = {}) {
    const locationContext = readContextFromLocation();
    const effectiveMode = normalizeMode(mode || locationContext.mode);
    const effectiveContext = {
      ...locationContext,
      ...(context || {}),
    };

    if (effectiveMode === "demo") {
      const items = window.RiskRadarV2MockData?.listRiskItems?.() || [];
      return {
        fetched_at: new Date().toISOString(),
        items,
      };
    }

    if (effectiveMode === "live") {
      const response = await fetch(buildLiveUrl(effectiveContext), {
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
        throw new Error(`Live risk radar request failed (${response.status}).${suffix}`);
      }
      return response.json();
    }

    throw new Error(`Unsupported risk-radar-v2 mode: ${effectiveMode}`);
  }

  window.RiskRadarV2DataProvider = {
    readContextFromLocation,
    getRiskRadarV2Data,
  };
})();
