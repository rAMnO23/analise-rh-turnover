# Diagnóstico de Turnover — RH

Pipeline completo de análise de turnover: limpeza de dados, cálculo de taxa de saída, inversão salarial, e investigação cruzada (efeito gestor, eNPS, hora extra, tempo de casa) sobre dados de RH sintéticos de uma empresa fictícia de serviços (jan/2023–dez/2025, 1.212 colaboradores, 378 desligamentos).

> Dados 100% sintéticos, gerados para fins de estudo. Nomes, salários e avaliações não correspondem a pessoas ou empresas reais.

## 📌 Principais Achados

| Achado | Número |
|---|---|
| Turnover médio anual | 17,4% (13,8% voluntário) |
| Efeito gestor | 3 gestores concentram ~8% de todo o turnover voluntário da empresa |
| eNPS prevê saída | detrator sai 2,7x mais que promotor |
| Inversão salarial | quem entra ganha em média +20,5% mais que veteranos, mesmo cargo/nível |
| Abaixo do piso da faixa | 72 pessoas ativas hoje; pedem demissão 2,4x mais |
| Risco composto | Atendimento + presencial + abaixo do piso = 66,7% de saída voluntária |
| Custo estimado das saídas | R$ 5,59 milhões (3× salário por reposição) |

Detalhe de cada achado — o número, o peso no problema e a ação recomendada — está no `dashboard_rh.html` gerado e nos relatórios em `graficos/`.

---

## 📊 Dashboard: Visão Executiva (Página 1)

![Dashboard Página 1 - KPIs e Análise por Área](docs/dashboard_pagina2.png)

### O que você vê

Esta primeira página traz os **KPIs de alto nível** e a distribuição de colaboradores por área. É o resumo executivo que responde: "Como está a saúde da organização?"

### Indicadores-chave explicados

| Indicador | Valor | O que significa |
|---|---|---|
| **% Colaboradores Abaixo do Piso** | 0,5% | Pessoas com salário abaixo da faixa mínima do seu cargo/nível. Risco: pedem demissão 2,4x mais. |
| **Custo Estimado de Saídas** | R$ 442 Mi | Total de saídas × 3 (aviso, indenização, reposição). Período: jan/2023–dez/2025. |
| **Idade Média dos Colaboradores** | 42,8 anos | Composição etária. Não correlaciona com saída, mas útil para perfil organizacional. |
| **Colaboradores com Hora Extra Crônica** | 1 Mil | >25h/mês em ≥30% dos meses. Fator secundário de saída, +7,2 p.p. |
| **Taxa de Promoção** | 48,34% | % de quem foi promovido nos últimos 3 anos. Não prediz saída. |

### Tabela: Análise por Área

Headcount, salário médio, aderência à faixa e taxa de turnover desagregadas por área. Mostra onde o risco está concentrado.

- **Atendimento (92 pessoas):** turnover anualizado de 14,14% — a área mais instável
- **Financeiro (45 pessoas):** turnover de 8,35% — mais estável, mas menor headcount
- **Marketing (18 pessoas):** turnover de apenas 2,15% — melhor retenção

### Gráfico Pizza: Índice de Retenção por Área

Complementa a tabela: mostra **a proporção de cada área dentro do total de saídas**. Atendimento representa o maior risco absoluto (7,85% do total de desligamentos).

---

## 📈 Dashboard: Série Temporal e Razões de Saída (Página 2)

![Dashboard Página 2 - Turnover Histórico e Motivos](docs/dashboard_pagina1.png)

### O que você vê

Esta segunda página traz a **série histórica de turnover**, os **motivos declarados de saída** e a **matriz de admissões por área**. Responde: "Como evoluiu? Por quê? Onde estamos recrutando?"

### Indicadores-chave explicados

| Indicador | Valor | O que significa |
|---|---|---|
| **Total Colaboradores Ativos** | 844 | Headcount atual (data de referência: última data dos dados). |
| **eNPS Score** | 1,10 | % promotores − % detratores. Baixo indica risco: detrator sai 2,7x mais que promotor. |
| **Taxa de Absenteísmo** | 1,06% | Faltas em dias ÷ dias úteis. Não correlaciona com saída — teste de controle. |
| **Taxa de Turnover Geral** | 48,36% | Turnover anualizado no período inteiro. Inclui voluntário e involuntário. |

### Gráfico: Novos Admitidos, Desligamentos e Headcount (2012–2026)

**Série histórica de 14 anos.** Mostra:
- 🔵 **Azul** = novos admitidos por ano
- 🔴 **Vermelho** = desligados por ano (com decomposição: voluntário vs. involuntário)
- ⚪ **Linha branca** = headcount total

**Leitura:** turnover aumentou desde 2023. O pico em 2025 (193 saídas) sinaliza pressão.

### Gráfico: Total de Desligamentos por Razão

**Motivos declarados de saída** (os próprios colaboradores responderam por quê saíram):

- **Salário (78)** — razão mais citada. Correlaciona 2,4x com estar abaixo do piso.
- **Performance (47)** — desligamentos involuntários ou insatisfação com carreira.
- **Motivos pessoais (40)** — mudança de cidade, família, saúde.
- **Falta de perspectiva de carreira (39)** — estagnação, falta de promoção.
- **Clima/cultura (30)** — ambiente, relação com gestor, valores.

**Insight:** salário é o motivo mais forte, mas clima/cultura é o terceiro. Combinar: inversão salarial + efeito gestor explica boa parte do risco.

### Matriz: Novos Admitidos por Área (Mapa de Calor)

Onde estamos recrutando mais. Atendimento é o maior volume — esperado, pois é onde tem maior turnover.

### Tabela: Salários por Cargo e Nível

Referência da faixa salarial. Serve para calcular quem está abaixo do piso.

---

## ❓ 5 Perguntas de Negócio que Este Projeto Responde

### 1. Qual é o verdadeiro custo do turnover para a empresa?

**Resposta:** R$ 5,59 milhões (3 anos de dados). Cada saída custa ~3× o salário anual em reposição (recrutamento, treinamento, custo de vaga aberta).

**Ação:** use esse número para justificar investimento em retenção — sabe quanto custa melhorar eNPS? Menos que uma semana de custo de turnover.

### 2. Onde devo focar meu programa de retenção? (qual área, qual cargo?)

**Resposta:** Atendimento (14,14% anualizado) + people que ganham abaixo do piso + times de 3 gestores específicos. Risco máximo: Atendimento + presencial + abaixo do piso = 66,7% de saída voluntária.

**Ação:** não é "retenção geral" — é cirurgia de precisão nessas células.

### 3. Tem problema estrutural de salário? Como identificar quem está em risco?

**Resposta:** Sim. Inversão salarial: novatos ganham +20,5% vs. veteranos no mesmo cargo. 72 pessoas estão abaixo do piso hoje; pedem demissão 2,4x mais. Relatório `graficos/abaixo_do_piso.csv` lista quem.

**Ação:** correção de piso é provavelmente o ROI mais alto em retenção.

### 4. O clima/engajamento realmente prevê saída?

**Resposta:** Sim, forte. Detrator (eNPS 0-6) sai 2,7x mais que promotor (9-10). eNPS hoje é 1,10 (muito baixo). Motivo "clima/cultura" aparece em 30 das 378 saídas.

**Ação:** próxima pesquisa é um leading indicator — monitore por área e gestor.

### 5. Qual é o efeito de um gestor ruim no turnover?

**Resposta:** Concentrado: 3 gestores causam ~8% do turnover voluntário total da empresa (taxa do time ≫ taxa da área). Outros gestores têm times estáveis.

**Ação:** intervenção focada (coaching, transição, liderança) nesses 3 pode reduzir saída em ~8 p.p. sem mudança salarial.

---

## 🔧 Como Rodar

Requer Python 3 com `pandas`, `numpy` e `matplotlib`.

```bash
python limpeza_dados_rh.py       # limpa os 5 CSVs originais -> dados_limpos/
python analise_turnover.py       # taxa de turnover mensal/anual, por área e modalidade
python analise_salario.py        # inversão salarial + abaixo do piso
python analise_investigacao.py   # bateria de hipóteses cruzadas (gestor, eNPS, hora extra...)
python gerar_dashboard.py        # gera dashboard_rh.html (painel executivo, 1 arquivo)
```

Pra reexecutar em cima de dados novos (ex.: a cada trimestre), ver **[CLAUDE.md](CLAUDE.md)** — documenta as regras de limpeza, as fórmulas usadas e o passo a passo completo, para que o diagnóstico possa ser refeito só pedindo "roda o diagnóstico do trimestre".

---

## 📁 Estrutura do Projeto

```
colaboradores.csv, historico_mensal.csv,         dados brutos originais
pesquisa_clima.csv, desligamentos.csv,
faixas_salariais.csv

limpeza_dados_rh.py       limpeza e padronização -> dados_limpos/ (+ backup_original/)
_common.py                carga de dados + período/data de referência (usado pelos demais)
analise_turnover.py       taxa de turnover mensal, anual, por área e modalidade
analise_salario.py        inversão salarial e abaixo do piso da faixa
analise_investigacao.py   hipóteses cruzadas: gestor, eNPS, hora extra, tempo de casa...
dashboard_template.html   layout/estilo do painel executivo (editar aqui)
gerar_dashboard.py        injeta os dados no template -> dashboard_rh.html

graficos/                 saída dos scripts (gráficos, CSVs, relatórios .txt) — gerado, versionado no git
dados_limpos/             CSVs tratados — gerado a cada execução, fora do git
backup_original/          cópia de segurança dos CSVs originais — gerado a cada execução, fora do git
```

---

## 📋 Dados: Grão de Cada Arquivo

| Arquivo | 1 linha representa | Chave |
|---|---|---|
| `colaboradores.csv` | uma pessoa (cadastro atual) | `colaborador_id` |
| `historico_mensal.csv` | uma pessoa em um mês (horas extras, faltas) | `colaborador_id` + `mes` |
| `pesquisa_clima.csv` | uma resposta de pesquisa semestral | `colaborador_id` + `data_pesquisa` |
| `desligamentos.csv` | uma saída | `colaborador_id` (0 ou 1 linha) |
| `faixas_salariais.csv` | uma combinação cargo×nível (referência) | `cargo` + `nivel` |

Relacionamento completo e limitações estruturais (ex.: `area`/`salario`/`gestor_id` são um retrato único, não histórico) documentados no [CLAUDE.md](CLAUDE.md).

---

## 💡 O que os Dados Permitem Responder

- Turnover por área/cargo/modalidade/tempo de casa
- Inversão salarial
- Relação entre faixa salarial e saída
- Hora extra/faltas como preditor
- eNPS como preditor antecedente
- Efeito gestor (isolado do efeito da área)
- Motivo declarado de saída
- Custo estimado do turnover

---

## ⚠️ O que os Dados **Não** Permitem Responder

- Causalidade (é tudo correlação)
- O que pensa quem nunca respondeu a pesquisa de clima
- Performance real (não há avaliação de desempenho)
- Recrutamento/seleção
- Benchmark salarial de mercado
