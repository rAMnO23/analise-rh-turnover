# Diagnóstico de Turnover — RH

Pipeline completo de análise de turnover: limpeza de dados, cálculo de taxa de saída, inversão salarial, e investigação cruzada (efeito gestor, eNPS, hora extra, tempo de casa) sobre dados de RH sintéticos de uma empresa fictícia de serviços (jan/2023–dez/2025, 1.212 colaboradores, 378 desligamentos).

> Dados 100% sintéticos, gerados para fins de estudo. Nomes, salários e avaliações não correspondem a pessoas ou empresas reais.

## Principais achados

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

## Como rodar

Requer Python 3 com `pandas`, `numpy` e `matplotlib`.

```bash
python limpeza_dados_rh.py       # limpa os 5 CSVs originais -> dados_limpos/
python analise_turnover.py       # taxa de turnover mensal/anual, por área e modalidade
python analise_salario.py        # inversão salarial + abaixo do piso
python analise_investigacao.py   # bateria de hipóteses cruzadas (gestor, eNPS, hora extra...)
python gerar_dashboard.py        # gera dashboard_rh.html (painel executivo, 1 arquivo)
```

Pra reexecutar em cima de dados novos (ex.: a cada trimestre), ver **[CLAUDE.md](CLAUDE.md)** — documenta as regras de limpeza, as fórmulas usadas e o passo a passo completo, para que o diagnóstico possa ser refeito só pedindo "roda o diagnóstico do trimestre".

## Estrutura do projeto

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

## Dados: grão de cada arquivo

| Arquivo | 1 linha representa | Chave |
|---|---|---|
| `colaboradores.csv` | uma pessoa (cadastro atual) | `colaborador_id` |
| `historico_mensal.csv` | uma pessoa em um mês (horas extras, faltas) | `colaborador_id` + `mes` |
| `pesquisa_clima.csv` | uma resposta de pesquisa semestral | `colaborador_id` + `data_pesquisa` |
| `desligamentos.csv` | uma saída | `colaborador_id` (0 ou 1 linha) |
| `faixas_salariais.csv` | uma combinação cargo×nível (referência) | `cargo` + `nivel` |

Relacionamento completo e limitações estruturais (ex.: `area`/`salario`/`gestor_id` são um retrato único, não histórico) documentados no [CLAUDE.md](CLAUDE.md).

## Problemas de qualidade encontrados e corrigidos

Detectados por inspeção direta dos dados brutos, corrigidos em `limpeza_dados_rh.py`:

- **colaboradores.csv**: 18 duplicatas · `area`/`cargo`/`modalidade` com grafias/casing inconsistentes (11→8, 18→6, 10→4 categorias reais) · `salario` em texto (`"R$ 2.044,13"`) em ~7% das linhas · 2 casos de desligamento anterior à admissão
- **historico_mensal.csv**: 60 duplicatas · 25 linhas órfãs · `mes` em 2 formatos · 12 valores negativos em `horas_extras` · `faltas_dias` misturando texto e número
- **pesquisa_clima.csv**: `enps` e `satisfacao_gestor` misturando texto/rótulo com número · `satisfacao_carreira` com ~1,8% em branco (mantido nulo)
- **desligamentos.csv**: arquivo em cp1252, não UTF-8 · `tipo` com casing inconsistente
- **faixas_salariais.csv**: nenhum problema

## O que os dados permitem responder

Turnover por área/cargo/modalidade/tempo de casa · inversão salarial · relação entre faixa salarial e saída · hora extra/faltas como preditor · eNPS como preditor antecedente · efeito gestor · motivo declarado de saída · custo estimado do turnover.

## O que os dados **não** permitem responder

Causalidade (é tudo correlação) · o que pensa quem nunca respondeu a pesquisa de clima · performance real (não há avaliação de desempenho) · recrutamento/seleção · benchmark salarial de mercado.
