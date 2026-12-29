"""Carregamento, auditoria de qualidade e preparação da base anonimizada."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

DEFAULT_RAW_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "raw" / "historico_campeonatos.csv"
)


def carregar_dados(
    csv_path: Path | str = DEFAULT_RAW_PATH,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Carrega a base anonimizada jogador x edição e retorna:
      - df_raw: base completa (incluindo edições sem contagem de jogos e inativos)
      - df_valid: edições FINALIZADAS com contagem de jogos e participantes ativos/lendas
    """
    df_raw = pd.read_csv(csv_path)

    soma_vagas = df_raw.groupby("ano")["jogos"].sum()
    n_detalhadas = df_raw.groupby("ano")["n_partidas_detalhadas"].max()

    n_por_ano: dict[int, int] = {}
    for ano in df_raw["ano"].unique():
        ano_int = int(ano)
        if n_detalhadas[ano] > 0:
            n_por_ano[ano_int] = int(n_detalhadas[ano])
        elif soma_vagas[ano] > 0:
            n_por_ano[ano_int] = int(round(soma_vagas[ano] / 6.0))
        else:
            n_por_ano[ano_int] = 0

    df_raw["total_partidas_n"] = df_raw["ano"].map(n_por_ano)

    df_valid = df_raw[
        (df_raw["status_edicao"] == "FINALIZADO")
        & (df_raw["total_partidas_n"] > 0)
        & (df_raw["jogador_status"] != "INATIVO")
        & (df_raw["jogos"] > 0)
    ].copy()

    df_valid["win_rate"] = df_valid["vitorias"] / df_valid["jogos"]
    df_valid["win_rate_pct"] = (df_valid["win_rate"] * 100.0).round(2)
    df_valid["participacao_pct"] = (
        df_valid["jogos"] / df_valid["total_partidas_n"] * 100.0
    ).round(2)

    return df_raw, df_valid


def audit_summary(df_raw: pd.DataFrame, df_valid: pd.DataFrame) -> dict[str, int]:
    """Retorna métricas resumidas de auditoria de dados."""
    edicoes_sem_jogos = int(
        df_raw.groupby("ano")["total_partidas_n"].max().eq(0).sum()
    )
    inativos_com_jogos = int(
        ((df_raw["jogador_status"] == "INATIVO") & (df_raw["jogos"] > 0)).sum()
    )
    edicoes_ativas = int(
        df_raw[df_raw["status_edicao"] == "ATIVO"]["ano"].nunique()
    )

    return {
        "registros_brutos": int(len(df_raw)),
        "edicoes_totais": int(df_raw["ano"].nunique()),
        "edicoes_sem_contagem_jogos": edicoes_sem_jogos,
        "edicoes_ativas": edicoes_ativas,
        "inativos_com_jogos_filtrados": inativos_com_jogos,
        "registros_analiticos_validos": int(len(df_valid)),
        "edicoes_analiticas_finalizadas": int(df_valid["ano"].nunique()),
        "jogadores_unicos_validos": int(df_valid["jogador_id"].nunique()),
    }

