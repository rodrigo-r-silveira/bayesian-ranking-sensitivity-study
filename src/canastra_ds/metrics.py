"""Métricas estatísticas: Gini, Corte Dinâmico D-H1, Funil Binomial e Média Bayesiana."""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np
import pandas as pd
from scipy import stats

Z_95 = 1.96


def gini_coefficient(values: Sequence[float] | np.ndarray) -> float:
    """
    Calcula o Índice de Gini de concentração de participações.
    Retorna 0.0 para distribuição perfeitamente igualitária e tende a 1.0 na concentração extrema.
    """
    arr = np.sort(np.asarray(values, dtype=float))
    n = len(arr)
    if n == 0 or arr.sum() <= 0:
        return 0.0
    if np.any(arr < 0):
        raise ValueError("gini_coefficient requer valores não negativos.")
    idx = np.arange(1, n + 1, dtype=float)
    return float(((2.0 * idx - n - 1.0) * arr).sum() / (n * arr.sum()))


def calcular_corte_dh1(
    n_partidas: int,
    elenco_p: int,
    piso_abs: int = 4,
    piso_pct: float = 0.15,
    teto_pct: float = 0.20,
    k_esperanca: float = 0.55,
) -> int:
    """
    Calcula o corte mínimo de elegibilidade pelo Modelo D-H1 (Faixa Dinâmica Limitada):
      Corte = max(piso_abs, min(floor(teto_pct * N), max(floor(piso_pct * N), floor(k * (6/P) * N))))
    """
    if n_partidas <= 0:
        return piso_abs
    p_efetivo = max(6, int(elenco_p))
    piso_rel = math.floor(n_partidas * piso_pct)
    teto_rel = math.floor(n_partidas * teto_pct)
    dinamico = math.floor(k_esperanca * (6.0 / p_efetivo) * n_partidas)
    return int(max(piso_abs, min(teto_rel, max(piso_rel, dinamico))))


def limites_binomiais_95(jogos: float) -> tuple[float, float, float]:
    """
    Retorna (lower_95_pct, upper_95_pct, erro_padrao_pct) para p = 0.50 em v partidas.
    """
    if jogos <= 0:
        return (0.0, 100.0, 50.0)
    se_pct = 50.0 / math.sqrt(jogos)
    margem = Z_95 * se_pct
    return (max(0.0, 50.0 - margem), min(100.0, 50.0 + margem), se_pct)


def calcular_score_bayesiano(
    vitorias: float, jogos: float, m: float, media_global_c: float = 0.50
) -> float:
    """
    Aplica a Média Bayesiana (Shrinkage) sobre a taxa de vitórias:
      Score = (vitorias + m * C) / (jogos + m)
    Retorna o score em escala percentual [0, 100].
    """
    denom = jogos + m
    if denom <= 0:
        return media_global_c * 100.0
    return float(((vitorias + m * media_global_c) / denom) * 100.0)


def estimar_empirical_bayes(
    df_valid: pd.DataFrame, min_jogos: int = 20
) -> dict[str, float]:
    """
    Decompõe a variância observada do win rate pelo Método dos Momentos (Beta-Binomial):
      E[(R_i - 0.5)^2] = tau^2 + 0.25 / v_i
    """
    amostra = df_valid[df_valid["jogos"] >= min_jogos]
    mse_obs = float(np.mean((amostra["win_rate"] - 0.50) ** 2))
    var_binomial = float(np.mean(0.25 / amostra["jogos"]))
    tau2 = max(0.0, mse_obs - var_binomial)
    corr_r, p_val = stats.pearsonr(amostra["jogos"], amostra["win_rate"])

    return {
        "n_temporadas": int(len(amostra)),
        "dp_observado_pct": round(math.sqrt(mse_obs) * 100.0, 2),
        "dp_ruido_binomial_pct": round(math.sqrt(var_binomial) * 100.0, 2),
        "tau_habilidade_pct": round(math.sqrt(tau2) * 100.0, 2),
        "corr_jogos_winrate": round(float(corr_r), 3),
        "corr_pvalue": round(float(p_val), 4),
    }


def persistencia_carreira(
    df_valid: pd.DataFrame, min_jogos_carreira: int = 150
) -> pd.DataFrame:
    """Avalia persistência de habilidade na carreira acumulada (teste z binomial)."""
    car = df_valid.groupby("jogador_id", as_index=False).agg(
        edicoes=("ano", "count"),
        jogos=("jogos", "sum"),
        vitorias=("vitorias", "sum"),
    )
    car = car[car["jogos"] >= min_jogos_carreira].copy()
    car["wr_pct"] = (car["vitorias"] / car["jogos"] * 100.0).round(2)
    car["z_score"] = (
        (car["vitorias"] / car["jogos"] - 0.50) / np.sqrt(0.25 / car["jogos"])
    ).round(2)
    car["p_valor_bilateral"] = (
        2.0 * (1.0 - stats.norm.cdf(np.abs(car["z_score"])))
    ).round(4)
    return car.sort_values("wr_pct", ascending=False).reset_index(drop=True)

