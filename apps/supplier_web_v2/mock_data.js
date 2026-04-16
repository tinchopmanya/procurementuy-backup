(function initSupplierV2MockData() {
  const DEMO_SUPPLIERS = {
    "219999990019": {
      rut: "219999990019",
      name: "Tecnologia Medica del Sur SAS",
      registrations: {
        rupe: {
          status: "vigente",
          checked_at: "2026-04-10T09:30:00Z",
          note: "Registro RUPE visible en contrato de producto.",
        },
        dgi: {
          status: "valid",
          checked_at: "2026-04-09T16:12:00Z",
          note: "Consulta DGI valida y utilizable.",
        },
        bcu: {
          status: "not_available",
          checked_at: null,
          note: "El contrato de producto todavia no expone validacion BCU supplier-grade.",
        },
      },
      awards_count: 37,
      top_orgs: [
        { org_name: "ASSE", count: 12 },
        { org_name: "MSP", count: 7 },
        { org_name: "Hospital de Clinicas", count: 5 },
      ],
      recent_awards: [
        {
          tender_id: "TDR-2026-00125",
          tender_title: "Adquisicion de monitores multiparametricos",
          org_name: "ASSE",
          published_at: "2026-03-10T10:00:00Z",
          amount_uyu: 16400000,
          amount_reference: 16400000,
          amount_currency: "UYU",
          source_type: "arce_ocds_historico",
          source_url: "https://demo.local/awards/TDR-2026-00125",
        },
        {
          tender_id: "TDR-2025-00988",
          tender_title: "Mantenimiento integral de equipamiento UCI",
          org_name: "MSP",
          published_at: "2025-12-03T13:30:00Z",
          amount_uyu: 9300000,
          amount_reference: 9300000,
          amount_currency: "UYU",
          source_type: "arce_ocds_historico",
          source_url: "https://demo.local/awards/TDR-2025-00988",
        },
      ],
      historical_amount_uyu: 128400000,
      last_activity_at: "2026-03-28T12:00:00Z",
      evidence_summary: {
        coverage: "high",
        notes: [
          "No hay rubros/categorias product-grade disponibles en el contrato actual.",
        ],
        sources: ["rupe", "dgi", "arce_ocds_historico"],
      },
    },
    "000000000000": {
      rut: "000000000000",
      name: "Proveedor sin cobertura",
      registrations: {
        rupe: {
          status: "not_available",
          checked_at: null,
          note: "No hay snapshot RUPE visible para este supplier.",
        },
        dgi: {
          status: "lookup_failed",
          checked_at: "2026-04-08T09:00:00Z",
          note: "La consulta DGI fallo y quedo auditada; no se usa como senal positiva.",
        },
        bcu: {
          status: "not_available",
          checked_at: null,
          note: "No expuesto en V1.",
        },
      },
      awards_count: 0,
      top_orgs: [],
      recent_awards: [],
      historical_amount_uyu: null,
      last_activity_at: null,
      evidence_summary: {
        coverage: "limited",
        notes: [
          "Sin adjudicaciones visibles en la cobertura actual.",
          "No hay rubros/categorias product-grade disponibles en el contrato actual.",
        ],
        sources: ["operational_enrichment"],
      },
    },
  };

  window.SupplierV2MockData = {
    getSupplierByTaxId(taxId) {
      return DEMO_SUPPLIERS[taxId] || DEMO_SUPPLIERS["219999990019"];
    },
  };
})();
