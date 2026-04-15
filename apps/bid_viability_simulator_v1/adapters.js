(function initBidViabilitySimulatorV1Adapters() {
  function text(value, fallback = 'Sin dato') {
    const normalized = value === undefined || value === null ? '' : String(value).trim();
    return normalized || fallback;
  }

  function number(value, fallback = 0) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function ratio(value, fallback = 0) {
    return number(value, fallback);
  }

  function toneByStatus(status) {
    const normalized = text(status, 'ajustado').toLowerCase();
    if (normalized === 'viable') return 'ok';
    if (normalized === 'riesgoso') return 'risk';
    return 'watch';
  }

  function qualityTone(strength) {
    const normalized = text(strength, 'proxy').toLowerCase();
    if (normalized === 'fuerte') return 'ok';
    if (normalized === 'muestra_insuficiente') return 'risk';
    return 'watch';
  }

  function adaptContext(raw) {
    const source = raw?.context || {};
    return {
      generated_at: text(source.generated_at),
      currency: text(source.currency, 'USD'),
      category: text(source.category),
      organization: text(source.organization),
      target_bid_price: number(source.target_bid_price, 0),
      estimated_landed_cost: number(source.estimated_landed_cost, 0),
      estimated_cost_band: {
        low: number(source.estimated_cost_band?.low, 0),
        high: number(source.estimated_cost_band?.high, 0),
      },
      awarded_benchmark_price: number(source.awarded_benchmark_price, 0),
      competition_level: text(source.competition_level, 'media'),
      winner_concentration_hhi: ratio(source.winner_concentration_hhi, 0),
      sample_size: number(source.sample_size, 0),
      period: text(source.period),
    };
  }

  function adaptViability(raw, context) {
    const source = raw?.viability || {};
    const target = context.target_bid_price;
    const benchmark = context.awarded_benchmark_price;
    const landedCost = context.estimated_landed_cost;

    return {
      suggested_band: {
        low: number(source.suggested_band?.low, 0),
        high: number(source.suggested_band?.high, 0),
      },
      status: text(source.status, 'ajustado'),
      status_tone: toneByStatus(source.status),
      score: Math.max(0, Math.min(100, number(source.score, 0))),
      apparent_margin_pct: ratio(source.apparent_margin_pct, 0),
      margin_band_pct: {
        low: ratio(source.margin_band_pct?.low, 0),
        high: ratio(source.margin_band_pct?.high, 0),
      },
      benchmark_delta: target - benchmark,
      benchmark_delta_pct: benchmark > 0 ? (target - benchmark) / benchmark : 0,
      cost_delta: target - landedCost,
      cost_delta_pct: landedCost > 0 ? (target - landedCost) / landedCost : 0,
      explanation: text(
        source.explanation,
        'La viabilidad sugerida combina benchmark observado, costo proxy y presión competitiva inferida.'
      ),
    };
  }

  function adaptScenarios(raw) {
    const source = Array.isArray(raw?.scenarios) ? raw.scenarios : [];
    const items = source.map((scenario) => ({
      id: text(scenario.id),
      label: text(scenario.label),
      bid_price: number(scenario.bid_price, 0),
      estimated_cost: number(scenario.estimated_cost, 0),
      status: text(scenario.status, 'ajustado'),
      status_tone: toneByStatus(scenario.status),
      score: Math.max(0, Math.min(100, number(scenario.score, 0))),
      margin_pct: ratio(scenario.margin_pct, 0),
      benchmark_delta_pct: ratio(scenario.benchmark_delta_pct, 0),
      note: text(scenario.note),
    }));

    const defendable = [...items].sort((a, b) => b.score - a.score)[0] || null;

    return {
      items,
      defendable_id: defendable?.id || null,
      defendable_label: defendable?.label || 'Sin escenario recomendado',
      has_data: items.length > 0,
    };
  }

  function adaptDecisionSignals(raw) {
    const source = raw?.decision_signals || {};
    const orderedKeys = [
      'benchmark_signal',
      'cost_signal',
      'competition_signal',
      'concentration_signal',
      'coverage_signal',
    ];

    return orderedKeys.map((key) => {
      const signal = source[key] || {};
      return {
        key,
        label: text(signal.label),
        strength: text(signal.strength, 'proxy'),
        tone: qualityTone(signal.strength),
        detail: text(signal.detail),
      };
    });
  }

  function adaptBidViabilitySimulator(raw) {
    const context = adaptContext(raw);
    return {
      context,
      viability: adaptViability(raw, context),
      scenarios: adaptScenarios(raw),
      decision_signals: adaptDecisionSignals(raw),
      quality_warnings: Array.isArray(raw?.quality_warnings) ? raw.quality_warnings.map((item) => text(item)) : [],
      disclaimers: Array.isArray(raw?.disclaimers) ? raw.disclaimers.map((item) => text(item)) : [],
      actions: {
        product_v2_href: '/product-v2/#/tenders',
        graph_v1_href: '/graph-v1/',
        notes: ['Enlace conceptual solamente. Integración global pendiente.'],
      },
      flags: {
        low_sample: context.sample_size < 8,
        high_concentration: context.winner_concentration_hhi >= 0.3,
      },
    };
  }

  window.BidViabilitySimulatorV1Adapters = {
    adaptBidViabilitySimulator,
  };
})();
