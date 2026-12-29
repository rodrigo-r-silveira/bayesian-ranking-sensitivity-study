"""Geração de gráficos PNG (300 DPI) 100% anonimizados para o portfólio."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

COR_VERDE = "#014a24"
COR_ESMERALDA = "#10b981"
COR_OURO = "#f59e0b"
COR_VERMELHO = "#dc2626"
COR_CINZA = "#64748b"


def gerar_todos_graficos(
    df_valid: pd.DataFrame,
    resumo: pd.DataFrame,
    sim_modelos: pd.DataFrame,
    output_dir: Path,
) -> list[Path]:
    """Gera os 4 gráficos principais do estudo (somente IDs anonimizados P01..P34)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "axes.edgecolor": "#cbd5e1",
            "axes.linewidth": 0.9,
        }
    )

    saved: list[Path] = []

    # 1. Concentração Top 6 vs. Restante + Inflação no Corte de 20%
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=220)
    anos_str = resumo["ano"].astype(str)

    ax1.bar(anos_str, resumo["top6_pct_vagas"], color=COR_OURO, label="Top 6 (1 mesa)")
    ax1.bar(
        anos_str,
        100.0 - resumo["top6_pct_vagas"],
        bottom=resumo["top6_pct_vagas"],
        color="#cbd5e1",
        label="Restante do elenco",
    )
    ax1.axhline(50, color=COR_VERDE, linestyle="--", linewidth=1.2, alpha=0.8)
    ax1.set_title("Concentração de Vagas: Top 6 vs. Restante (%)", fontweight="bold")
    ax1.set_ylabel("% de Todas as Vagas (6×N)")
    ax1.tick_params(axis="x", rotation=45)
    ax1.legend(loc="lower right", frameon=True)

    cores_inf = [COR_VERMELHO if a >= 2023 else COR_OURO for a in resumo["ano"]]
    ax2.bar(anos_str, resumo["inflacao_corte_20"], color=cores_inf)
    for i, val in enumerate(resumo["inflacao_corte_20"]):
        ax2.text(i, val + 0.35, f"+{val}j", ha="center", fontsize=8.5, fontweight="bold")
    ax2.set_title("Inflação Direta no Corte de 20% Causada pelo Top 6", fontweight="bold")
    ax2.set_ylabel("Jogos extras adicionados ao corte")
    ax2.tick_params(axis="x", rotation=45)

    p1 = output_dir / "01_concentracao_top6_e_inflacao.png"
    fig.tight_layout()
    fig.savefig(p1, bbox_inches="tight")
    plt.close(fig)
    saved.append(p1)

    # 2. Risco de Falsos Positivos por Modelo de Corte
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=220)
    sim_plot = sim_modelos[sim_modelos["modelo"] != "Atual (20% N)"].sort_values(
        "invasoes_top3", ascending=True
    )
    y_pos = np.arange(len(sim_plot))
    cores = [
        COR_ESMERALDA if v == 0 else COR_VERMELHO
        for v in sim_plot["invasoes_abaixo_15pct"]
    ]
    ax.barh(y_pos, sim_plot["invasoes_top3"], color=cores, alpha=0.35, label="Total Invasões Top 3")
    ax.barh(y_pos, sim_plot["invasoes_top1"], color=cores, alpha=0.95, label="Títulos (#1) Tomados")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(sim_plot["modelo"], fontsize=9.5)
    for i, (_, r) in enumerate(sim_plot.iterrows()):
        ax.text(
            r["invasoes_top3"] + 0.25,
            i,
            f"{r['invasoes_top3']} Top 3 ({r['invasoes_top1']} #1)",
            va="center",
            fontsize=9,
            fontweight="bold",
        )
    ax.set_xlim(0, 17.5)
    ax.set_xlabel("Ocorrências em 15 Edições Finalizadas (2009–2026)")
    ax.set_title("Análise de Risco: Falsos Positivos por Modelo de Corte", fontweight="bold")
    ax.legend(loc="lower right")

    p2 = output_dir / "02_risco_invasoes_por_modelo.png"
    fig.tight_layout()
    fig.savefig(p2, bbox_inches="tight")
    plt.close(fig)
    saved.append(p2)

    # 3. Funil Binomial (IC 95%) com Cotas 15% e 20%
    fig, ax = plt.subplots(figsize=(11, 5.8), dpi=220)
    max_j = max(125, int(df_valid["jogos"].max()) + 5)
    v_grid = np.linspace(1, max_j, 250)
    margem_95 = 1.96 * (50.0 / np.sqrt(v_grid))
    upper = np.minimum(100.0, 50.0 + margem_95)
    lower = np.maximum(0.0, 50.0 - margem_95)

    ax.fill_between(v_grid, lower, upper, color=COR_OURO, alpha=0.18, label="Faixa Normal 95% (Binomial)")
    ax.plot(v_grid, upper, color=COR_OURO, linewidth=1.3, alpha=0.8)
    ax.plot(v_grid, lower, color=COR_OURO, linewidth=1.3, alpha=0.8)
    ax.axhline(50, color=COR_CINZA, linestyle="--", linewidth=1.1)

    n_medio = float(resumo["N"].mean())
    cota15_med = int(np.floor(0.15 * n_medio))
    cota20_med = int(np.floor(0.20 * n_medio))
    ax.axvline(cota15_med, color=COR_OURO, linestyle="--", linewidth=1.8, label=f"Cota 15% (méd. ~{cota15_med}j)")
    ax.axvline(cota20_med, color=COR_ESMERALDA, linestyle="--", linewidth=1.8, label=f"Cota 20% (méd. ~{cota20_med}j)")

    z_pts = (df_valid["win_rate_pct"] - 50.0) / (50.0 / np.sqrt(df_valid["jogos"]))
    outliers = df_valid[np.abs(z_pts) > 1.96]
    normais = df_valid[np.abs(z_pts) <= 1.96]

    ax.scatter(normais["jogos"], normais["win_rate_pct"], c=COR_ESMERALDA, alpha=0.55, s=34, label="Dentro do IC 95%")
    ax.scatter(outliers["jogos"], outliers["win_rate_pct"], c=COR_VERMELHO, edgecolors="white", linewidth=0.8, s=62, zorder=5, label="Fora do IC 95% (Outliers)")

    for _, r in outliers[outliers["win_rate_pct"] > 50].nlargest(6, "win_rate_pct").iterrows():
        ax.annotate(
            f"{r['jogador_id']} '{str(int(r['ano']))[-2:]} ({int(r['jogos'])}j)",
            (r["jogos"], r["win_rate_pct"]),
            xytext=(6, 4),
            textcoords="offset points",
            fontsize=8.5,
            fontweight="bold",
        )

    ax.set_xlim(0, max_j + 5)
    ax.set_ylim(0, 105)
    ax.set_xlabel("Número de Partidas Jogadas na Edição (v)")
    ax.set_ylabel("Aproveitamento (%)")
    ax.set_title("Funil Binomial (3×3): Variância por Volume de Jogos e Cotas 15% / 20%", fontweight="bold")
    ax.legend(loc="lower right", fontsize=8.8)

    p3 = output_dir / "03_funil_binomial_95.png"
    fig.tight_layout()
    fig.savefig(p3, bbox_inches="tight")
    plt.close(fig)
    saved.append(p3)

    # 4. Efeito do Shrinkage Bayesiano em Disputas Apertadas (IDs anonimizados)
    fig, ax = plt.subplots(figsize=(9.5, 4.8), dpi=220)
    casos = [
        ("2023 · P10 (95j)", 58.95, (56 + 30 * 0.5) / (95 + 30) * 100),
        ("2023 · P14 (34j)", 61.76, (21 + 30 * 0.5) / (34 + 30) * 100),
        ("2016 · P16 (67j)", 61.19, (41 + 17 * 0.5) / (67 + 17) * 100),
        ("2016 · P30 (26j)", 61.54, (16 + 17 * 0.5) / (26 + 17) * 100),
        ("2011 · P11 (86j)", 61.63, (53 + 23 * 0.5) / (86 + 23) * 100),
        ("2011 · P22 (24j)", 62.50, (15 + 23 * 0.5) / (24 + 23) * 100),
    ]
    x = np.arange(len(casos))
    w = 0.36
    ax.bar(x - w / 2, [c[1] for c in casos], width=w, color=COR_CINZA, alpha=0.75, label="Aproveitamento Bruto (%)")
    ax.bar(x + w / 2, [c[2] for c in casos], width=w, color=COR_VERDE, label="Score Bayesiano (m = Corte D-H1)")
    ax.set_xticks(x)
    ax.set_xticklabels([c[0] for c in casos], rotation=20, ha="right", fontsize=8.8)
    ax.set_ylim(50, 66)
    ax.set_ylabel("Índice (%)")
    ax.set_title("Shrinkage Bayesiano em Disputas Apertadas (Alto Volume vs. Limite do Corte)", fontweight="bold")
    ax.legend()

    p4 = output_dir / "04_shrinkage_bayesiano_casos.png"
    fig.tight_layout()
    fig.savefig(p4, bbox_inches="tight")
    plt.close(fig)
    saved.append(p4)

    return saved

