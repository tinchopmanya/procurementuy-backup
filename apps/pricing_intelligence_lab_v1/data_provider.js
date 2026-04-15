(function initPricingIntelligenceV1DataProvider() {
  async function getPricingIntelligenceData({ mode = "demo" } = {}) {
    if (mode === "demo") {
      const payload = window.PricingIntelligenceLabV1MockData?.getDemoPayload?.();
      if (!payload) {
        throw new Error("Demo pricing payload unavailable");
      }
      return payload;
    }

    if (mode === "live_not_implemented") {
      throw new Error("Live pricing intelligence endpoint not wired yet");
    }

    throw new Error(`Unsupported pricing intelligence mode: ${mode}`);
  }

  window.PricingIntelligenceLabV1DataProvider = {
    getPricingIntelligenceData,
  };
})();
