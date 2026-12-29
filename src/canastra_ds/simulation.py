"""Simulações históricas: concentração Top 6, sensibilidade de corte (A–D) e impacto Top 3."""

from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from .metrics import calcular_corte_dh1, gini_coefficient


def ordenar_bruto(df_elig: pd.DataFrame) -> pd.DataFrame:
    """Ordena participantes elegíveis pelo aproveitamento bruto."""
    return df_elig.sort_values(
        by=["win_rate_pct", "jogos", "jogador_id"],
        ascending=[False, False, True],
    ).reset_index(drop=True)


def ordenar_bayesiano(
    df_elig: pd.DataFrame, m: float, media_global_c: float
) -> pd.DataFrame:
    """Ordena participantes elegíveis pelo Score Bayesiano."""
    out = df_elig.copy()
    out["score_bayesiano"] = (
        (out["vitorias"] + m * media_global_c) / (out["jogos"] + m) * 100.0
    )
    return out.sort_values(
        by=["score_bayesiano", "jogos", "jogador_id"],
        ascending=[False, False, True],
    ).reset_index(drop=True)


def diagnostico_por_edicao(df_valid: pd.DataFrame) -> pd.DataFrame:
    """
    Calcula estatísticas descritivas, Índice de Gini, concentração Top 6 / Top 8 / Bottom 50%
    e a simulação contrafactual da inflação no corte de 20% causada pelo Top 6.
    """
    linhas = []
    for ano, grp in df_valid.groupby("ano"):
        g_sorted = grp.sort_values("jogos", ascending=False)
        jogos = g_sorted["jogos"].to_numpy()
        n_partidas = int(g_sorted["total_partidas_n"].iloc[0])
        p_unico = len(jogos)
        total_vagas = int(jogos.sum())

        q1, med, q3 = np.percentile(jogos, [25, 50, 75])
        media = float(np.mean(jogos))
        dp = float(np.std(jogos, ddof=1)) if p_unico > 1 else 0.0

        top6 = jogos[:6]
        top8 = jogos[:8]
        resto = jogos[6:]
        bot50 = jogos[p_unico - (p_unico // 2) :]

        pct_top6 = (top6.sum() / total_vagas) * 100.0
        pct_top8 = (top8.sum() / total_vagas) * 100.0
        pct_bot50 = (bot50.sum() / total_vagas) * 100.0

        media_top6 = float(top6.mean())
        media_resto = float(resto.mean()) if len(resto) > 0 else media
        razao_ritmo = media_top6 / media_resto if media_resto > 0 else 1.0

        n_base = (p_unico * media_resto) / 6.0
        corte20_real = max(1, int(np.floor(0.20 * n_partidas)))
        corte20_sem_infl = max(1, int(np.floor(0.20 * n_base)))

        min_hist = g_sorted["minimo_jogos_hist"].iloc[0]
        corte_real_hist = int(min_hist) if pd.notna(min_hist) else corte20_real

        linhas.append(
            {
                "ano": int(ano),
                "N": n_partidas,
                "P": p_unico,
                "vagas": total_vagas,
                "media": round(media, 1),
                "mediana": round(float(med), 1),
                "dp": round(dp, 1),
                "iqr": round(float(q3 - q1), 1),
                "max_jogos": int(jogos[0]),
                "max_pct_n": round((jogos[0] / n_partidas) * 100.0, 1),
                "indice_fominha": round(jogos[0] / med, 2),
                "gini": round(gini_coefficient(jogos), 2),
                "top6_pct_vagas": round(pct_top6, 1),
                "top8_pct_vagas": round(pct_top8, 1),
                "bot50_pct_vagas": round(pct_bot50, 1),
                "media_top6": round(media_top6, 1),
                "media_resto": round(media_resto, 1),
                "razao_top6_resto": round(razao_ritmo, 2),
                "n_base_sem_top6": round(n_base, 1),
                "partidas_extras_top6": int(round(n_partidas - n_base)),
                "corte20_sem_inflacao": corte20_sem_infl,
                "corte20_real": corte20_real,
                "inflacao_corte_20": corte20_real - corte20_sem_infl,
                "corte_real_hist": corte_real_hist,
            }
        )

    return pd.DataFrame(linhas)


def simular_modelos_corte(
    df_valid: pd.DataFrame, resumo: pd.DataFrame
) -> pd.DataFrame:
    """
    Compara a regra atual (20% N) contra os Modelos A, B, C e D-H1,
    quantificando entradas (falsos negativos recuperados) e invasões no Top 3 / #1.
    """
    modelos: dict[str, Callable[[pd.Series, np.ndarray], int]] = {
        "Atual (20% N)": lambda r, _: max(1, int(np.floor(0.20 * r["N"]))),
        "A2 (1/6 = 16,67% N)": lambda r, _: max(4, int(np.floor((1 / 6) * r["N"]))),
        "A1 / D3 (15% N, mín. 4j)": lambda r, _: max(4, int(np.floor(0.15 * r["N"]))),
        "D-H1 (Dinâmico 15%–20%)": lambda r, _: calcular_corte_dh1(
            int(r["N"]), int(r["P"])
        ),
        "B3 (k=0,35 × 6/P)": lambda r, _: max(
            1, int(np.floor(0.35 * (6.0 / r["P"]) * r["N"]))
        ),
        "B2 (k=0,30 × 6/P)": lambda r, _: max(
            1, int(np.floor(0.30 * (6.0 / r["P"]) * r["N"]))
        ),
        "B1 (k=0,25 × 6/P)": lambda r, _: max(
            1, int(np.floor(0.25 * (6.0 / r["P"]) * r["N"]))
        ),
        "C2 (50% Mediana)": lambda r, _: max(1, int(np.floor(0.50 * r["mediana"]))),
        "C1 (40% Mediana)": lambda r, _: max(1, int(np.floor(0.40 * r["mediana"]))),
        "C3 (Q1 / 25º perc.)": lambda _, j: max(1, int(np.floor(np.percentile(j, 25)))),
    }

    resultados = []
    for nome_mod, fn_corte in modelos.items():
        entradas = 0
        saidas = 0
        invasoes_top3 = 0
        invasoes_top1 = 0
        invasoes_abaixo_15 = 0

        for _, row in resumo.iterrows():
            ano = int(row["ano"])
            grp = df_valid[df_valid["ano"] == ano]
            jogos_arr = grp["jogos"].to_numpy()

            corte_base = max(1, int(np.floor(0.20 * row["N"])))
            corte_mod = fn_corte(row, jogos_arr)

            elig_base = ordenar_bruto(grp[grp["jogos"] >= corte_base])
            elig_mod = ordenar_bruto(grp[grp["jogos"] >= corte_mod])

            ids_base = set(elig_base["jogador_id"])
            ids_mod = set(elig_mod["jogador_id"])

            novos = ids_mod - ids_base
            entradas += len(novos)
            saidas += len(ids_base - ids_mod)

            for pos, (_, p_row) in enumerate(elig_mod.head(3).iterrows(), start=1):
                if p_row["jogador_id"] in novos:
                    invasoes_top3 += 1
                    if pos == 1:
                        invasoes_top1 += 1
                    if p_row["participacao_pct"] < 15.0:
                        invasoes_abaixo_15 += 1

        resultados.append(
            {
                "modelo": nome_mod,
                "entradas_vs_20": entradas,
                "saidas_vs_20": saidas,
                "invasoes_top3": invasoes_top3,
                "invasoes_top1": invasoes_top1,
                "invasoes_abaixo_15pct": invasoes_abaixo_15,
            }
        )

    return pd.DataFrame(resultados)


def comparar_top3_cenarios(
    df_valid: pd.DataFrame, resumo: pd.DataFrame
) -> pd.DataFrame:
    """
    Compara o pódio real histórico de cada edição contra 3 cenários:
      1) Só Corte D-H1 (bruto)
      2) Só Média Bayesiana (mantendo corte real de cada edição, m = corte_real)
      3) Ambos (D-H1 + Média Bayesiana, m = corte_dh1)
    """
    linhas = []
    for _, row in resumo.iterrows():
        ano = int(row["ano"])
        grp = df_valid[df_valid["ano"] == ano]
        c_global = float(grp["vitorias"].sum() / grp["jogos"].sum())

        corte_real = int(row["corte_real_hist"])
        corte_dh1 = calcular_corte_dh1(int(row["N"]), int(row["P"]))

        base_elig = grp[grp["jogos"] >= corte_real]
        dh1_elig = grp[grp["jogos"] >= corte_dh1]

        top_real = ordenar_bruto(base_elig).head(3)
        top_dh1 = ordenar_bruto(dh1_elig).head(3)
        top_bayes = ordenar_bayesiano(base_elig, m=corte_real, media_global_c=c_global).head(3)
        top_ambos = ordenar_bayesiano(dh1_elig, m=corte_dh1, media_global_c=c_global).head(3)

        ids_real = list(top_real["jogador_id"])
        linhas.append(
            {
                "ano": ano,
                "corte_real": corte_real,
                "corte_dh1": corte_dh1,
                "muda_so_dh1": list(top_dh1["jogador_id"]) != ids_real,
                "muda_so_bayes": list(top_bayes["jogador_id"]) != ids_real,
                "muda_ambos": list(top_ambos["jogador_id"]) != ids_real,
                "top3_real": " | ".join(top_real["jogador_id"]),
                "top3_so_dh1": " | ".join(top_dh1["jogador_id"]),
                "top3_so_bayes": " | ".join(top_bayes["jogador_id"]),
                "top3_ambos": " | ".join(top_ambos["jogador_id"]),
            }
        )

    return pd.DataFrame(linhas)

