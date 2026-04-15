(function initCompetitorConcentrationLabV1DataProvider() {
  async function getCompetitorConcentrationData({ mode = "demo" } = {}) {
    if (mode === "demo") {
      const payload = window.CompetitorConcentrationLabV1MockData?.getDemoPayload?.();
      if (!payload) {
        throw new Error("Demo competitor concentration payload unavailable");
      }
      return payload;
    }

    if (mode === "live_not_implemented") {
      throw new Error("Live competitor concentration endpoint not wired yet");
    }

    throw new Error(`Unsupported competitor concentration mode: ${mode}`);
  }

  window.CompetitorConcentrationV1DataProvider = {
    getCompetitorConcentrationData,
  };
})();
