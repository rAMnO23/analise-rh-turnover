"""
Investigacao aberta: cruza clima, horas extras, efeito gestor, tempo de
casa, promocao e faixa salarial contra a saida voluntaria, testando
hipoteses sobre por que as pessoas saem (inclusive as que nao dao em nada).

Le os dados limpos em dados_limpos/. Salva o relatorio de texto em
graficos/relatorio_investigacao.txt.
"""
import pandas as pd

from _common import OUT_DIR, carregar, data_referencia

colab, deslig, hist, clima, faixas = carregar()
REF = data_referencia(colab, clima)

colab = colab.merge(deslig[["colaborador_id", "tipo", "motivo", "aviso_previo"]], on="colaborador_id", how="left")
colab["saiu_voluntario"] = colab["tipo"] == "Voluntario"

linhas_relatorio = []


def registrar(*partes):
    texto = " ".join(str(p) for p in partes)
    print(texto)
    linhas_relatorio.append(texto)


registrar("=" * 90)
registrar("1) EFEITO GESTOR -- ajustado pela area do gestor (equipes com 8+ pessoas)")
registrar("=" * 90)
gestores = colab.dropna(subset=["gestor_id"]).groupby(["gestor_id", "gestor"]).agg(
    n=("colaborador_id", "size"), area_moda=("area", lambda s: s.mode()[0]), taxa_vol=("saiu_voluntario", "mean"),
).reset_index()
gestores = gestores[gestores["n"] >= 8]
gestores["taxa_vol"] *= 100
media_area = colab.dropna(subset=["gestor_id"]).groupby("area")["saiu_voluntario"].mean() * 100
gestores["media_area"] = gestores["area_moda"].map(media_area)
gestores["delta_vs_area"] = gestores["taxa_vol"] - gestores["media_area"]
gestores = gestores.sort_values("delta_vs_area", ascending=False)
registrar(gestores.round(1).to_string(index=False))

registrar("\n" + "=" * 90)
registrar("2) eNPS (ultima resposta de cada pessoa) x saida voluntaria")
registrar("=" * 90)
ultima = clima.sort_values("data_pesquisa").groupby("colaborador_id").last().reset_index()
ultima["cat_enps"] = pd.cut(ultima["enps"], bins=[-1, 6, 8, 10], labels=["Detrator(0-6)", "Neutro(7-8)", "Promotor(9-10)"])
juntos = colab.merge(
    ultima[["colaborador_id", "cat_enps", "satisfacao_gestor", "satisfacao_salario", "satisfacao_carreira"]],
    on="colaborador_id", how="inner",
)
registrar("cobertura:", len(juntos), "de", len(colab), "colaboradores ja responderam pelo menos 1x")
resumo_enps = juntos.groupby("cat_enps", observed=True).agg(n=("colaborador_id", "size"), taxa_vol=("saiu_voluntario", "mean"))
resumo_enps["taxa_vol"] *= 100
registrar(resumo_enps.round(1))
registrar("\nsatisfacao_salario media (ficou x pediu demissao):")
registrar(juntos.groupby("saiu_voluntario")["satisfacao_salario"].mean().round(2))
registrar("satisfacao_gestor media (ficou x pediu demissao):")
registrar(juntos.groupby("saiu_voluntario")["satisfacao_gestor"].mean().round(2))

registrar("\n" + "=" * 90)
registrar("3) HORA EXTRA CRONICA (>25h em >=30% dos meses) x saida voluntaria")
registrar("=" * 90)
media_he = hist.groupby("colaborador_id")["horas_extras"].mean().reset_index(name="media_he")
pct_cronico = hist.assign(cron=hist["horas_extras"] > 25).groupby("colaborador_id")["cron"].mean().reset_index(name="pct_meses_cronicos")
he = media_he.merge(pct_cronico, on="colaborador_id")
juntos_he = colab.merge(he, on="colaborador_id", how="inner")
juntos_he["cronico"] = juntos_he["pct_meses_cronicos"] >= 0.30
g1, g0 = juntos_he[juntos_he["cronico"]], juntos_he[~juntos_he["cronico"]]
registrar(f"  cronicos: n={len(g1)} taxa_vol={g1['saiu_voluntario'].mean()*100:.1f}%")
registrar(f"  nao cronicos: n={len(g0)} taxa_vol={g0['saiu_voluntario'].mean()*100:.1f}%")
media_falt = hist.groupby("colaborador_id")["faltas_dias"].mean().reset_index(name="media_faltas")
juntos_f = colab.merge(media_falt, on="colaborador_id", how="inner")
registrar("\nfaltas: media de faltas/mes (ficou x pediu demissao):")
registrar(juntos_f.groupby("saiu_voluntario")["media_faltas"].mean().round(2))

registrar("\n" + "=" * 90)
registrar("4) QUANDO as pessoas saem -- tempo de casa na saida voluntaria")
registrar("=" * 90)
vol = colab[colab["saiu_voluntario"]].copy()
vol["meses_ate_sair"] = (vol["data_desligamento"] - vol["data_admissao"]).dt.days / 30.44
registrar(vol["meses_ate_sair"].describe().round(1))
registrar("% que sai no primeiro ano:", round((vol["meses_ate_sair"] <= 12).mean() * 100, 1))
registrar("% que sai entre 1-2 anos:", round(((vol["meses_ate_sair"] > 12) & (vol["meses_ate_sair"] <= 24)).mean() * 100, 1))
registrar("% que sai entre 2-4 anos:", round(((vol["meses_ate_sair"] > 24) & (vol["meses_ate_sair"] <= 48)).mean() * 100, 1))
registrar("% que sai apos 4 anos:", round((vol["meses_ate_sair"] > 48).mean() * 100, 1))

registrar("\n" + "=" * 90)
registrar("5) ESTAGNACAO DE CARREIRA -- tempo desde ultima promocao (tenure > 2 anos)")
registrar("=" * 90)
elegivel = colab[(REF - colab["data_admissao"]).dt.days > 730].copy()
data_ref_pessoa = elegivel["data_desligamento"].fillna(REF)
elegivel["meses_desde_promocao"] = (data_ref_pessoa - elegivel["data_ultima_promocao"]).dt.days / 30.44
registrar(elegivel.groupby("saiu_voluntario")["meses_desde_promocao"].mean().round(1))

registrar("\n" + "=" * 90)
registrar("6) RISCO COMPOSTO -- Atendimento + Presencial + abaixo do piso")
registrar("=" * 90)
cf = colab.merge(faixas, on=["cargo", "nivel"], how="left")
cf["abaixo_piso"] = cf["salario"] < cf["faixa_min"]
combos = [
    ("Atendimento + Presencial + abaixo do piso", (cf["area"] == "Atendimento") & (cf["modalidade"] == "Presencial") & cf["abaixo_piso"]),
    ("Atendimento (geral)", cf["area"] == "Atendimento"),
    ("Resto da empresa", cf["area"] != "Atendimento"),
    ("Abaixo do piso (geral)", cf["abaixo_piso"]),
]
for label, mask in combos:
    g = cf[mask]
    registrar(f"  {label}: n={len(g)}, taxa_saida_voluntaria={g['saiu_voluntario'].mean()*100:.1f}%")

registrar("\n" + "=" * 90)
registrar("7) MOTIVO DECLARADO -- distribuicao entre quem pediu demissao")
registrar("=" * 90)
registrar(deslig[deslig["tipo"] == "Voluntario"]["motivo"].value_counts(normalize=True).mul(100).round(1))

registrar("\n" + "=" * 90)
registrar("8) TESTES SEM SINAL (candidatos a 'achado fraco/coincidencia')")
registrar("=" * 90)
colab["idade"] = (colab["data_desligamento"].fillna(REF) - colab["data_nascimento"]).dt.days / 365.25
registrar("idade media (ficou x pediu demissao):")
registrar(colab.groupby("saiu_voluntario")["idade"].mean().round(1))
uf_counts = colab["uf"].value_counts()
ufs_validas = uf_counts[uf_counts >= 30].index
registrar("\ntaxa de saida voluntaria por UF (n>=30):")
registrar(colab[colab["uf"].isin(ufs_validas)].groupby("uf")["saiu_voluntario"].agg(["size", "mean"]))
registrar("\naviso_previo (Trabalhado x Indenizado) cruzado com tipo:")
registrar(pd.crosstab(deslig["tipo"], deslig["aviso_previo"]))

(OUT_DIR / "relatorio_investigacao.txt").write_text("\n".join(linhas_relatorio), encoding="utf-8")
print(f"\nRelatorio salvo em: {OUT_DIR / 'relatorio_investigacao.txt'}")
