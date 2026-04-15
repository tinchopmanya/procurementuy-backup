(function initSupplierV2MockData() {
  const DEMO_SUPPLIERS = {
    "219999990019": {
      supplier: {
        id: "sup-001",
        name: "Tecnologia Medica del Sur SAS",
        tax_id: "219999990019",
        executive_summary:
          "Proveedor con fuerte presencia en equipamiento hospitalario; buena recurrencia de adjudicaciones públicas y cobertura documental suficiente para evaluación comercial inicial.",
      },
      compliance: {
        rupe_status: "vigente",
        rupe_checked_at: "2026-04-10T09:30:00Z",
        dgi_status: "al_dia",
        dgi_checked_at: "2026-04-09T16:12:00Z",
      },
      commercial_snapshot: {
        awards_count: 37,
        historical_amount_uyu: 128400000,
        last_activity_at: "2026-03-28T12:00:00Z",
        top_buyers: [
          { name: "ASSE", count: 12 },
          { name: "MSP", count: 7 },
          { name: "Hospital de Clínicas", count: 5 },
        ],
        top_categories: [
          { name: "Equipamiento médico", count: 18 },
          { name: "Insumos hospitalarios", count: 11 },
          { name: "Mantenimiento técnico", count: 6 },
        ],
      },
      related_awards: [
        {
          tender_id: "TDR-2026-00125",
          tender_title: "Adquisición de monitores multiparamétricos",
          buyer_name: "ASSE",
          amount_uyu: 16400000,
          published_at: "2026-03-10T10:00:00Z",
        },
        {
          tender_id: "TDR-2025-00988",
          tender_title: "Mantenimiento integral de equipamiento UCI",
          buyer_name: "MSP",
          amount_uyu: 9300000,
          published_at: "2025-12-03T13:30:00Z",
        },
      ],
    },
    "000000000000": {
      supplier: {
        id: "sup-empty",
        name: "Proveedor sin cobertura",
        tax_id: "000000000000",
        executive_summary:
          "Cobertura limitada: se muestran solo señales base del proveedor hasta incorporar fuentes adicionales.",
      },
      compliance: {
        rupe_status: null,
        rupe_checked_at: null,
        dgi_status: null,
        dgi_checked_at: null,
      },
      commercial_snapshot: {
        awards_count: 0,
        historical_amount_uyu: null,
        last_activity_at: null,
        top_buyers: [],
        top_categories: [],
      },
      related_awards: [],
    },
  };

  window.SupplierV2MockData = {
    getSupplierByTaxId(taxId) {
      return DEMO_SUPPLIERS[taxId] || DEMO_SUPPLIERS["219999990019"];
    },
  };
})();
