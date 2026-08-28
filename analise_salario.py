"""
Inversao salarial (novos x veteranos, mesmo cargo/nivel) e analise de
quem esta abaixo do piso da faixa salarial -- e se isso se relaciona
com pedido de demissao.

Le os dados limpos em dados_limpos/. Rodar limpeza_dados_rh.py antes
se a pasta nao existir.
"""
import pandas as pd

from _common import OUT_DIR, carregar, data_referencia

colab, deslig, _hist, clima, faixas = carregar()
REFERENCIA = data_referencia(colab, clima)  # "hoje" dentro do periodo coberto pelos dados

colab["tempo_casa_dias"] = (REFERENCIA - colab["data_admissao"]).dt.days
colab["ativo"] = colab["data_desligamento"].isna()

# ---------------------------------------------------------------------------
# 1) inversao salarial: novos (<1,5 ano) x veteranos (>4 anos), so ativos,
#    mesmo cargo + nivel
# ---------------------------------------------------------------------------
ativos = colab[colab["ativo"]].copy()
novos = ativos[ativos["tempo_casa_dias"] < 1.5 * 365.25]
veteranos = ativos[ativos["tempo_casa_dias"] > 4 * 365.25]

linhas = []
for (cargo, nivel), _ in colab.groupby(["cargo", "nivel"]):
    grp_novos = novos[(novos["cargo"] == cargo) & (novos["nivel"] == nivel)]["salario"]
    grp_vet = veteranos[(veteranos["cargo"] == cargo) & (veteranos["nivel"] == nivel)]["salario"]
    if len(grp_novos) < 3 or len(grp_vet) < 3:
        continue
    diff_pct = (grp_novos.mean() - grp_vet.mean()) / grp_vet.mean() * 100
    linhas.append({
        "cargo": cargo, "nivel": nivel,
        "n_novos": len(grp_novos), "salario_medio_novos": grp_novos.mean(),
        "n_veteranos": len(grp_vet), "salario_medio_veteranos": grp_vet.mean(),
        "diferenca_%": diff_pct,
    })
inversao = pd.DataFrame(linhas).sort_values("diferenca_%", ascending=False)

print("=" * 90)
print("INVERSAO SALARIAL -- ativos com <1,5 ano de casa x ativos com >4 anos, mesmo cargo/nivel")
print("=" * 90)
print(inversao.round(1).to_string(index=False))

n_grupos_invertidos = (inversao["diferenca_%"] > 0).sum()
media_pond = (
    (inversao["diferenca_%"] * inversao[["n_novos", "n_veteranos"]].min(axis=1)).sum()
    / inversao[["n_novos", "n_veteranos"]].min(axis=1).sum()
)
print(f"\n{n_grupos_invertidos} de {len(inversao)} grupos cargo/nivel comparaveis mostram novos ganhando mais que veteranos.")
print(f"Diferenca media ponderada (pelo menor dos dois grupos): {media_pond:+.1f}%")

# ---------------------------------------------------------------------------
# 2) abaixo do piso da faixa -- ativos hoje
# ---------------------------------------------------------------------------
colab_faixa = colab.merge(faixas, on=["cargo", "nivel"], how="left")
colab_faixa["abaixo_piso"] = colab_faixa["salario"] < colab_faixa["faixa_min"]

abaixo_ativos = colab_faixa[colab_faixa["ativo"] & colab_faixa["abaixo_piso"]].copy()
abaixo_ativos["deficit_rs"] = abaixo_ativos["faixa_min"] - abaixo_ativos["salario"]
abaixo_ativos["deficit_%"] = abaixo_ativos["deficit_rs"] / abaixo_ativos["faixa_min"] * 100
abaixo_ativos = abaixo_ativos.sort_values("deficit_%", ascending=False)

print("\n" + "=" * 90)
print(f"PESSOAS ATIVAS HOJE ABAIXO DO PISO DA PROPRIA FAIXA: {len(abaixo_ativos)}")
print("=" * 90)
cols_mostrar = ["colaborador_id", "nome", "area", "cargo", "nivel", "salario", "faixa_min", "deficit_%"]
print(abaixo_ativos[cols_mostrar].round(1).to_string(index=False))

abaixo_ativos[cols_mostrar].to_csv(OUT_DIR / "abaixo_do_piso.csv", sep=";", index=False, encoding="utf-8")
print(f"\nLista completa salva em: {OUT_DIR / 'abaixo_do_piso.csv'}")

# ---------------------------------------------------------------------------
# 3) abaixo do piso x pedido de demissao (todo mundo, ativo ou nao,
#    pelo ultimo salario conhecido)
# ---------------------------------------------------------------------------
colab_deslig = colab_faixa.merge(
    deslig[["colaborador_id", "tipo"]], on="colaborador_id", how="left"
)

resumo = []
for flag, nome in [(True, "Abaixo do piso"), (False, "Dentro ou acima da faixa")]:
    grupo = colab_deslig[colab_deslig["abaixo_piso"] == flag]
    n = len(grupo)
    n_vol = (grupo["tipo"] == "Voluntario").sum()
    resumo.append({"grupo": nome, "n_pessoas": n, "pediram_demissao": n_vol, "taxa_%": n_vol / n * 100})
resumo = pd.DataFrame(resumo)

print("\n" + "=" * 90)
print("ABAIXO DO PISO x PEDIDO DE DEMISSAO (voluntario) -- toda a base, 3 anos")
print("=" * 90)
print(resumo.round(1).to_string(index=False))
razao = resumo.loc[0, "taxa_%"] / resumo.loc[1, "taxa_%"]
print(f"\nQuem esta/esteve abaixo do piso pede demissao {razao:.1f}x mais que quem esta dentro da faixa.")

with open(OUT_DIR / "relatorio_salario.txt", "w", encoding="utf-8") as f:
    f.write("Inversao salarial (novos <1,5 ano x veteranos >4 anos, mesmo cargo/nivel):\n")
    f.write(inversao.round(1).to_string(index=False) + "\n")
    f.write(f"\n{n_grupos_invertidos} de {len(inversao)} grupos com novos ganhando mais.\n")
    f.write(f"Diferenca media ponderada: {media_pond:+.1f}%\n\n")
    f.write(f"Pessoas ativas abaixo do piso: {len(abaixo_ativos)}\n\n")
    f.write("Abaixo do piso x pedido de demissao:\n")
    f.write(resumo.round(1).to_string(index=False) + "\n")
    f.write(f"Razao: {razao:.1f}x\n")
