# ⛽ Dos Dados à Decisão — Dinâmica de Preços de Combustíveis no Brasil (ANP)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/wjr007/bigdata-dos-dados-a-decisao/blob/main/Trabalho%20BigData%20Dos%20Dados%20a%20Decisao.ipynb)
[![Resumo Executivo PDF](https://img.shields.io/badge/Resumo_Executivo-PDF_(1_página)-b91c1c?logo=adobeacrobatreader&logoColor=white)](./Descobertas_e_Conclusoes.pdf)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Pandas](https://img.shields.io/badge/ETL_%26_EDA-Pandas_%7C_NumPy-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Fonte Oficial](https://img.shields.io/badge/Dados_Abertos-ANP_(gov.br)-15803d)](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis)

> **Trabalho Prático — Big Data, Analytics e Data Mining (UNIUBE)**  
> **Professor:** Claudio Damasceno  
> **Recorte Analítico:** Competitividade Regional do Etanol, Choque Assimétrico do Diesel S10 e Economia em Postos Bandeira Branca no Brasil (**Jul/2025 – Jun/2026**).

---

## 📌 Sumário Executivo

Este projeto implementa um pipeline completo e reprodutível de **Engenharia e Análise de Dados (ETL → EDA → Visualização → Tomada de Decisão)** sobre **806.626 registros públicos reais** da Série Histórica de Preços de Combustíveis Automotivos da **ANP** (Agência Nacional do Petróleo, Gás Natural e Biocombustíveis), cobrindo **27 UFs**, **5 macrorregiões**, **418 municípios** e **9.186 postos revendedores (CNPJs)**.

O objetivo central é transformar dados brutos governamentais em **recomendações práticas de gestão de frotas, logística rodoviária e suprimentos**, respondendo onde o biocombustível é realmente competitivo, como choques recentes impactaram os combustíveis de carga e qual o ganho financeiro real ao credenciar postos de Bandeira Branca.

![Painel de Indicadores-Chave (KPIs)](./assets/01_painel_kpis.png)

| Indicador (KPI) | Valor Apurado | Destaque Analítico |
| :--- | :---: | :--- |
| **Preço Médio Nacional — Gasolina Comum** | **R$ 6,36 / L** | Avanço de `R$ 6,20/L` (2025.2) para `R$ 6,50/L` (2026.1) (`+4,92%`) |
| **Choque do Diesel S10 (Fev/26 → Abr/26)** | **+21,37%** | Salto de `R$ 6,15/L` para `R$ 7,47/L` (`+R$ 1,32/L`), quase **3×** a alta da Gasolina (`+7,13%`) |
| **UFs com Paridade Etanol Favorável (≤ 70%)** | **4 de 27 UFs (14,8%)** | Apenas **MS** (`0,661`), **MT** (`0,667`), **SP** (`0,672`) e **PR** (`0,691`) |
| **Economia Média — Bandeira Branca (Gasolina)** | **-R$ 0,134 / L (-2,08%)** | `R$ 6,31/L` vs. `R$ 6,44/L` em postos bandeirados (`33,86%` das coletas) |

---

## 🔄 Arquitetura do Pipeline de Dados

```mermaid
flowchart LR
    subgraph S1["1. Ingestão (Dados Abertos ANP)"]
        Z1["ca-2025-02.zip\n384.208 registros"]
        Z2["ca-2026-01.zip\n422.418 registros"]
    end

    subgraph S2["2. Tratamento e Qualidade (ETL)"]
        E1["Unificação Bruta\n806.626 linhas × 16 colunas"]
        E2["Limpeza & Padronização\n• Remoção de 6 duplicatas exatas\n• Exclusão de coluna 100% nula\n• Conversão decimal, datas e CNPJ\n• Harmonização R$/litro vs R$/m³"]
        E3["Base Analítica Líquidos\n789.451 registros validados"]
    end

    subgraph S3["3. Analytics & Decisão"]
        A1["EDA (4 Perguntas)\nAgrupamentos, Pivôs e Séries"]
        A2["Dashboard Estático\n4 KPIs + 4 Gráficos (pt-BR)"]
        A3["3 Decisões de Negócio\nFrota Flex, Frete S10 e Rede"]
    end

    Z1 & Z2 --> E1 --> E2 --> E3 --> A1 --> A2 --> A3
```

---

## 📊 Análise Visual e Resultados (Etapas 3 e 4)

### 1. Evolução Mensal e o Choque do Diesel S10 em 2026
A série mensal evidencia estabilidade relativa no 2º semestre de 2025 seguida por forte descolamento do **Diesel S10** e do **Diesel Comum** a partir de março/abril de 2026, pressionando diretamente o transporte rodoviário de cargas.

![Evolução Mensal dos Preços Médios](./assets/02_evolucao_mensal_precos.png)

### 2. Paridade Etanol vs. Gasolina Comum por Unidade da Federação
Aplicando o referencial energético de **70%** (`Preço Etanol / Preço Gasolina ≤ 0,70`), verifica-se que a competitividade do etanol é restrita ao eixo produtor Centro-Sul (**MS, MT, SP e PR**), chegando a `0,897` no Amapá (`AP`).

![Paridade Etanol / Gasolina por Estado](./assets/03_paridade_etanol_gasolina_uf.png)

### 3. Comparativo: Bandeira Branca vs. Bandeira Tradicional/Regional
Postos sem vínculo de exclusividade (**Bandeira Branca**) apresentam preços médios inferiores nos **5 combustíveis líquidos** avaliados, atingindo **-3,78%** (`-R$ 0,175/L`) no Etanol Hidratado e **-2,08%** (`-R$ 0,134/L`) na Gasolina Comum.

![Comparativo Bandeira Branca vs Tradicional](./assets/04_bandeira_branca_vs_tradicional.png)

### 4. Disparidade Macrorregional e Extremos Estaduais no Diesel S10
Custos logísticos de interiorização e diferenças tributárias estaduais geram amplitude expressiva no Diesel S10 entre os estados mais baratos e as praças da Região Norte (com destaque para o Acre).

![Disparidade Regional e Extremos Estaduais do Diesel S10](./assets/05_disparidade_regional_diesel_s10.png)

---

## 💡 Três Descobertas e Decisões Recomendadas (Etapa 5)

> 📄 O documento executivo diagramado em **1 página A4** está disponível em [`Descobertas_e_Conclusoes.pdf`](./Descobertas_e_Conclusoes.pdf).

### 1. Competitividade do Etanol é Altamente Concentrada Geograficamente
- **Descoberta:** Somente **4 de 27 UFs (14,81%)** sustentaram razão média Etanol/Gasolina `≤ 0,70` no período: **MS (`0,661`)**, **MT (`0,667`)**, **SP (`0,672`)** e **PR (`0,691`)**. Em estados do Norte e Nordeste, o índice supera `0,80` (chegando a `0,897` no `AP`).
- **O que indica:** A vantagem econômica do hidratado depende fortemente da proximidade das usinas sucroenergéticas e da carga de ICMS estadual; políticas únicas nacionais para frotas *flex* geram sobrecusto imediato.
- **Decisão / Oportunidade:** Parametrizar **regras dinâmicas por UF nos cartões de abastecimento de frota**, liberando etanol prioritariamente em `MS`, `MT`, `SP` e `PR` e bloqueando/direcionando para gasolina comum nas demais 23 UFs.

### 2. Choque Assimétrico do Diesel S10 Exige Gatilho Específico de Frete
- **Descoberta:** Entre **fev/2026 (`R$ 6,152/L`)** e **abr/2026 (`R$ 7,467/L`)**, o **Diesel S10** subiu **+21,37% (`+R$ 1,315/L`)**, quase o triplo da variação da Gasolina Comum no mesmo intervalo (**+7,13%**). A Região Norte registrou média de `R$ 6,79/L` no ciclo completo.
- **O que indica:** Choques externos de refino e logística atingem de forma desproporcional o transporte pesado, corroendo margens operacionais em contratos reajustados apenas por índices gerais de inflação.
- **Decisão / Oportunidade:** Revisar contratos de transporte e distribuição adotando **cláusula de gatilho automático indexada à série semanal/mensal da ANP para o Diesel S10 por UF**, além de otimizar o plano de abastecimento em rotas interestaduais.

### 3. Economia Consistente na Rede Bandeira Branca (Exceto no Nordeste)
- **Descoberta:** Postos **Bandeira Branca** representam **33,86%** das coletas e são mais econômicos em todos os combustíveis líquidos (`-2,08%` na Gasolina Comum e `-3,78%` no Etanol). Na Gasolina, o desconto é mais forte no **Norte (`-3,31%`)** e **Sudeste (`-3,13%`)**, ocorrendo leve inversão apenas no **Nordeste (`+R$ 0,035/L`)**.
- **O que indica:** A ausência de *royalties* e contratos exclusivos de bandeira reduz o preço na bomba na maior parte do país, mas demanda curadoria regional e controle de qualidade.
- **Decisão / Oportunidade:** Credenciar **postos Bandeira Branca auditados e regulares perante a ANP** nas regiões Sudeste, Sul, Centro-Oeste e Norte para capturar redução direta de **2,0% a 3,8%** no orçamento anual de abastecimento, mantendo rede bandeirada no Nordeste.

---

## 🛠️ Etapas de ETL e Auditoria de Qualidade (Etapa 2)

Durante o processamento dos `806.626` registros brutos (`16` colunas), foram realizadas e documentadas no notebook as seguintes verificações e transformações:

1. **Deduplicação Exata:** Identificação e remoção de `6` registros duplicados exatos (`806.626` → `806.620` linhas).
2. **Saneamento de Colunas Nulas:** Remoção da coluna `Valor de Compra`, verificada como **100% nula** na divulgação pública da ANP.
3. **Tipagem Numérica e Temporal:** Conversão de `Valor de Venda` do padrão brasileiro (`"6,29"` → `float64`) com validação de faixa positiva (zero valores `≤ 0` ou `NaN`), e conversão de `Data da Coleta` (`DD/MM/YYYY` → `datetime64`), gerando a chave temporal `AnoMes`.
4. **Harmonização de Esquema Intersemestral:** Padronização da formatação do identificador de revenda (`CNPJ da Revenda`) e unificação da grafia da unidade do GNV (`R$ / m3` em 2025.2 vs. `R$ / m³` em 2026.1).
5. **Enriquecimento e Isolamento de Escopo Físico:** Criação da variável analítica `Tipo_Bandeira` (`Bandeira Branca` vs. `Bandeira Tradicional/Regional`) e separação entre **combustíveis líquidos (`789.451` registros em `R$ / litro`)** e **GNV (`17.169` registros em `R$ / m³`)**, evitando distorções métricas entre grandezas distintas.

---

## 🌐 Fonte de Dados Pública e Verificabilidade (Etapa 1)

- **Órgão Responsável:** Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (**ANP**)
- **Catálogo Oficial (Dados Abertos):** [Série Histórica de Preços de Combustíveis — gov.br/anp](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis)
- **Links Diretos dos Arquivos Brutos Utilizados:**
  - 📦 **2º Semestre de 2025 (`ca-2025-02.zip`):** [Download Direto ANP](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsas/ca/ca-2025-02.zip) *(também versionado em `dados/ca-2025-02.zip`)*
  - 📦 **1º Semestre de 2026 (`ca-2026-01.zip`):** [Download Direto ANP](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsas/ca/ca-2026-01.zip) *(também versionado em `dados/ca-2026-01.zip`)*

---

## 📁 Estrutura do Repositório

```text
bigdata-dos-dados-a-decisao/
├── Trabalho BigData Dos Dados a Decisao.ipynb   # Notebook completo executado (Etapas 1 a 5, KPIs e Gráficos)
├── Descobertas_e_Conclusoes.pdf                 # Resumo executivo de 1 página A4 (pronto para envio no AVA)
├── README.md                                    # Documentação completa do projeto, metodologia e resultados
├── requirements.txt                             # Dependências Python para reprodução local
├── assets/                                      # Gráficos e painel de KPIs exportados em alta resolução
│   ├── 01_painel_kpis.png
│   ├── 02_evolucao_mensal_precos.png
│   ├── 03_paridade_etanol_gasolina_uf.png
│   ├── 04_bandeira_branca_vs_tradicional.png
│   └── 05_disparidade_regional_diesel_s10.png
├── dados/                                       # Snapshots oficiais da ANP para execução 100% reprodutível
│   ├── ca-2025-02.zip                           # 2º Semestre/2025 (384.208 registros)
│   └── ca-2026-01.zip                           # 1º Semestre/2026 (422.418 registros)
└── scripts/
    └── gerar_pdf_conclusoes.py                  # Script automatizado que recalcula métricas e gera o PDF A4
```

---

## 🚀 Como Executar o Projeto

### Opção 1 — Google Colab (1 Clique, Sem Instalação)
1. Clique no botão **[Open in Colab](https://colab.research.google.com/github/wjr007/bigdata-dos-dados-a-decisao/blob/main/Trabalho%20BigData%20Dos%20Dados%20a%20Decisao.ipynb)** no topo deste repositório.
2. No menu superior, selecione **Ambiente de execução → Executar tudo**.
3. Caso a pasta `dados/` não esteja presente na sessão temporária do Colab, o próprio notebook realiza automaticamente o download oficial dos arquivos `.zip` direto do portal `gov.br/anp`.

### Opção 2 — Execução Local (Jupyter / Python 3.10+)
```bash
# 1. Clonar o repositório
git clone https://github.com/wjr007/bigdata-dos-dados-a-decisao.git
cd bigdata-dos-dados-a-decisao

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Abrir o notebook interativamente
jupyter notebook "Trabalho BigData Dos Dados a Decisao.ipynb"
```

Para reexecutar todas as células via linha de comando ou regenerar o resumo executivo em PDF:
```bash
python -m nbconvert --to notebook --execute --inplace "Trabalho BigData Dos Dados a Decisao.ipynb"
python scripts/gerar_pdf_conclusoes.py
```

---

## 🎓 Mapeamento de Atendimento aos Critérios da Disciplina (UNIUBE)

| Etapa da Atividade | Critério Avaliado | Pontuação | Onde Conferir |
| :--- | :--- | :---: | :--- |
| **Etapa 1** | Escolha da base pública real e definição do objetivo | 2,0 pts | Seção 1 do `.ipynb` e seção *Fonte de Dados* deste `README.md` |
| **Etapa 2** | Importação, verificação de qualidade, limpeza e transformação (ETL) | 4,0 pts | Seção 2 do `.ipynb` (6 operações documentadas e auditadas) |
| **Etapa 3** | Análise exploratória (4 perguntas respondidas com métricas e filtros) | 3,0 pts | Seção 3 do `.ipynb` |
| **Etapa 4** | Dashboard / Visualizações (4 KPIs + 4 gráficos com títulos claros) | 3,0 pts | Seção 4 do `.ipynb` e pasta `assets/` |
| **Etapa 5** | Três descobertas, interpretações e decisões sugeridas | 3,0 pts | Seção 5 do `.ipynb` e [`Descobertas_e_Conclusoes.pdf`](./Descobertas_e_Conclusoes.pdf) |
| **Total** | **Entrega Completa pelo AVA** | **15,0 pts** | Repositório completo e validado |
