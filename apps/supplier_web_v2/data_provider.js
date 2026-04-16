(function initSupplierV2DataProvider() {
  async function fetchJson(url) {
    const response = await fetch(url, {
      headers: {
        Accept: "application/json",
      },
      credentials: "same-origin",
    });

    if (!response.ok) {
      let detail = `${response.status} ${response.statusText}`.trim();
      try {
        const payload = await response.json();
        if (payload?.detail?.detail) detail = payload.detail.detail;
        else if (payload?.detail && typeof payload.detail === "string") detail = payload.detail;
      } catch (_error) {
        // Ignore JSON parsing errors and keep generic HTTP detail.
      }
      throw new Error(`No se pudo cargar supplier-v2 live: ${detail}`);
    }

    return response.json();
  }

  async function getSupplierV2Data({ mode = "live", supplierTaxId = "219999990019" } = {}) {
    if (mode === "demo") {
      const fixture = window.SupplierV2MockData?.getSupplierByTaxId(supplierTaxId);
      if (!fixture) {
        throw new Error(`Demo fixture not found for supplierTaxId=${supplierTaxId}`);
      }
      return structuredClone(fixture);
    }

    if (mode === "live") {
      const normalized = String(supplierTaxId || "").replaceAll(/\D/g, "");
      if (!normalized) {
        throw new Error("Ingresa un RUT válido para cargar supplier-v2.");
      }
      return fetchJson(`/api/v1/product/suppliers/${encodeURIComponent(normalized)}/profile`);
    }

    if (mode === "live_not_implemented") {
      throw new Error("Usa modo live: supplier-v2 V1 ya consume el contrato real de producto.");
    }

    throw new Error(`Unsupported supplier-v2 mode: ${mode}`);
  }

  window.SupplierV2DataProvider = {
    getSupplierV2Data,
  };
})();
