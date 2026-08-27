# Análise de Turnover — Dados de RH

Estudo exploratório sobre dados de RH sintéticos (colaboradores, horas extras/faltas mensais, pesquisa de clima, desligamentos e faixas salariais) de uma empresa fictícia de serviços.

## Arquivos originais

| Arquivo | Grão (o que cada linha representa) | Linhas |
|---|---|---|
| `colaboradores.csv` | 1 linha por pessoa (cadastro) | 1.230 (1.212 únicas) |
| `historico_mensal.csv` | 1 linha por pessoa por mês (horas extras, faltas) | 26.081 |
| `pesquisa_clima.csv` | 1 linha por resposta de pesquisa semestral (jun/dez) | 3.195 |
| `desligamentos.csv` | 1 linha por saída (tipo, motivo, aviso prévio) | 378 |
| `faixas_salariais.csv` | 1 linha por combinação cargo×nível (tabela de referência) | 9 |

### Relacionamentos

```
colaboradores (1) ──< historico_mensal      via colaborador_id
colaboradores (1) ──< pesquisa_clima         via colaborador_id
colaboradores (1) ── desligamentos (0 ou 1)  via colaborador_id
colaboradores (N) ── faixas_salariais        via cargo + nivel
colaboradores (N) ── colaboradores           via gestor_id (auto-relação, quem lidera quem)
```

## Problemas de qualidade encontrados (e corrigidos)

Levantados por inspeção direta dos dados (ver `limpeza_dados_rh.py`):

**colaboradores.csv**
- 18 linhas duplicadas exatas
- `area`: 11 grafias para 8 áreas reais (ex.: `Operacoes`/`Operações`, `Tecnologia`/`TI`/`T.I.`)
- `cargo`: caixa alta e espaço sobrando (18 variantes → 6 cargos reais)
- `modalidade`: 10 variantes → 4 modos reais (Presencial, Híbrido, Remoto, Home Office)
- `salario`: ~7% das linhas em texto formato `"R$ 2.044,13"` em vez de número
- 2 linhas com `data_desligamento` anterior à `data_admissao` (impossível)

**historico_mensal.csv**
- 60 linhas duplicadas exatas
- 25 linhas órfãs (`colaborador_id` que não existe em `colaboradores.csv`)
- `mes` em dois formatos (`2023-10` e `nov/23`)
- 12 valores negativos em `horas_extras` (impossível)
- `faltas_dias` misturando número puro e texto (`"3 dias"`)

**pesquisa_clima.csv**
- `enps` misturando dígito puro e texto (`"8 - nota 8"`)
- `satisfacao_gestor` misturando escala numérica (1-5) e rótulo Likert (`"Concordo totalmente"`)
- `satisfacao_carreira`: ~1,8% em branco (mantido como nulo, não imputado)

**desligamentos.csv**
- Arquivo em encoding Latin-1/cp1252, não UTF-8 (acentos quebravam)
- `tipo` com casing inconsistente (`Voluntario`/`voluntario`)

**faixas_salariais.csv** — nenhum problema encontrado.

## Como rodar a limpeza

```bash
python limpeza_dados_rh.py
```

Lê os 5 CSVs originais (não são alterados) e grava versões corrigidas em `dados_limpos/` (pasta ignorada no git, gerada localmente), junto com um `relatorio_limpeza.txt` listando o que foi corrigido em cada execução.

## O que os dados permitem responder

- Turnover por área, cargo, modalidade, UF, tempo de casa
- Se quem entrou depois ganha mais que quem já está lá, no mesmo cargo/nível
- Se estar abaixo do piso da faixa salarial aumenta a saída
- Se hora extra crônica ou faltas altas precedem a saída
- Se eNPS/satisfação baixa precede a saída (resolução de 6 em 6 meses, só para quem respondeu)
- Efeito gestor (via `gestor_id`)
- Motivo declarado nº1 de saída

## O que os dados **não** permitem responder

- Causalidade — tudo aqui é correlação
- O que pensa quem nunca respondeu à pesquisa de clima (~12% do total histórico)
- Performance real (não existe nota de avaliação de desempenho, só a palavra "Performance" como motivo textual de saída)
- Recrutamento/seleção (não há dados de candidatos ou vagas)
- Benchmark salarial de mercado (as faixas são só a régua interna da empresa)

## Aviso

Todos os dados são sintéticos/fictícios — nomes, salários e avaliações não correspondem a pessoas ou empresas reais.
