(function initBidViabilitySimulatorV1MockData() {
  const DEMO_PAYLOAD = {
    context: {
      generated_at: '2026-04-15T18:20:00Z',
      currency: 'USD',
      category: 'Equipamiento de laboratorio clínico',
      organization: 'ASSE',
      target_bid_price: 12450,
      estimated_landed_cost: 9870,
      estimated_cost_band: { low: 9400, high: 10350 },
      awarded_benchmark_price: 11890,
      competition_level: 'alta',
      winner_concentration_hhi: 0.32,
      sample_size: 7,
      period: '2024-01 a 2026-03',
    },
    viability: {
      suggested_band: { low: 11600, high: 12600 },
      status: 'ajustado',
      score: 62,
      apparent_margin_pct: 0.207,
      margin_band_pct: { low: 0.15, high: 0.24 },
      explanation:
        'La oferta objetivo se ubica por encima del benchmark histórico inmediato pero aún dentro de una banda defendible para una licitación con exigencia técnica alta.',
    },
    scenarios: [
      {
        id: 'conservador',
        label: 'Conservador',
        bid_price: 12100,
        estimated_cost: 10120,
        status: 'ajustado',
        score: 58,
        margin_pct: 0.163,
        benchmark_delta_pct: 0.018,
        note: 'Mejor tracción competitiva, pero con colchón de margen más estrecho.',
      },
      {
        id: 'base',
        label: 'Base',
        bid_price: 12450,
        estimated_cost: 9870,
        status: 'viable',
        score: 67,
        margin_pct: 0.207,
        benchmark_delta_pct: 0.047,
        note: 'Balance razonable entre defendibilidad comercial y protección de margen.',
      },
      {
        id: 'agresivo',
        label: 'Agresivo',
        bid_price: 12990,
        estimated_cost: 9780,
        status: 'riesgoso',
        score: 41,
        margin_pct: 0.247,
        benchmark_delta_pct: 0.092,
        note: 'Protege margen, pero sube el riesgo de quedar fuera de rango competitivo.',
      },
    ],
    decision_signals: {
      benchmark_signal: {
        label: 'Benchmark adjudicado',
        strength: 'fuerte',
        detail: '7 adjudicaciones comparables en período reciente con especificaciones cercanas.',
      },
      cost_signal: {
        label: 'Costo landed estimado',
        strength: 'proxy',
        detail: 'Costo inferido por estructura histórica + logística referencial; no es costo contable final.',
      },
      competition_signal: {
        label: 'Presión competitiva',
        strength: 'supuesto',
        detail: 'Nivel alto inferido por cantidad de oferentes activos y agresividad de precios recientes.',
      },
      concentration_signal: {
        label: 'Concentración de ganadores',
        strength: 'fuerte',
        detail: 'HHI de 0.32 sugiere concentración moderada-alta; incumbentes retienen ventaja relativa.',
      },
      coverage_signal: {
        label: 'Cobertura de datos',
        strength: 'muestra_insuficiente',
        detail: 'Muestra útil para orientación, pero limitada para inferencias concluyentes.',
      },
    },
    quality_warnings: [
      'El benchmark refleja precios adjudicados observados, no condiciones comerciales completas de cada contrato.',
      'El costo estimado es un proxy y puede diferir del costo real por variaciones logísticas o cambiarias.',
      'La presión competitiva es inferida y debe contrastarse con inteligencia comercial del equipo local.',
    ],
    disclaimers: [
      'No es un cálculo financiero exacto de margen real.',
      'No es una predicción definitiva de adjudicación.',
      'Es una estimación orientativa para apoyar la decisión comercial.',
    ],
  };

  window.BidViabilitySimulatorV1MockData = {
    getDemoPayload() {
      return structuredClone(DEMO_PAYLOAD);
    },
  };
})();
