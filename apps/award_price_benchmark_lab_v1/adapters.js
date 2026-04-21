(function initAwardPriceBenchmarkV1Adapters() {
  function text(value, fallback = "Sin dato") {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || fallback;
  }

  function number(value, fallback = 0) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function maybeNumber(value) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }

  function percentage(value, fallback = 0) {
    const normalized = maybeNumber(value);
    return normalized === null ? fallback : normalized;
  }

  function toneForCoverage(level) {
    const normalized = text(level, "partial").toLowerCase();
    if (normalized === "strong" || normalized === "high" || normalized === "fuerte") return "ok";
    if (normalized === "insufficient" || normalized === "low" || normalized === "insuficiente") return "risk";
    return "watch";
  }

  function labelForCoverage(level) {
    const normalized = text(level, "partial").toLowerCase();
    if (normalized === "strong" || normalized === "high") return "fuerte";
    if (normalized === "insufficient" || normalized === "low") return "insuficiente";
    return "parcial";
  }

  function buildPeriod(meta, series) {
    if (meta?.period) return text(meta.period);
    if (!series.length) return "Sin periodo observable";
    return `${series[0].date} a ${series[series.length - 1].date}`;
  }

  function buildContextLabel(raw, summary) {
    return text(
      raw?.meta?.context_label || raw?.meta?.category || raw?.meta?.comparison_key || summary?.reference_organization,
      "Benchmark historico de adjudicaciones",
    );
  }

  function adaptSummary(raw, coverage) {
    const summary = raw?.benchmark_summary || {};
    const min = maybeNumber(summary.min_price);
    const max = maybeNumber(summary.max_price);
    const reference = maybeNumber(summary.reference_award_price);
    const safeMin = min === null ? 0 : min;
    const safeMax = max === null ? safeMin : max;
    const width = safeMax > safeMin ? safeMax - safeMin : 1;

    return {
      sample_size: number(summary.sample_size, Array.isArray(raw?.historical_series) ? raw.historical_series.length : 0),
      reference_award_price: reference,
      min_price: min,
      median_price: maybeNumber(summary.median_price),
      max_price: max,
      reference_supplier: text(summary.reference_supplier),
      reference_organization: text(summary.reference_organization),
      data_quality: labelForCoverage(summary.data_quality || raw?.coverage?.coverage),
      data_quality_tone: toneForCoverage(summary.data_quality || raw?.coverage?.coverage),
      comparability: labelForCoverage(summary.comparability || raw?.coverage?.comparability || coverage.level),
      comparability_tone: toneForCoverage(summary.comparability || raw?.coverage?.comparability || coverage.level),
      position_in_band_pct:
        reference === null || min === null || max === null
          ? null
          : Math.max(0, Math.min(100, ((reference - safeMin) / width) * 100)),
    };
  }

  function adaptSeries(raw) {
    const source = Array.isArray(raw?.historical_series) ? raw.historical_series : [];
    const series = source
      .map((row) => ({
        date: text(row?.date),
        award_price: maybeNumber(row?.award_price),
        supplier: text(row?.supplier),
        organization: text(row?.organization),
        ocid: text(row?.ocid, ""),
        source_url: text(row?.source_url, ""),
      }))
      .filter((row) => row.award_price !== null)
      .sort((a, b) => new Date(a.date) - new Date(b.date));

    return {
      items: series,
      flags: {
        empty: series.length === 0,
      },
    };
  }

  function deriveInterpretation(raw, series, coverage) {
    if (raw?.interpretation) {
      return {
        stability_signal: text(raw.interpretation.stability_signal, "disperso"),
        spread_pct: percentage(raw.interpretation.spread_pct, 0),
        variation_recent_pct: percentage(raw.interpretation.variation_recent_pct, 0),
        narrative: text(raw.interpretation.narrative, "Sin lectura interpretativa disponible."),
      };
    }

    const values = series.items.map((item) => item.award_price).filter((value) => Number.isFinite(value));
    if (!values.length) {
      return {
        stability_signal: "sin base",
        spread_pct: 0,
        variation_recent_pct: 0,
        narrative: "No hay adjudicaciones comparables suficientes para construir una lectura historica util.",
      };
    }

    const min = Math.min(...values);
    const max = Math.max(...values);
    const last = values[values.length - 1];
    const previous = values.length > 1 ? values[values.length - 2] : null;
    const median = [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)] || min;
    const spreadPct = median > 0 ? (max - min) / median : 0;
    const variationRecentPct = previous && previous > 0 ? Math.abs(last - previous) / previous : 0;
    const stabilitySignal =
      coverage.level === "insufficient"
        ? "insuficiente"
        : spreadPct <= 0.15
          ? "estable"
          : spreadPct <= 0.35
            ? "moderado"
            : "disperso";
    const narrative =
      coverage.level === "strong"
        ? "El benchmark tiene base historica usable y la dispersion observada es interpretable como referencia comercial."
        : coverage.level === "partial"
          ? "El benchmark aporta referencia historica, pero la comparabilidad es parcial y debe leerse con cautela."
          : "La muestra no alcanza para sostener una lectura fuerte; solo conviene tomarla como senal exploratoria.";

    return {
      stability_signal: stabilitySignal,
      spread_pct: spreadPct,
      variation_recent_pct: variationRecentPct,
      narrative,
    };
  }

  function adaptCoverage(raw, summary, series) {
    const coverage = raw?.coverage || {};
    const level = text(coverage.coverage || summary?.data_quality || raw?.benchmark_summary?.data_quality, "partial").toLowerCase();
    const comparability = text(coverage.comparability || raw?.benchmark_summary?.comparability || level, level).toLowerCase();
    const sampleSize = number(coverage.sample_size, summary?.sample_size || series.items.length);
    return {
      level,
      label: labelForCoverage(level),
      tone: toneForCoverage(level),
      comparability,
      comparability_label: labelForCoverage(comparability),
      comparability_tone: toneForCoverage(comparability),
      sample_size: sampleSize,
      same_organization_matches: number(coverage.same_organization_matches, 0),
      notes: Array.isArray(coverage.notes) ? coverage.notes.map((item) => text(item)) : [],
    };
  }

  function adaptWarnings(raw, coverage) {
    const warnings = Array.isArray(raw?.warnings)
      ? raw.warnings.map((item) => text(item))
      : Array.isArray(raw?.quality_warnings)
        ? raw.quality_warnings.map((item) => text(item))
        : [];
    if (!warnings.length && coverage.level !== "strong") {
      warnings.push("Comparabilidad parcial o insuficiente: usar este benchmark solo como referencia orientativa.");
    }
    return warnings;
  }

  function adaptDisclaimers(raw, coverage) {
    const disclaimers = Array.isArray(raw?.disclaimers) ? raw.disclaimers.map((item) => text(item)) : [];
    if (!disclaimers.length) {
      disclaimers.push("Benchmark historico observado: no implica precio optimo ni recomendacion comercial definitiva.");
      if (coverage.level !== "strong") {
        disclaimers.push("La cobertura actual no permite tratar la muestra como referencia plenamente comparable.");
      }
    }
    return disclaimers;
  }

  function adaptActions(raw) {
    return {
      product_v2_href: text(raw?.actions?.product_v2_href, "/product-v2/#/tenders"),
      supplier_v2_href: text(raw?.actions?.supplier_v2_href, ""),
      graph_v1_href: "/graph-v1/",
    };
  }

  function adaptMeta(raw, summary, series) {
    return {
      generated_at: text(raw?.meta?.generated_at),
      period: buildPeriod(raw?.meta, series.items),
      currency: text(raw?.meta?.currency, "UYU"),
      category: buildContextLabel(raw, summary),
      organization_scope: text(raw?.meta?.organization_name, summary.reference_organization),
      tender_id: text(raw?.meta?.tender_id, ""),
      window_months: number(raw?.meta?.window_months, 24),
      benchmark_scope: text(raw?.meta?.benchmark_scope, "historical_awards"),
    };
  }

  function adaptAwardPriceBenchmark(raw) {
    const series = adaptSeries(raw);
    const coverage = adaptCoverage(raw, raw?.benchmark_summary || {}, series);
    const summary = adaptSummary(raw, coverage);
    const interpretation = deriveInterpretation(raw, series, coverage);

    return {
      meta: adaptMeta(raw, summary, series),
      summary,
      series,
      interpretation,
      coverage,
      quality_warnings: adaptWarnings(raw, coverage),
      disclaimers: adaptDisclaimers(raw, coverage),
      actions: adaptActions(raw),
      flags: {
        low_sample: coverage.sample_size < 5,
        partial_comparability: coverage.comparability !== "strong",
        insufficient: coverage.level === "insufficient",
      },
    };
  }

  window.AwardPriceBenchmarkV1Adapters = {
    adaptAwardPriceBenchmark,
  };
})();
