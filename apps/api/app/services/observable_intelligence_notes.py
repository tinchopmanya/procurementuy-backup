from __future__ import annotations


class ObservableIntelligenceNotes:
    @staticmethod
    def insufficient_note(subject_label: str) -> str:
        return f"El contexto observable de {subject_label.strip()} sigue siendo insuficiente para una lectura firme."

    @staticmethod
    def partial_note(subject_label: str) -> str:
        return f"El contexto observable de {subject_label.strip()} sigue siendo parcial."

    @staticmethod
    def missing_context_note(subject_label: str) -> str:
        return f"No se observo contexto suficiente de {subject_label.strip()} en el contexto actual."

    @staticmethod
    def visible_evidence_note(subject_label: str) -> str:
        return f"Hay evidencia visible de {subject_label.strip()} en el contexto actual."

    @staticmethod
    def limited_comparability_note(subject_label: str) -> str:
        return f"La comparabilidad observable de {subject_label.strip()} sigue siendo limitada."

    @staticmethod
    def no_observed_signal_note(subject_label: str) -> str:
        return f"No se observaron senales suficientes de {subject_label.strip()} en el contexto actual."

    @staticmethod
    def count_markers(*markers: int | bool | None) -> int:
        total = 0
        for marker in markers:
            if isinstance(marker, bool):
                total += 1 if marker else 0
            elif isinstance(marker, int) and marker > 0:
                total += marker
        return total
