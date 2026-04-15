(function initRiskRadarV2DataProvider() {
  async function getRiskRadarV2Data({ mode = "demo" } = {}) {
    if (mode === "demo") {
      const items = window.RiskRadarV2MockData?.listRiskItems?.() || [];
      return {
        fetched_at: new Date().toISOString(),
        items,
      };
    }

    if (mode === "live_not_implemented") {
      throw new Error("Live risk-radar endpoint not wired yet");
    }

    throw new Error(`Unsupported risk-radar-v2 mode: ${mode}`);
  }

  window.RiskRadarV2DataProvider = {
    getRiskRadarV2Data,
  };
})();
