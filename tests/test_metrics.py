"""Testes unitários das propriedades matemáticas e integridade do pipeline."""

import pytest

from canastra_ds.data import carregar_dados
from canastra_ds.metrics import (
    calcular_corte_dh1,
    calcular_score_bayesiano,
    gini_coefficient,
    limites_binomiais_95,
)


class TestGiniCoefficient:
    def test_distribuicao_perfeitamente_igualitaria_retorna_zero(self) -> None:
        assert gini_coefficient([10, 10, 10, 10, 10]) == pytest.approx(0.0)

    def test_concentracao_alta_maior_que_distribuicao_equilibrada(self) -> None:
        desigual = gini_coefficient([1, 1, 1, 1, 100])
        equilibrado = gini_coefficient([18, 20, 21, 22, 23])
        assert desigual > 0.7
        assert equilibrado < 0.1
        assert desigual > equilibrado

    def test_valores_negativos_disparam_erro(self) -> None:
        with pytest.raises(ValueError):
            gini_coefficient([-1, 5, 10])


class TestCorteDinamicoDH1:
    def test_inicio_de_torneio_respeita_piso_absoluto_4(self) -> None:
        assert calcular_corte_dh1(n_partidas=3, elenco_p=13) == 4
        assert calcular_corte_dh1(n_partidas=0, elenco_p=10) == 4

    def test_elenco_enxuto_trava_no_teto_de_20_porcento(self) -> None:
        # P=15 -> 0.55 * (6/15) = 22% -> deve travar em floor(20% * 100) = 20
        assert calcular_corte_dh1(n_partidas=100, elenco_p=15) == 20

    def test_elenco_cheio_trava_no_piso_relativo_de_15_porcento(self) -> None:
        # P=24 -> 0.55 * (6/24) = 13.75% -> deve travar em floor(15% * 203) = 30
        assert calcular_corte_dh1(n_partidas=203, elenco_p=24) == 30

    def test_elenco_medio_desliza_entre_15_e_20_porcento(self) -> None:
        # P=20, N=126 -> 0.55 * (6/20) * 126 = 20.79 -> floor = 20
        corte = calcular_corte_dh1(n_partidas=126, elenco_p=20)
        assert corte == 20
        assert 18 <= corte <= 25


class TestMediaBayesiana:
    def test_puxa_aproveitamento_extremo_em_direcao_a_media_global(self) -> None:
        score = calcular_score_bayesiano(vitorias=12, jogos=15, m=20, media_global_c=0.50)
        assert 50.0 < score < 80.0

    def test_maior_volume_com_mesma_taxa_acima_de_50_tem_score_maior(self) -> None:
        score_20j = calcular_score_bayesiano(vitorias=12, jogos=20, m=20, media_global_c=0.50)
        score_80j = calcular_score_bayesiano(vitorias=48, jogos=80, m=20, media_global_c=0.50)
        assert score_20j == pytest.approx(55.0)
        assert score_80j == pytest.approx(58.0)
        assert score_80j > score_20j

    def test_taxa_exatamente_50_permanece_50(self) -> None:
        assert calcular_score_bayesiano(vitorias=15, jogos=30, m=25, media_global_c=0.50) == pytest.approx(50.0)


class TestFunilBinomial:
    def test_envelope_estreita_conforme_aumenta_volume_de_jogos(self) -> None:
        low10, high10, se10 = limites_binomiais_95(10)
        low60, high60, se60 = limites_binomiais_95(60)
        assert (high10 - low10) > (high60 - low60)
        assert se10 > se60


class TestDatasetAnonimizado:
    def test_dataset_sem_pii_e_com_15_edicoes_finalizadas(self) -> None:
        df_raw, df_valid = carregar_dados()
        assert "jogador_nome" not in df_raw.columns
        assert df_valid["jogador_id"].str.match(r"^P\d{2}$").all()
        assert df_valid["ano"].nunique() == 15
        assert (df_valid["vitorias"] <= df_valid["jogos"]).all()

