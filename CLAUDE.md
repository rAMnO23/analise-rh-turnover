# Diagnóstico de Turnover — RH

Projeto de análise de turnover de uma empresa de serviços (dados sintéticos). Este arquivo documenta os dados, as regras de tratamento e o pipeline de análise para que o diagnóstico completo possa ser reexecutado a cada trimestre só com o pedido **"roda o diagnóstico do trimestre"**.

## Como rodar o diagnóstico do trimestre

1. Substituir os 5 CSVs na raiz do projeto (`colaboradores.csv`, `historico_mensal.csv`, `pesquisa_clima.csv`, `desligamentos.csv`, `faixas_salariais.csv`) pela exportação atualizada, **mantendo exatamente os mesmos nomes de arquivo e nomes de coluna**. Se o formato de exportação mudar (novas colunas, separador diferente), atualizar `limpeza_dados_rh.py` antes de seguir.
2. Rodar, nesta ordem:
   ```
   python limpeza_dados_rh.py
   python analise_turnover.py
   python analise_salario.py
   python analise_investigacao.py
   python gerar_dashboard.py
   ```
3. Conferir `graficos/*.txt`, `graficos/turnover.png` e o `dashboard_rh.html` gerado (abre com duplo-clique, ver README).
4. Reportar achados seguindo o mesmo formato usado no diagnóstico anterior: número que sustenta + peso no problema + ação recomendada, sinalizando achados fracos/coincidência separadamente.

Nenhum script tem datas fixas — `_common.py` calcula automaticamente o período coberto (`periodo_meses`, a partir dos meses presentes em `historico_mensal.csv`) e a data de referência ("hoje", `data_referencia`, a data mais recente encontrada na base). Trocar os CSVs e rodar é suficiente; não precisa editar nada nos scripts entre trimestres.

**Cuidado com ano parcial**: se o trimestre corrente ainda não fechou o ano civil, a linha do ano corrente nas tabelas "por ano" representa só os meses já cobertos, não um ano cheio — não comparar diretamente com anos completos sem essa ressalva.

## Arquivos de dados (grão de cada um)

| Arquivo | 1 linha representa | Chave |
|---|---|---|
| `colaboradores.csv` | uma pessoa (cadastro atual) | `colaborador_id` |
| `historico_mensal.csv` | uma pessoa em um mês (horas extras, faltas) | `colaborador_id` + `mes` |
| `pesquisa_clima.csv` | uma resposta de pesquisa semestral | `colaborador_id` + `data_pesquisa` |
| `desligamentos.csv` | uma saída | `colaborador_id` (0 ou 1 linha por pessoa) |
| `faixas_salariais.csv` | uma combinação cargo×nível (referência) | `cargo` + `nivel` |

Relacionamentos: todos os arquivos usam `colaborador_id` para ligar com `colaboradores.csv`, exceto `faixas_salariais.csv`, que liga por `cargo`+`nivel`. `gestor_id` é uma auto-relação dentro de `colaboradores.csv` (quem lidera quem).

**Limitação estrutural**: `area`, `modalidade`, `cargo`, `nivel`, `gestor_id` e `salario` em `colaboradores.csv` são um retrato único (o mais recente), não um histórico. Todas as análises que cruzam essas colunas com desligamento assumem que elas eram as mesmas no momento da saída — pode não ser verdade para quem mudou de área/gestor/cargo antes de sair.

## Regras de tratamento (`limpeza_dados_rh.py`)

Roda antes de qualquer análise. Lê os 5 CSVs originais (não altera), faz backup em `backup_original/` e grava as versões corrigidas em `dados_limpos/` (pasta gerada, fora do git).

- **colaboradores**: remove duplicatas exatas · normaliza `area` (colapsa grafias/encoding: `Operacoes`/`Operações`, `Tecnologia`/`TI`/`T.I.`) · normaliza `cargo` (casing/espaço) · normaliza `modalidade` (10 variantes → Presencial/Hibrido/Remoto/Home Office) · `salario` texto (`"R$ X.XXX,XX"`) → número · datas `DD/MM/AAAA` → ISO · anula `data_desligamento` quando é anterior à `data_admissao` (erro de cadastro)
- **historico_mensal**: remove duplicatas exatas · remove linhas com `colaborador_id` que não existe no cadastro · `mes` (ISO ou `mmm/aa`) → `AAAA-MM` · `horas_extras` negativas → valor absoluto · `faltas_dias` texto (`"3 dias"`) → número
- **pesquisa_clima**: `enps` texto (`"8 - nota 8"`) → número · `satisfacao_gestor` rótulo Likert (`Concordo totalmente`...`Discordo totalmente`) → escala 1-5 · `satisfacao_carreira` em branco **mantido nulo** (não imputado) · data → ISO
- **desligamentos**: arquivo original está em cp1252, não UTF-8 (regravado em UTF-8) · `tipo` casing padronizado (Voluntario/Involuntario)
- **faixas_salariais**: nenhum problema encontrado, copiado como está

Se a próxima exportação já vier sem algum desses problemas, os passos correspondentes viram no-op — não precisa remover nada do script.

## Scripts de análise e o que cada um calcula

Todos importam `_common.py` (carga dos dados limpos + período + data de referência) — não têm lógica de carga duplicada nem datas fixas.

- **`analise_turnover.py`**: taxa de turnover mensal (saídas do mês ÷ headcount no início do mês), separada por voluntário/involuntário; resumo anual; taxa anualizada por área e por modalidade; tendência via regressão linear na série mensal. Gera `graficos/turnover.png` e `graficos/relatorio_turnover.txt`.
- **`analise_salario.py`**: inversão salarial (ativos com <1,5 ano de casa vs. >4 anos, mesmo cargo+nível); quem está abaixo do piso da própria faixa hoje; relação entre estar abaixo do piso e pedir demissão. Gera `graficos/abaixo_do_piso.csv` e `graficos/relatorio_salario.txt`.
- **`analise_investigacao.py`**: bateria de hipóteses cruzadas — efeito gestor (ajustado pela área), eNPS x saída, hora extra crônica, tempo de casa na saída, estagnação de promoção, risco composto (área+modalidade+abaixo do piso), motivo declarado, e testes de controle (idade, UF, aviso prévio) que servem para identificar achados fracos/ruído. Gera `graficos/relatorio_investigacao.txt`.
- **`gerar_dashboard.py`**: recalcula os KPIs e todos os recortes do zero e escreve `dashboard_rh.html` a partir de `dashboard_template.html` (o HTML/CSS/JS fixos) + os dados do trimestre (injetados como JSON). **Editar o visual só em `dashboard_template.html`**, nunca em `dashboard_rh.html` diretamente (esse é gerado e sobrescrito a cada execução).

## Definições usadas (pra manter consistência entre trimestres)

- **Headcount de um mês** = pessoas com `data_admissao` ≤ início do mês E (`data_desligamento` vazia OU ≥ início do mês).
- **Taxa de turnover mensal** = desligados no mês ÷ headcount no início do mês.
- **Taxa anualizada** (área/modalidade) = total de desligados no período ÷ headcount médio ÷ nº de anos cobertos.
- **"Hoje" / data de referência** = a data mais recente entre `data_admissao`, `data_desligamento` e `data_pesquisa` em toda a base — não é a data real do dia, é o fim do período coberto pelos dados.
- **Abaixo do piso** = `salario` atual < `faixa_min` do próprio cargo+nível. É um retrato único, não histórico.
- **Custo estimado de saída** = 3 × salário da pessoa desligada, somado para todas as saídas do período (aviso prévio, indenização etc. não entram).
- **eNPS geral (dashboard)** = % promotores (9-10) − % detratores (0-6) na última onda de pesquisa disponível, fórmula padrão de eNPS (não é a média simples da nota).
- **Hora extra crônica** = mais de 25h extra em pelo menos 30% dos meses da pessoa no `historico_mensal`.
- **Efeito gestor** = taxa de saída voluntária do time do gestor **menos** a taxa média da área do gestor (isola o efeito do gestor do efeito da área). Só considera gestores com equipe ≥ 8 (≥5 no ranking do dashboard).

## Achados de referência (diagnóstico jan/2023–dez/2025, para comparação trimestre a trimestre)

Ver histórico completo na conversa/artifacts gerados. Resumo dos achados fortes: efeito gestor concentrado em 3 pessoas, eNPS como preditor antecedente (2,7x), inversão + abaixo do piso + motivo declarado apontando pra causa salarial (2,4x), risco composto Atendimento+Presencial+abaixo do piso (66,7%), dois perfis de saída por tempo de casa (early attrition x veteran fatigue), hora extra crônica como fator secundário (+7,2 p.p.). Achados testados e sem sinal: faltas, idade, tempo desde promoção (invertido/confundido), UF, aviso prévio. Ao rodar de novo, comparar se esses padrões se mantêm, mudaram de intensidade, ou se algum deixou de aparecer.

## Entregáveis por execução

- `graficos/turnover.png` — dashboard estático (evolução mensal + área + modalidade)
- `graficos/relatorio_turnover.txt`, `relatorio_salario.txt`, `relatorio_investigacao.txt` — números completos em texto
- `graficos/abaixo_do_piso.csv` — lista nominal de quem está abaixo do piso hoje
- `dashboard_rh.html` — painel executivo de 1 arquivo, para diretoria (abre com duplo-clique, sem internet)

`dados_limpos/` e `backup_original/` são gerados a cada execução e ficam fora do git (`.gitignore`) — são reconstruídos a partir dos CSVs originais, não precisam ser versionados. `graficos/` (gráficos, CSVs e relatórios) **é versionado**, pra manter o histórico dos números de cada trimestre visível no repositório.
