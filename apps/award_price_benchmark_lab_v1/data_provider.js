(function initAwardPriceBenchmarkLabV1DataProvider() {
  async function getAwardPriceBenchmarkData({ mode = "demo" } = {}) {
    if (mode === "demo") {
      const payload = window.AwardPriceBenchmarkLabV1MockData?.getDemoPayload?.();
      if (!payload) {
        throw new Error("Demo award price benchmark payload unavailable");
      }
      return payload;
    }

    if (mode === "live_not_implemented") {
      throw new Error("Live award price benchmark endpoint not wired yet");
    }

    throw new Error(`Unsupported award price benchmark mode: ${mode}`);
  }

  window.AwardPriceBenchmarkV1DataProvider = {
    getAwardPriceBenchmarkData,
  };
})();
