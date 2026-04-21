(function initImportCostEstimatorV1MockData() {
  const DEMO_PAYLOAD = {
    meta: {
      generated_at: "2026-04-18T12:00:00Z",
      proxy_scope: "tender_document_context",
      tender_id: "demo-import-cost-tender",
      context_label: "Compra de bombas de infusion hospitalaria",
      organization_name: "ASSE",
      matching_basis: "document_observed_import_context",
      currency: "USD",
    },
    cost_proxy_summary: {
      sample_size: 3,
      min_reference_value: 1650,
      median_reference_value: 1750,
      average_reference_value: 1763.33,
      max_reference_value: 1890,
      confidence: "partial",
      matching_strength: "partial",
      unit_label: "observed_price_proxy",
      origin_countries: ["China"],
      ncm_codes: ["9018.90.99"],
    },
    observed_import_context: {
      item_label: "Bomba de infusion hospitalaria",
      ncm_codes: ["9018.90.99"],
      origin_countries: ["China"],
      incoterms: ["FOB", "CIF"],
      matched_terms: ["ncm", "origen", "fob", "cif"],
      documents_considered: 3,
      evidence_count: 3,
    },
    reference_series: [
      {
        observed_at: "2026-04-10T12:00:00Z",
        reference_value: 1750,
        currency: "USD",
        incoterm: "FOB",
        origin_country: "China",
        document_id: "demo-doc-1",
        page: 4,
        snippet: "NCM 9018.90.99. Origen China. Precio FOB unitario USD 1750.",
        source_type: "document_page_text",
        source_url: "https://example.test/import/demo-doc-1.pdf",
      },
      {
        observed_at: "2026-04-10T12:00:00Z",
        reference_value: 1890,
        currency: "USD",
        incoterm: "CIF",
        origin_country: "China",
        document_id: "demo-doc-1",
        page: 5,
        snippet: "Referencia CIF aproximada USD 1890 por unidad para equipo equivalente.",
        source_type: "document_page_text",
        source_url: "https://example.test/import/demo-doc-1.pdf",
      },
      {
        observed_at: "2026-04-11T12:00:00Z",
        reference_value: 1650,
        currency: "USD",
        incoterm: "FOB",
        origin_country: "China",
        document_id: "demo-doc-2",
        page: 2,
        snippet: "Proveedor menciona FOB USD 1650 sujeto a volumen y logistica real.",
        source_type: "extracted_fact",
        source_url: "https://example.test/import/demo-doc-2.pdf",
      },
    ],
    coverage: {
      coverage: "partial",
      matching_strength: "partial",
      documents_considered: 3,
      parsed_documents: 2,
      matched_evidence_count: 3,
      notes: [
        "Se detectaron referencias de NCM dentro del expediente.",
        "Se detectaron referencias de origen en la evidencia disponible.",
      ],
    },
    warnings: [
      "La muestra de referencias monetarias es acotada; usar solo como proxy exploratorio.",
      "Este slice expone contexto/proxy observado; no debe leerse como costo landed exacto ni cotizacion comercial.",
    ],
    disclaimers: [
      "Import cost estimator v1 expone contexto/proxy observado en el expediente; no representa costo landed exacto.",
      "No sustituye liquidacion aduanera, cotizacion comercial ni calculo tributario completo.",
      "La ausencia de NCM, origen o referencias USD reduce la confiabilidad del proxy.",
    ],
    actions: {
      product_v2_href: "/product-v2/#/tenders/demo-import-cost-tender",
      award_price_benchmark_href: "/award-price-benchmark-v1/?tender_id=demo-import-cost-tender&mode=live",
    },
  };

  window.ImportCostEstimatorV1MockData = {
    getDemoPayload() {
      return structuredClone(DEMO_PAYLOAD);
    },
  };
})();
