(function initCompetitorConcentrationV1Adapters() {
  function text(value, fallback = "Sin dato") {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || fallback;
  }

  function number(value, fallback = 0) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function share(value, fallback = 0) {
    const normalized = number(value, fallback);
    return Math.max(0, Math.min(1, normalized));
  }

  function concentrationTone(level) {
    const normalized = text(level, "media").toLowerCase();
    if (normalized === "baja") return "ok";
    if (normalized === "alta") return "risk";
    if (normalized === "insuficiente") return "watch";
    return "watch";
  }

  function adaptSummary(raw) {
    const summary = raw?.concentration_summary || {};
    return {
      concentration_level: text(summary.concentration_level, "media"),
      concentration_tone: concentrationTone(summary.concentration_level),
      recurring_winner: text(summary.recurring_winner),
      recurring_winner_share: share(summary.recurring_winner_share),
      recurring_winner_wins: Math.max(0, number(summary.recurring_winner_wins, 0)),
      total_awards_analyzed: Math.max(0, number(summary.total_awards_analyzed, 0)),
      data_strength: text(summary.data_strength, "parcial"),
    };
  }

  function adaptRanking(raw) {
    const items = Array.isArray(raw?.competitor_ranking)
      ? raw.competitor_ranking
          .map((item) => ({
            supplier_name: text(item?.supplier_name, "Proveedor sin nombre"),
            wins: Math.max(0, number(item?.wins, 0)),
            share: share(item?.share, 0),
            last_award_at: text(item?.last_award_at),
            dominance_signal: text(item?.dominance_signal, "media"),
            dominance_tone: concentrationTone(item?.dominance_signal),
          }))
          .sort((a, b) => b.share - a.share)
      : [];

    return {
      items,
      flags: {
        empty: items.length === 0,
      },
    };
  }

  function adaptDependencyHotspots(raw) {
    const hotspots = Array.isArray(raw?.dependency_hotspots)
      ? raw.dependency_hotspots.map((item) => ({
          organization: text(item?.organization),
          category: text(item?.category),
          top_supplier: text(item?.top_supplier),
          top_supplier_share: share(item?.top_supplier_share),
          warning: text(item?.warning),
        }))
      : [];

    return {
      items: hotspots,
      flags: {
        empty: hotspots.length === 0,
      },
    };
  }

  function adaptReading(raw) {
    const reading = raw?.product_reading || {};
    return {
      historical_fact: text(reading.historical_fact),
      interpretative_signal: text(reading.interpretative_signal),
      commercial_warning: text(reading.commercial_warning),
    };
  }

  function adaptActions() {
    return {
      product_v2_href: "/product-v2/#/tenders",
      graph_v1_href: "/graph-v1/",
      notes: [
        "Links conceptuales para análisis comercial. Integración de navegación global pendiente.",
      ],
    };
  }

  function adaptCompetitorConcentration(raw) {
    return {
      meta: {
        generated_at: text(raw?.meta?.generated_at),
        analysis_period: text(raw?.meta?.analysis_period),
        category: text(raw?.meta?.category),
        organization_scope: text(raw?.meta?.organization_scope),
      },
      summary: adaptSummary(raw),
      ranking: adaptRanking(raw),
      dependency_hotspots: adaptDependencyHotspots(raw),
      product_reading: adaptReading(raw),
      commercial_warnings: Array.isArray(raw?.commercial_warnings)
        ? raw.commercial_warnings.map((item) => text(item))
        : [],
      disclaimers: Array.isArray(raw?.disclaimers)
        ? raw.disclaimers.map((item) => text(item))
        : [],
      actions: adaptActions(),
      flags: {
        partial_coverage: !["fuerte", "suficiente"].includes(text(raw?.concentration_summary?.data_strength, "parcial").toLowerCase()),
      },
    };
  }

  window.CompetitorConcentrationV1Adapters = {
    adaptCompetitorConcentration,
  };
})();
