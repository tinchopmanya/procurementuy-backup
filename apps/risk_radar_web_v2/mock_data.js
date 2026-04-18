(function initRiskRadarV2MockData() {
  const DEMO_PAYLOAD = {
    meta: {
      generated_at: "2026-04-18T15:20:00Z",
      tender_id: "arce-current-calls:product-1",
      tender_title: "Compra de insumos medicos",
      organization_name: "ASSE",
    },
    risk_summary: {
      level: "high",
      observed_signals: 3,
      high_signals: 1,
      medium_signals: 2,
      low_signals: 0,
    },
    risk_signals: [
      {
        signal_type: "plazo_corto",
        title: "Plazo corto para preparar oferta",
        severity: "high",
        status: "observed",
        summary: "El plazo entre publicacion y cierre es acotado y conviene revisar si tensiona la preparacion de oferta.",
        evidence_ids: ["plazo_corto:1"],
      },
      {
        signal_type: "garantia",
        title: "Garantia detectada",
        severity: "medium",
        status: "observed",
        summary: "Se detecto una garantia economica en el pliego y requiere lectura manual del impacto operativo.",
        evidence_ids: ["garantia:1"],
      },
      {
        signal_type: "multa_penalidad",
        title: "Penalidades o multas detectadas",
        severity: "medium",
        status: "observed",
        summary: "Se detectaron penalidades contractuales que conviene revisar con detalle.",
        evidence_ids: ["multa_penalidad:1"],
      },
    ],
    evidence: [
      {
        evidence_id: "plazo_corto:1",
        signal_type: "plazo_corto",
        label: "Metadata del tender",
        snippet: "Publicado 2026-04-12 y cierre 2026-04-20.",
        document_id: null,
        document_title: null,
        page_from: null,
        page_to: null,
        source_label: "Metadata tender",
        source_url: null,
        evidence_kind: "tender_dates",
      },
      {
        evidence_id: "garantia:1",
        signal_type: "garantia",
        label: "Garantia requerida",
        snippet: "Garantia de mantenimiento de oferta del 5% durante toda la vigencia.",
        document_id: "doc-1",
        document_title: "Pliego principal",
        page_from: 4,
        page_to: 4,
        source_label: "pliego",
        source_url: "https://example.test/demo/risk/1",
        evidence_kind: "extracted_fact",
      },
      {
        evidence_id: "multa_penalidad:1",
        signal_type: "multa_penalidad",
        label: "Multa o penalidad",
        snippet: "Aplicaran multas diarias ante demoras superiores a 48 horas.",
        document_id: "doc-1",
        document_title: "Pliego principal",
        page_from: 11,
        page_to: 11,
        source_label: "pliego",
        source_url: "https://example.test/demo/risk/2",
        evidence_kind: "extracted_fact",
      },
    ],
    coverage: {
      status: "partial",
      documents_total: 3,
      documents_parsed: 2,
      extraction_completeness: "partial",
      analyzed_signal_types: ["plazo_corto", "garantia", "multa_penalidad", "criterio_evaluacion"],
      missing_signal_types: ["criterio_evaluacion"],
    },
    warnings: [
      "La cobertura documental es parcial; pueden faltar senales no extraidas.",
    ],
    disclaimers: [
      "El radar muestra senales operativas observadas; no prueba fraude ni causalidad.",
      "Sin cobertura documental suficiente, el radar degrada a warnings en lugar de inventar conclusiones.",
    ],
    actions: {
      tender_href: "/product-v2/#/tender/arce-current-calls:product-1",
      evidence_href: "/product-v2/#/tender/arce-current-calls:product-1?section=evidence",
      graph_href: "/graph-v1/?tender_id=arce-current-calls:product-1",
    },
  };

  window.RiskRadarV2MockData = {
    getDemoPayload() {
      return structuredClone(DEMO_PAYLOAD);
    },
  };
})();
