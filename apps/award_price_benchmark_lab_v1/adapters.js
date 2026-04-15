(function initAwardPriceBenchmarkV1Adapters() {
  function text(value, fallback = "Sin dato") {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || fallback;
  }

  function number(value, fallback = 0) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function percentage(value, fallback = 0) {
    const normalized = number(value, fallback);
    return normalized;
  }

  function toneForStatus(status) {
    const normalized = text(status, "ajustado").toLowerCase();
    if (normalized === "competitivo") return "ok";
    if (normalized === "fuera de rango") return "risk";
    return "watch";
  }

  function toneForQuality(level) {
    const normalized = text(level, "parcial").toLowerCase();
    if (normalized === "fuerte") return "ok";
    if (normalized === "parcial") return "watch";
    return "risk";
  }

  function adaptSummary(raw) {
    const summary = raw?.benchmark_summary || {};
    const min = number(summary.min_price, 0);
    const max = number(summary.max_price, 0);
    const reference = number(summary.reference_award_price, 0);
    const width = max > min ? max - min : 1;

    return {
      reference_award_price: reference,
      min_price: min,
      median_price: number(summary.median_price, 0),
      max_price: max,
      reference_supplier: text(summary.reference_supplier),
      reference_organization: text(summary.reference_organization),
      data_quality: text(summary.data_quality, "parcial"),
      data_quality_tone: toneForQuality(summary.data_quality),
      position_in_band_pct: Math.max(0, Math.min(100, ((reference - min) / width) * 100)),
    };
  }

  function adaptSeries(raw) {
    const series = Array.isArray(raw?.historical_series)
      ? raw.historical_series
          .map((row) => ({
            date: text(row?.date),
            award_price: number(row?.award_price, 0),
            supplier: text(row?.supplier),
            organization: text(row?.organization),
          }))
          .sort((a, b) => new Date(a.date) - new Date(b.date))
      : [];

    return {
      items: series,
      flags: {
        empty: series.length === 0,
      },
    };
  }

  function adaptInterpretation(raw) {
    const interpretation = raw?.interpretation || {};
    return {
      stability_signal: text(interpretation.stability_signal, "disperso"),
      spread_pct: percentage(interpretation.spread_pct, 0),
      variation_recent_pct: percentage(interpretation.variation_recent_pct, 0),
      narrative: text(interpretation.narrative, "Sin lectura interpretativa disponible."),
    };
  }

  function adaptCommercial(raw) {
    const commercial = raw?.commercial_use || {};
    return {
      target_price: number(commercial.target_price, 0),
      benchmark_price: number(commercial.benchmark_price, 0),
      status: text(commercial.status, "ajustado"),
      status_tone: toneForStatus(commercial.status),
      score: Math.max(0, Math.min(100, number(commercial.score, 0))),
      recommendation: text(commercial.recommendation, "Sin recomendación comercial disponible."),
    };
  }

  function adaptActions() {
    return {
      product_v2_href: "/product-v2/#/tenders",
      graph_v1_href: "/graph-v1/",
      notes: ["Links conceptuales de revisión. Integración global pendiente en desktop."],
    };
  }

  function adaptAwardPriceBenchmark(raw) {
    return {
      meta: {
        generated_at: text(raw?.meta?.generated_at),
        period: text(raw?.meta?.period),
        currency: text(raw?.meta?.currency, "UYU"),
        category: text(raw?.meta?.category),
        organization_scope: text(raw?.meta?.organization_scope),
      },
      summary: adaptSummary(raw),
      series: adaptSeries(raw),
      interpretation: adaptInterpretation(raw),
      commercial: adaptCommercial(raw),
      quality_warnings: Array.isArray(raw?.quality_warnings) ? raw.quality_warnings.map((item) => text(item)) : [],
      disclaimers: Array.isArray(raw?.disclaimers) ? raw.disclaimers.map((item) => text(item)) : [],
      actions: adaptActions(),
      flags: {
        low_sample: (Array.isArray(raw?.historical_series) ? raw.historical_series.length : 0) < 5,
        partial_comparability: toneForQuality(raw?.benchmark_summary?.data_quality) !== "ok",
      },
    };
  }

  window.AwardPriceBenchmarkV1Adapters = {
    adaptAwardPriceBenchmark,
  };
})();
