# 🃏 Otimização Estatística de Ranking em Jogos 3×3: Sensibilidade de Corte, Efeito Pareto e Média Bayesiana

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-336791?logo=postgresql&logoColor=white)
![Pytest](https://img.shields.io/badge/Tests-Pytest-0A9EDC?logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-10B981)
![Privacy](https://img.shields.io/badge/Data-100%25%20Anonimizado%20(LGPD)-014A24)

> **Case de Portfólio em Ciência de Dados (Estatística Aplicada a Esportes e Jogos)**  
> Análise ponta a ponta de **20 edições (2005–2027, 1.797 partidas, 10.766 vagas)** de um torneio amador de Canastra em formato **3 vs 3** (exatamente 6 vagas por partida), cobrindo extração SQL com *privacy-by-design*, modelagem estatística em Python, testes unitários (`pytest`), *Data Storytelling* executivo e entrega em produto web.

---

## 🎯 Impacto de Negócio — Antes vs. Depois

| Métrica de Impacto | ❌ Antes (`20% Fixo`) | ⚠️ Redução Ingênua (`k≤0,35` ou Mediana) | ✅ Depois (`D-H1` + Bayesiano) |
|---|---|---|---|
| **Falsos Negativos** *(regulares 15%–20% cortados)* | **14 participações cortadas** (21–34 jogos) | 0 | **+9 a +14 regulares recuperados** |
| **Falsos Positivos** *(invasões <15% no Top 3)* | 0 | **7 a 14 invasões (4–7 títulos roubados)** | **0 invasões abaixo de 15%** |
| **Estabilidade de Pódio** *(45 vagas em 15 edições)* | Referência rígida | Queda severa (75%–84%) | **95,6% (D-H1) / 93,3% (D-H1 + Bayes)** |
| **Proteção de Início de Edição** *(ex.: ED20, $N=3$)* | Libera líder oficial com 1 jogo | Libera líder oficial com 1 jogo | **Piso absoluto de 4 jogos** |
| **Justiça Volume × Aproveitamento** | Empate técnico favorece quem jogou menos | Distorção extrema por amostra curta | **Score Bayesiano ($m = \text{Corte}$) protege alto volume** |

### 📊 Principais Evidências Visuais (Dados 100% Anonimizados)

#### 1. Como um núcleo de 6 jogadores inflaciona o corte de 20% para todo o elenco
![Concentração de Vagas Top 6 e Inflação Direta no Corte de 20%](reports/figures/01_concentracao_top6_e_inflacao.png)

#### 2. Funil Binomial (IC 95%): por que amostras abaixo de 15% distorcem o pódio
![Funil Binomial 3x3 com Cotas de 15% e 20%](reports/figures/03_funil_binomial_95.png)

### Principais Descobertas
1. **Efeito Inflação do Núcleo Top 6 (Pareto / Gini):** Apenas **6 jogadores (~27% do elenco)** preenchem **~50% de todas as vagas** na era moderna (`69%` na era antiga) e **~3,0 das 6 cadeiras** em cada partida granular — inflacionando o corte fixo de 20% em **+7 a +14 jogos** para o restante do elenco.
2. **Fronteira Estatística de Risco em 15%:** Na decomposição *Empirical Bayes* (Beta-Binomial em 183 temporadas $\ge 20$ jogos), o desvio padrão observado (`6,98%`) aproxima-se do ruído binomial puro (`7,46%`). Abaixo de 15% dos jogos, o erro padrão ultrapassa $\pm 13\%$, permitindo vitórias por acaso (ex.: 12V/15J = 80,0% e 12V/14J = 85,7%).
3. **Complementaridade entre Corte `D-H1` e Média Bayesiana:** A Média Bayesiana **não substitui** o corte mínimo de 15% (sozinha não segura um 12/15 = 80%), mas **combinada com `D-H1`** resolve disputas apertadas de volume — permitindo que regulares recém-incluídos entrem no pódio sem tirar o título de quem jogou 86–95 partidas.

---

## 🔒 Governança e Privacidade de Dados (LGPD)

Para publicação segura em portfólio aberto no GitHub, a base passou por **anonimização completa na origem** (`sql/01_extracao_anonimizada.sql`):
- **Sem PII:** remoção integral de nomes reais, apelidos, datas de nascimento, UUIDs de produção e nomes de grupos/família.
- **Pseudonimização embaralhada:** participantes mapeados para `P01`–`P34` via permutação determinística (não alfabética, impedindo engenharia reversa), e edições mapeadas para `ED01`–`ED20`.
- **Testes automatizados de governança:** `tests/test_metrics.py` valida explicitamente a ausência de colunas nominais e o padrão `^P\d{2}$`.

---

## 🗂️ Arquitetura do Projeto

```text
.
├── README.md                          # Documentação executiva e guia de reprodução
├── LICENSE                            # Licença MIT
├── .gitignore                         # Regras Python / Jupyter / ambiente
├── pyproject.toml                     # Empacotamento PEP 621 + config pytest e ruff
├── requirements.txt                   # Dependências para pip / Google Colab
├── data/
│   ├── raw/
│   │   └── historico_campeonatos.csv  # Base anonimizada imutável (357 registros, 20 edições)
│   └── processed/                     # Tabelas analíticas geradas automaticamente pelo CLI
├── sql/
│   └── 01_extracao_anonimizada.sql    # Queries PostgreSQL 17 com anonimização na origem
├── src/
│   └── canastra_ds/
│       ├── __init__.py
│       ├── data.py                    # Carregamento, auditoria e limpeza
│       ├── metrics.py                 # Gini, Corte D-H1, IC 95%, Empirical Bayes, Bayesiano
│       ├── simulation.py              # Contrafactual Top 6, Sensibilidade A–D e Matriz Top 3
│       ├── viz.py                     # Geração dos 4 gráficos PNG (220+ DPI)
│       └── cli.py                     # Pipeline end-to-end (`python -m canastra_ds.cli`)
├── tests/
│   └── test_metrics.py                # Testes unitários das propriedades matemáticas e privacidade
├── notebooks/
│   └── 01_estudo_completo.ipynb       # Notebook narrado passo a passo
└── reports/
    └── figures/                       # Gráficos PNG gerados pelo pipeline
```

---

## 🔬 Metodologia Passo a Passo

1. **Auditoria de Qualidade (`canastra_ds.data`):** Remoção das 4 edições sem contagem de partidas (`ED01`–`ED04`), exclusão de registros `INATIVO` e separação da edição ativa (`ED20`, $N=3$) para teste de borda do piso absoluto.
2. **Concentração e Contrafactual (`canastra_ds.simulation.diagnostico_por_edicao`):** Cálculo do Índice de Gini, fatia Top 6 / Top 8 / Bottom 50% e simulação contrafactual do corte de 20% caso o Top 6 jogasse no ritmo médio do restante do elenco:
   $$N_{\text{base}} = \frac{P \cdot \bar{x}_{\text{resto}}}{6}, \qquad \Delta\text{Corte}_{20\%} = \lfloor 0{,}20 \cdot N \rfloor - \lfloor 0{,}20 \cdot N_{\text{base}} \rfloor$$
3. **Sensibilidade de Regras de Corte (`canastra_ds.simulation.simular_modelos_corte`):** Avaliação de 10 modelos (Atual 20%, Fixo Reduzido A1/A2, Esperança Matemática B1–B3, Mediana/Quartis C1–C3 e Híbrido Dinâmico `D-H1`):
   $$\text{Corte}_{\text{H1}} = \max\!\left(4,\; \min\!\left(\lfloor 0{,}20 \cdot N \rfloor,\; \max\!\left(\lfloor 0{,}15 \cdot N \rfloor,\; \left\lfloor 0{,}55 \cdot \frac{6}{P} \cdot N \right\rfloor\right)\right)\right)$$
4. **Sinal-Ruído & Funil Binomial (`canastra_ds.metrics`):** Decomposição Beta-Binomial pelo Método dos Momentos ($\text{Var}(R_i) = \tau^2 + 0{,}25/v_i$), teste $z$ de persistência de carreira ($\ge 150$ jogos) e envelope de confiança de 95% ($50\% \pm 1{,}96 \times 50/\sqrt{v}$).
5. **Média Bayesiana e Matriz de Impacto (`canastra_ds.simulation.comparar_top3_cenarios`):** Comparação do pódio histórico real contra **Só `D-H1`**, **Só Bayesiana** e **Ambos**, aplicando:
   $$\text{Score Bayesiano} = \frac{\text{vitórias} + m \cdot C}{v + m}$$

---

## ⚙️ Como Executar Localmente

```bash
# 1. Crie e ative o ambiente virtual
python -m venv .venv
# Windows (PowerShell): .\.venv\Scripts\Activate.ps1
# Linux / macOS:        source .venv/bin/activate

# 2. Instale o pacote em modo editável com dependências de dev (pytest, ruff, jupyter)
pip install -e ".[dev]"

# 3. Rode a suíte de testes unitários e lint
pytest
ruff check src tests

# 4. Execute o pipeline completo (salva CSVs em data/processed/ e gráficos em reports/figures/)
python -m canastra_ds.cli

# 5. Abra e execute o Jupyter Notebook
jupyter notebook notebooks/01_estudo_completo.ipynb
```

> **Dica antes do `git push`:** Execute `python -m canastra_ds.cli` (para popular `reports/figures/*.png`) e rode *"Run All"* em `notebooks/01_estudo_completo.ipynb` salvando os outputs — assim o GitHub renderizará todas as tabelas e gráficos diretamente na web.
