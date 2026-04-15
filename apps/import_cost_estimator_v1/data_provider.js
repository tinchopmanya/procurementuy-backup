(function initImportCostEstimatorV1DataProvider() {
  async function getImportCostEstimatorData({ mode = "demo" } = {}) {
    if (mode === "demo") {
      const payload = window.ImportCostEstimatorV1MockData?.getDemoPayload?.();
      if (!payload) {
        throw new Error("Demo import cost payload unavailable");
      }
      return payload;
    }

    if (mode === "live_not_implemented") {
      throw new Error("Live import cost estimator endpoint not wired yet");
    }

    throw new Error(`Unsupported import cost estimator mode: ${mode}`);
  }

  window.ImportCostEstimatorV1DataProvider = {
    getImportCostEstimatorData,
  };
})();
