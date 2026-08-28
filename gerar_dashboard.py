"""
Gera dashboard_rh.html: painel autocontido (1 arquivo, sem internet) para
apresentar o diagnostico de turnover a diretoria. Le os dados limpos em
dados_limpos/ e escreve o HTML final direto na raiz do projeto.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from _common import BASE_DIR, carregar, data_referencia, periodo_meses

colab, deslig, hist, clima, faixas = carregar()
REF = data_referencia(colab, clima)
MESES = periodo_meses(hist)
N_ANOS = len(MESES) / 12

deslig = deslig.merge(
    colab[["colaborador_id", "area", "modalidade", "salario", "gestor_id", "gestor"]],
    on="colaborador_id", how="left",
)
deslig["mes"] = deslig["data_desligamento"].dt.to_period("M")


def headcount_mensal(df, mask=None):
    base = df if mask is None else df[mask]
    inicio = MESES.to_timestamp().values[None, :]
    adm = base["data_admissao"].values[:, None]
    sem_saida = base["data_desligamento"].isna().values[:, None]
    dt_saida = base["data_desligamento"].values[:, None]
    ativo = (adm <= inicio) & (sem_saida | (dt_saida >= inicio))
    return pd.Series(ativo.sum(axis=0), index=MESES)


def deslig_mensal(df, tipo, mask=None):
    base = df if mask is None else df[mask]
    base = base[base["tipo"] == tipo]
    return base.groupby("mes").size().reindex(MESES, fill_value=0)


# ------------------------------------------------------------------ KPIs topo
headcount_atual = int(colab["ativo"].sum())

hc_mensal = headcount_mensal(colab)
vol_mensal = deslig_mensal(deslig, "Voluntario")
invol_mensal = deslig_mensal(deslig, "Involuntario")
taxa_vol_mensal = vol_mensal / hc_mensal * 100
taxa_invol_mensal = invol_mensal / hc_mensal * 100

anos = sorted(MESES.year.unique())
taxas_anuais_total, taxas_anuais_vol = [], []
for ano in anos:
    idx = [m for m in MESES if m.year == ano]
    hc_medio = hc_mensal.loc[idx].mean()
    taxas_anuais_total.append((vol_mensal.loc[idx].sum() + invol_mensal.loc[idx].sum()) / hc_medio * 100)
    taxas_anuais_vol.append(vol_mensal.loc[idx].sum() / hc_medio * 100)

turnover_periodo_pct = float(np.mean(taxas_anuais_total))
turnover_voluntario_pct = float(np.mean(taxas_anuais_vol))
custo_estimado = float((deslig["salario"] * 3).sum())

ultima_onda = clima[clima["data_pesquisa"] == clima["data_pesquisa"].max()].copy()
ultima_onda["cat"] = pd.cut(ultima_onda["enps"], bins=[-1, 6, 8, 10], labels=["det", "neu", "pro"])
enps_geral = round((ultima_onda["cat"] == "pro").mean() * 100 - (ultima_onda["cat"] == "det").mean() * 100)
data_ultima_onda = clima["data_pesquisa"].max().strftime("%m/%Y")

serie_mensal = {
    "labels": [str(m) for m in MESES],
    "voluntario": [round(float(x), 2) for x in taxa_vol_mensal.values],
    "involuntario": [round(float(x), 2) for x in taxa_invol_mensal.values],
}


def abertura_por(coluna):
    linhas = []
    for valor in sorted(colab[coluna].dropna().unique()):
        mc, md = colab[coluna] == valor, deslig[coluna] == valor
        hc = headcount_mensal(colab, mc).mean()
        vol = deslig_mensal(deslig, "Voluntario", md).sum()
        invol = deslig_mensal(deslig, "Involuntario", md).sum()
        linhas.append({
            "nome": valor,
            "taxa_vol": round(float(vol / hc / N_ANOS * 100), 1),
            "taxa_invol": round(float(invol / hc / N_ANOS * 100), 1),
        })
    return sorted(linhas, key=lambda r: r["taxa_vol"] + r["taxa_invol"], reverse=True)


por_area = abertura_por("area")
por_modalidade = abertura_por("modalidade")

g = colab.dropna(subset=["gestor_id"])
g_desl = deslig.dropna(subset=["gestor_id"])
ranking = []
for (gid, gname), sub in g.groupby(["gestor_id", "gestor"]):
    n = len(sub)
    if n < 5:
        continue
    d = g_desl[g_desl["gestor_id"] == gid]
    vol, invol = int((d["tipo"] == "Voluntario").sum()), int((d["tipo"] == "Involuntario").sum())
    ranking.append({"gestor": gname, "area": sub["area"].mode()[0], "n": n, "vol": vol, "invol": invol,
                     "total": vol + invol, "taxa": round((vol + invol) / n * 100, 1)})
ranking = sorted(ranking, key=lambda r: r["total"], reverse=True)[:10]

bandas = []
for _, fx in faixas.iterrows():
    sub = colab[colab["ativo"] & (colab["cargo"] == fx["cargo"]) & (colab["nivel"] == fx["nivel"])]["salario"]
    if len(sub) == 0:
        continue
    bandas.append({
        "grupo": f"{fx['cargo']} {fx['nivel']}",
        "faixa_min": float(fx["faixa_min"]), "faixa_media": float(fx["faixa_media"]), "faixa_max": float(fx["faixa_max"]),
        "sal_min": float(sub.min()), "sal_p25": float(sub.quantile(.25)), "sal_mediana": float(sub.median()),
        "sal_p75": float(sub.quantile(.75)), "sal_max": float(sub.max()), "n": int(len(sub)),
        "abaixo_piso": int((sub < fx["faixa_min"]).sum()),
    })
bandas = sorted(bandas, key=lambda b: b["faixa_media"])

ultima_pessoa = clima.sort_values("data_pesquisa").groupby("colaborador_id").last().reset_index()
ultima_pessoa["cat"] = pd.cut(ultima_pessoa["enps"], bins=[-1, 6, 8, 10], labels=["Detrator", "Neutro", "Promotor"])
j = colab.merge(deslig[["colaborador_id", "tipo"]], on="colaborador_id", how="left")
j = j.merge(ultima_pessoa[["colaborador_id", "cat"]], on="colaborador_id", how="inner")
j["saiu_vol"] = j["tipo"] == "Voluntario"
enps_x_saida = [
    {"cat": c, "n": int(len(j[j["cat"] == c])), "taxa": round(float(j[j["cat"] == c]["saiu_vol"].mean() * 100), 1)}
    for c in ["Detrator", "Neutro", "Promotor"]
]

DATA = {
    "gerado_em": pd.Timestamp.now().strftime("%d/%m/%Y"),
    "periodo": f"{MESES[0]} a {MESES[-1]}",
    "kpi": {
        "headcount_atual": headcount_atual,
        "turnover_periodo_pct": round(turnover_periodo_pct, 1),
        "turnover_voluntario_pct": round(turnover_voluntario_pct, 1),
        "custo_estimado": round(custo_estimado, 0),
        "enps_geral": int(enps_geral),
        "enps_onda": data_ultima_onda,
    },
    "serie_mensal": serie_mensal,
    "por_area": por_area,
    "por_modalidade": por_modalidade,
    "ranking_gestores": ranking,
    "bandas_salariais": bandas,
    "enps_x_saida": enps_x_saida,
}

TEMPLATE = (BASE_DIR / "dashboard_template.html").read_text(encoding="utf-8")
html_final = TEMPLATE.replace("__DATA_JSON__", json.dumps(DATA, ensure_ascii=False))
(BASE_DIR / "dashboard_rh.html").write_text(html_final, encoding="utf-8")
print(f"Dashboard gerado: {BASE_DIR / 'dashboard_rh.html'}  (periodo: {DATA['periodo']})")
