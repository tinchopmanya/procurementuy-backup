(function initRiskRadarV2MockData() {
  const DEMO_RISKS = [
    {
      tender_id: "TDR-2026-00412",
      tender_title: "Mantenimiento integral de centros de datos ministeriales",
      org_name: "AGESIC",
      published_at: "2026-04-02T09:00:00Z",
      deadline_at: "2026-04-19T15:00:00Z",
      risk_score: 92,
      primary_risk_type: "requisito_excluyente",
      severity: "alta",
      coverage_status: "suficiente",
      traceability: {
        reason_codes: ["requisito_excluyente", "garantia", "plazo"],
        best_snippet: "Se exige experiencia comprobable en al menos tres proyectos equivalentes y garantía de mantenimiento de oferta del 5%.",
        source_label: "Pliego Particular",
        page_from: 7,
      },
    },
    {
      tender_id: "TDR-2026-00301",
      tender_title: "Suministro de insumos hospitalarios críticos",
      org_name: "ASSE",
      published_at: "2026-03-29T11:30:00Z",
      deadline_at: "2026-04-18T10:00:00Z",
      risk_score: 84,
      primary_risk_type: "multa_penalidad",
      severity: "alta",
      coverage_status: "parcial",
      traceability: {
        reason_codes: ["multa_penalidad", "evidencia_incompleta"],
        best_snippet: "Aplicarán multas diarias por incumplimiento y causales de rescisión ante demoras superiores a 48 horas.",
        source_label: "Condiciones de Contratación",
        page_from: 11,
      },
    },
    {
      tender_id: "TDR-2026-00255",
      tender_title: "Servicios de soporte de infraestructura de red",
      org_name: "ANEP",
      published_at: "2026-03-26T08:15:00Z",
      deadline_at: "2026-04-27T12:00:00Z",
      risk_score: 68,
      primary_risk_type: "evidencia_incompleta",
      severity: "media",
      coverage_status: "incompleta",
      traceability: {
        reason_codes: ["evidencia_incompleta", "plazo"],
        best_snippet: "Solo 1 de 3 documentos relevantes se encuentra parseado; la cláusula de reajuste no está trazada aún.",
        source_label: "Snapshot documental",
        page_from: null,
      },
    },
    {
      tender_id: "TDR-2026-00173",
      tender_title: "Arrendamiento de equipamiento de impresión institucional",
      org_name: "Intendencia de Montevideo",
      published_at: "2026-03-14T14:20:00Z",
      deadline_at: "2026-04-25T16:00:00Z",
      risk_score: 55,
      primary_risk_type: "garantia",
      severity: "media",
      coverage_status: "suficiente",
      traceability: {
        reason_codes: ["garantia"],
        best_snippet: "Garantía de fiel cumplimiento equivalente al 10% del monto adjudicado durante toda la vigencia del contrato.",
        source_label: "Pliego General",
        page_from: 5,
      },
    },
  ];

  window.RiskRadarV2MockData = {
    listRiskItems() {
      return structuredClone(DEMO_RISKS);
    },
  };
})();
