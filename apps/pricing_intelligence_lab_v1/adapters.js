(function initPricingIntelligenceV1Adapters() {
  function text(value, fallback = "Sin dato") {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || fallback;
  }

  function nullableText(value) {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || null;
  }

  function number(value, fallback = 0) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function percentage(value, fallback = 0) {
    const normalized = number(value, fallback);
    return Math.max(0, Math.min(1, normalized));
  }

  function viabilityTone(status) {
    const normalized = text(status, "ajustado").toLowerCase();
    if (normalized === "viable") return "ok";
    if (normalized === "riesgoso") return "risk";
    return "watch";
  }

  function evidenceTone(strength) {
    const normalized = text(strength, "parcial").toLowerCase();
    if (normalized === "fuerte") return "ok";
    if (normalized === "parcial") return "watch";
    return "risk";
  }

  function adaptBenchmark(raw) {
    const benchmark = raw?.benchmark || {};
    const min = number(benchmark.historical_winning_min, 0);
    const max = number(benchmark.historical_winning_max, 0);
    const reference = number(benchmark.reference_award_price, 0);
    const width = max > min ? max - min : 1;
    const referenceOffset = Math.max(0, Math.min(100, ((reference - min) / width) * 100));

    return {
      winning_range: { min, max },
      reference_award_price: reference,
      reference_buyer: text(benchmark.reference_buyer),
      reference_supplier: text(benchmark.reference_supplier),
      category: text(benchmark.category),
      evidence_strength: text(benchmark.evidence_strength, "parcial"),
      evidence_tone: evidenceTone(benchmark.evidence_strength),
      reference_offset_pct: referenceOffset,
    };
  }

  function adaptCompetition(raw) {
    const competition = raw?.competition || {};
    const recurring = competition?.recurring_winner || {};
    const topCompetitors = Array.isArray(competition?.top_competitors)
      ? competition.top_competitors.map((item) => ({
        supplier_name: text(item?.supplier_name, "Competidor sin nombre"),
        award_count: Math.max(0, number(item?.award_count, 0)),
        estimated_share: percentage(item?.estimated_share, 0),
      }))
      : [];

    return {
      recurring_winner: {
        supplier_name: text(recurring.supplier_name, "Sin dato"),
        award_frequency_share: percentage(recurring.award_frequency_share, 0),
      },
      concentration_signal: text(competition?.concentration_signal, "media"),
      top_competitors: topCompetitors,
      flags: {
        no_competitors: topCompetitors.length === 0,
      },
    };
  }

  function adaptViability(raw, benchmark, marketReference) {
    const viability = raw?.viability || {};
    const proposedPrice = number(viability.proposed_price, 0);
    const reference = benchmark.reference_award_price;
    const marketProxy = marketReference.estimated_market_price;

    return {
      proposed_price: proposedPrice,
      estimated_margin_band_pct: {
        min: percentage(viability?.estimated_margin_band_pct?.min, 0),
        max: percentage(viability?.estimated_margin_band_pct?.max, 0),
      },
      viability_status: text(viability.viability_status, "ajustado"),
      viability_tone: viabilityTone(viability.viability_status),
      viability_score: Math.max(0, Math.min(100, number(viability.viability_score, 0))),
      rationale: text(viability.rationale, "Sin racional disponible."),
      deltas: {
        vs_historical_reference_pct: reference ? (proposedPrice - reference) / reference : null,
        vs_market_proxy_pct: marketProxy ? (proposedPrice - marketProxy) / marketProxy : null,
      },
    };
  }

  function adaptMarketReference(raw) {
    const market = raw?.market_reference || {};
    return {
      estimated_market_price: number(market.estimated_market_price, 0),
      estimated_import_cost: number(market.estimated_import_cost, 0),
      estimated_taxes_logistics: number(market.estimated_taxes_logistics, 0),
      proxy_quality: text(market.proxy_quality, "parcial"),
      source_notes: Array.isArray(market.source_notes) ? market.source_notes.map((item) => text(item)) : [],
      flags: {
        proxy_only: true,
      },
    };
  }

  function adaptActions() {
    return {
      product_v2_href: "/product-v2/#/tenders",
      graph_v1_href: "/graph-v1/",
      notes: [
        "Los links son conceptuales para revisión; la integración de navegación global queda fuera de este slice.",
      ],
    };
  }

  function adaptPricingIntelligence(raw) {
    const benchmark = adaptBenchmark(raw);
    const marketReference = adaptMarketReference(raw);
    const competition = adaptCompetition(raw);
    const viability = adaptViability(raw, benchmark, marketReference);

    return {
      meta: {
        generated_at: nullableText(raw?.meta?.generated_at),
        currency: text(raw?.meta?.currency, "UYU"),
        item_label: text(raw?.meta?.item_label),
        market_proxy_note: text(raw?.meta?.market_proxy_note),
      },
      benchmark,
      competition,
      viability,
      market_reference: marketReference,
      quality_warnings: Array.isArray(raw?.quality_warnings) ? raw.quality_warnings.map((item) => text(item)) : [],
      actions: adaptActions(),
      flags: {
        partial_coverage: benchmark.evidence_tone !== "ok" || marketReference.proxy_quality !== "fuerte",
      },
    };
  }

  window.PricingIntelligenceV1Adapters = {
    adaptPricingIntelligence,
  };
})();
