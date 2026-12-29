"""CLI principal: executa todo o pipeline, salva tabelas processadas e gráficos PNG."""

from __future__ import annotations

from pathlib import Path

from .data import audit_summary, carregar_dados
from .metrics import estimar_empirical_bayes, persistencia_carreira
from .simulation import (
    comparar_top3_cenarios,
    diagnostico_por_edicao,
    simular_modelos_corte,
)
from .viz import gerar_todos_graficos

ROOT_DIR = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
FIGURES_DIR = ROOT_DIR / "reports" / "figures"


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 76)
    print("ESTUDO ESTATÍSTICO — RANKING 3 vs 3 (BASE ANONIMIZADA P01..P34)")
    print("=" * 76)

    df_raw, df_valid = carregar_dados()
    audit = audit_summary(df_raw, df_valid)
    print("\n[1] Auditoria de Dados:")
    for k, v in audit.items():
        print(f"    {k}: {v}")

    resumo = diagnostico_por_edicao(df_valid)
    resumo.to_csv(PROCESSED_DIR / "01_diagnostico_edicoes.csv", index=False)
    print("\n[2] Diagnóstico + Concentração Top 6 + Inflação no Corte 20%:")
    print(
        resumo[
            ["ano", "N", "P", "mediana", "gini", "top6_pct_vagas", "inflacao_corte_20"]
        ].to_string(index=False)
    )

    sim = simular_modelos_corte(df_valid, resumo)
    sim.to_csv(PROCESSED_DIR / "02_simulacao_modelos_corte.csv", index=False)
    print("\n[3] Sensibilidade de Corte (Modelos A–D vs. 20%):")
    print(sim.to_string(index=False))

    eb = estimar_empirical_bayes(df_valid, min_jogos=20)
    print("\n[4] Empirical Bayes (Beta-Binomial, >= 20 jogos):")
    for k, v in eb.items():
        print(f"    {k}: {v}")

    carreira = persistencia_carreira(df_valid, min_jogos_carreira=150)
    carreira.to_csv(PROCESSED_DIR / "03_persistencia_carreira.csv", index=False)

    cenarios = comparar_top3_cenarios(df_valid, resumo)
    cenarios.to_csv(PROCESSED_DIR / "04_impacto_top3_cenarios.csv", index=False)
    print("\n[5] Impacto no Top 3 vs. Pódio Real de Cada Edição:")
    print(
        f"    Só D-H1:      {int(cenarios['muda_so_dh1'].sum())}/15 edições\n"
        f"    Só Bayesiana: {int(cenarios['muda_so_bayes'].sum())}/15 edições\n"
        f"    Ambos:        {int(cenarios['muda_ambos'].sum())}/15 edições"
    )

    paths = gerar_todos_graficos(df_valid, resumo, sim, FIGURES_DIR)
    print("\n[6] Gráficos PNG gerados:")
    for p in paths:
        print(f"    - {p.relative_to(ROOT_DIR)}")


if __name__ == "__main__":
    main()

