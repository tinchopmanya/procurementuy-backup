(function initSupplierV2DataProvider() {
  async function getSupplierV2Data({ mode = "demo", supplierTaxId = "219999990019" } = {}) {
    if (mode === "demo") {
      const fixture = window.SupplierV2MockData?.getSupplierByTaxId(supplierTaxId);
      if (!fixture) {
        throw new Error(`Demo fixture not found for supplierTaxId=${supplierTaxId}`);
      }
      return structuredClone(fixture);
    }

    if (mode === "live_not_implemented") {
      throw new Error("Live supplier endpoint not wired yet");
    }

    throw new Error(`Unsupported supplier-v2 mode: ${mode}`);
  }

  window.SupplierV2DataProvider = {
    getSupplierV2Data,
  };
})();
