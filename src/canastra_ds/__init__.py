"""Pacote de análise estatística de elegibilidade e ranking em torneios 3 vs 3."""

from .data import audit_summary, carregar_dados
from .metrics import (
    calcular_corte_dh1,
    calcular_score_bayesiano,
    estimar_empirical_bayes,
    gini_coefficient,
    limites_binomiais_95,
    persistencia_carreira,
)
from .simulation import (
    comparar_top3_cenarios,
    diagnostico_por_edicao,
    simular_modelos_corte,
)

__all__ = [
    "audit_summary",
    "carregar_dados",
    "gini_coefficient",
    "calcular_corte_dh1",
    "limites_binomiais_95",
    "calcular_score_bayesiano",
    "estimar_empirical_bayes",
    "persistencia_carreira",
    "diagnostico_por_edicao",
    "simular_modelos_corte",
    "comparar_top3_cenarios",
]

