(function initSupplierV2DataProvider() {
  function resolveHeaders() {
    const sessionApi = window.PliegoClaroSession;
    const session = sessionApi?.resolveSession ? sessionApi.resolveSession() : null;
    const sessionHeaders = sessionApi?.buildHeaders ? sessionApi.buildHeaders(session) : {};
    return {
      Accept: "application/json",
      ...sessionHeaders,
    };
  }

  async function fetchJson(url) {
    const response = await fetch(url, {
      headers: resolveHeaders(),
      credentials: "same-origin",
    });

    if (!response.ok) {
      let detail = `${response.status} ${response.statusText}`.trim();
      try {
        const payload = await response.json();
        if (payload?.detail?.detail) detail = payload.detail.detail;
        else if (payload?.detail && typeof payload.detail === "string") detail = payload.detail;
      } catch (_error) {
        // Keep generic HTTP detail when JSON parsing is not available.
      }
      throw new Error(`No se pudo cargar el perfil live: ${detail}`);
    }

    return response.json();
  }

  async function getSupplierV2Data({ mode = "live", supplierTaxId = "219999990019" } = {}) {
    if (mode === "demo") {
      const fixture = window.SupplierV2MockData?.getSupplierByTaxId(supplierTaxId);
      if (!fixture) {
        throw new Error(`No existe fixture demo para supplierTaxId=${supplierTaxId}`);
      }
      return structuredClone(fixture);
    }

    if (mode === "live") {
      const normalized = String(supplierTaxId || "").replaceAll(/\D/g, "");
      if (!normalized) {
        throw new Error("Ingresa un RUT valido para cargar el perfil.");
      }
      return fetchJson(`/api/v1/product/suppliers/${encodeURIComponent(normalized)}/profile`);
    }

    if (mode === "live_not_implemented") {
      throw new Error("Usa modo live: esta vista ya consume el contrato real de producto.");
    }

    throw new Error(`Modo supplier-v2 no soportado: ${mode}`);
  }

  window.SupplierV2DataProvider = {
    getSupplierV2Data,
  };
})();
