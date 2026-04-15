(function initSupplierV2MockData() {
  const DEMO_SUPPLIERS = {
    "219999990019": {
      supplier: {
        id: "sup-001",
        name: "Tecnologia Medica del Sur SAS",
        tax_id: "219999990019",
        executive_summary:
          "Proveedor activo en compras de salud pública, con volumen sostenido y foco en equipamiento crítico. Buena señal comercial para oportunidades hospitalarias, con monitoreo de concentración por comprador.",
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
          { name: "ASSE", count: 12, amount_uyu: 51900000 },
          { name: "MSP", count: 7, amount_uyu: 30800000 },
          { name: "Hospital de Clínicas", count: 5, amount_uyu: 17400000 },
        ],
        top_categories: [
          { name: "Equipamiento médico", count: 18, amount_uyu: 76400000 },
          { name: "Insumos hospitalarios", count: 11, amount_uyu: 32100000 },
          { name: "Mantenimiento técnico", count: 6, amount_uyu: 14200000 },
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
        {
          tender_id: "TDR-2025-00841",
          tender_title: "Reposición de bombas de infusión",
          buyer_name: "ASSE",
          amount_uyu: 5800000,
          published_at: "2025-10-18T11:10:00Z",
        },
      ],
      commercial_signals: [
        {
          title: "Alta actividad reciente",
          detail: "3 adjudicaciones relevantes en los últimos 6 meses dentro de salud pública.",
          tone: "positive",
        },
        {
          title: "Concentración por comprador",
          detail: "ASSE representa el mayor volumen histórico; conviene diversificar pipeline comercial.",
          tone: "watch",
        },
      ],
      risk_comments: [
        {
          title: "Dependencia de ciclos presupuestales sector salud",
          detail: "El desempeño comercial puede variar por ventanas de compra concentradas en organismos sanitarios.",
          level: "medio",
        },
      ],
    },
    "000000000000": {
      supplier: {
        id: "sup-empty",
        name: "Proveedor sin cobertura",
        tax_id: "000000000000",
        executive_summary:
          "Cobertura limitada: se muestran señales base hasta incorporar evidencia adicional y mayor histórico de adjudicaciones.",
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
      commercial_signals: [],
      risk_comments: [
        {
          title: "Cobertura insuficiente",
          detail: "Sin adjudicaciones trazables suficientes para inferencia comercial robusta.",
          level: "alto",
        },
      ],
    },
  };

  window.SupplierV2MockData = {
    getSupplierByTaxId(taxId) {
      return DEMO_SUPPLIERS[taxId] || DEMO_SUPPLIERS["219999990019"];
    },
  };
})();
