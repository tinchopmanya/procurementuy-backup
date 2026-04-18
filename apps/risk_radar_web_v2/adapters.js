(function initRiskRadarV2Adapters() {
  function text(value, fallback = "Sin dato") {
    const normalized = value === null || value === undefined ? "" : String(value).trim();
    return normalized || fallback;
  }

  function severityTone(value) {
    const level = text(value, "insufficient").toLowerCase();
    if (level === "high") return "high";
    if (level === "medium") return "medium";
    if (level === "low") return "low";
    return "medium";
  }

  function severityLabel(value) {
    const level = text(value, "insufficient").toLowerCase();
    if (level === "high") return "alta";
    if (level === "medium") return "media";
    if (level === "low") return "baja";
    return "insuficiente";
  }

  function coverageLabel(value) {
    const level = text(value, "insufficient").toLowerCase();
    if (level === "sufficient") return "suficiente";
    if (level === "partial") return "parcial";
    return "insuficiente";
  }

  function adaptRiskRadarV2(raw) {
    const summary = raw?.risk_summary || {};
    const coverage = raw?.coverage || {};
    const riskSignals = Array.isArray(raw?.risk_signals) ? raw.risk_signals : [];
    const evidence = Array.isArray(raw?.evidence) ? raw.evidence : [];

    return {
      meta: {
        generated_at: text(raw?.meta?.generated_at),
        tender_id: text(raw?.meta?.tender_id, ""),
        tender_title: text(raw?.meta?.tender_title),
        organization_name: text(raw?.meta?.organization_name),
      },
      risk_summary: {
        level: text(summary.level, "insufficient"),
        level_label: severityLabel(summary.level),
        level_tone: severityTone(summary.level),
        observed_signals: Number(summary.observed_signals || 0),
        high_signals: Number(summary.high_signals || 0),
        medium_signals: Number(summary.medium_signals || 0),
        low_signals: Number(summary.low_signals || 0),
      },
      risk_signals: riskSignals.map((signal) => ({
        signal_type: text(signal?.signal_type),
        title: text(signal?.title),
        severity: text(signal?.severity, "insufficient"),
        severity_label: severityLabel(signal?.severity),
        severity_tone: severityTone(signal?.severity),
        status: text(signal?.status),
        summary: text(signal?.summary),
        evidence_ids: Array.isArray(signal?.evidence_ids) ? signal.evidence_ids.map((item) => text(item, "")) : [],
      })),
      evidence: evidence.map((item) => ({
        evidence_id: text(item?.evidence_id, ""),
        signal_type: text(item?.signal_type),
        label: text(item?.label),
        snippet: text(item?.snippet, ""),
        document_id: text(item?.document_id, ""),
        document_title: text(item?.document_title, ""),
        page_from: item?.page_from ?? null,
        page_to: item?.page_to ?? null,
        source_label: text(item?.source_label, ""),
        source_url: text(item?.source_url, ""),
        evidence_kind: text(item?.evidence_kind),
      })),
      coverage: {
        status: text(coverage.status, "insufficient"),
        status_label: coverageLabel(coverage.status),
        documents_total: Number(coverage.documents_total || 0),
        documents_parsed: Number(coverage.documents_parsed || 0),
        extraction_completeness: text(coverage.extraction_completeness, "none"),
        analyzed_signal_types: Array.isArray(coverage.analyzed_signal_types) ? coverage.analyzed_signal_types.map((item) => text(item)) : [],
        missing_signal_types: Array.isArray(coverage.missing_signal_types) ? coverage.missing_signal_types.map((item) => text(item)) : [],
      },
      warnings: Array.isArray(raw?.warnings) ? raw.warnings.map((item) => text(item)) : [],
      disclaimers: Array.isArray(raw?.disclaimers) ? raw.disclaimers.map((item) => text(item)) : [],
      actions: {
        tender_href: text(raw?.actions?.tender_href, ""),
        evidence_href: text(raw?.actions?.evidence_href, ""),
        graph_href: text(raw?.actions?.graph_href, ""),
      },
      flags: {
        no_data: riskSignals.length === 0,
      },
    };
  }

  window.RiskRadarV2Adapters = {
    adaptRiskRadarV2,
  };
})();
