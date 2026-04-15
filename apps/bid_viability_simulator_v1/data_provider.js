(function initBidViabilitySimulatorV1DataProvider() {
  async function getBidViabilitySimulatorData({ mode = 'demo' } = {}) {
    if (mode === 'demo') {
      const payload = window.BidViabilitySimulatorV1MockData?.getDemoPayload?.();
      if (!payload) {
        throw new Error('Demo bid viability simulator payload unavailable');
      }
      return payload;
    }

    if (mode === 'live_not_implemented') {
      throw new Error('Live bid viability simulator endpoint not wired yet');
    }

    throw new Error(`Unsupported bid viability simulator mode: ${mode}`);
  }

  window.BidViabilitySimulatorV1DataProvider = {
    getBidViabilitySimulatorData,
  };
})();
