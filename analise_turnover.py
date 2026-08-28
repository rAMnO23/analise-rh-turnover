"""
Dimensionamento do turnover: taxa do periodo, evolucao mes a mes
(voluntario x involuntario), e abertura por area e por modalidade.

Le os dados ja limpos em dados_limpos/ (rodar limpeza_dados_rh.py antes,
se ainda nao tiver essa pasta). Gera um dashboard em graficos/turnover.png
e imprime o relatorio numerico no terminal.
"""
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

from _common import OUT_DIR, carregar, periodo_meses

# cores: slot 1 (azul) e slot 2 (laranja) da paleta categorica padrao --
# mesma identidade (voluntario=azul, involuntario=laranja) em todos os graficos
COR_VOL = "#2a78d6"
COR_INVOL = "#eb6834"
COR_TENDENCIA = "#52514e"
COR_GRID = "#e1e0d9"
COR_EIXO = "#c3c2b7"
COR_TEXTO = "#0b0b0b"
COR_TEXTO_SEC = "#52514e"
COR_MUTED = "#898781"
SURFACE = "#fcfcfb"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
    "text.color": COR_TEXTO,
    "axes.edgecolor": COR_EIXO,
    "axes.labelcolor": COR_TEXTO_SEC,
    "xtick.color": COR_MUTED,
    "ytick.color": COR_MUTED,
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
})


# ---------------------------------------------------------------------------
# carga
# ---------------------------------------------------------------------------
colab, deslig, hist, _clima, _faixas = carregar()
MESES = periodo_meses(hist)
N_ANOS = len(MESES) / 12

deslig = deslig.merge(colab[["colaborador_id", "area", "modalidade"]], on="colaborador_id", how="left")
deslig["mes"] = deslig["data_desligamento"].dt.to_period("M")


# ---------------------------------------------------------------------------
# headcount ativo no INICIO de cada mes, com filtro opcional (area/modalidade)
# ---------------------------------------------------------------------------
def headcount_mensal(df, mask=None):
    base = df if mask is None else df[mask]
    inicio_mes = MESES.to_timestamp()
    admissao = base["data_admissao"].values[:, None]
    deslig_col = base["data_desligamento"]
    sem_saida = deslig_col.isna().values[:, None]
    data_saida = deslig_col.values[:, None]
    ativo = (admissao <= inicio_mes.values[None, :]) & (
        sem_saida | (data_saida >= inicio_mes.values[None, :])
    )
    return pd.Series(ativo.sum(axis=0), index=MESES)


def desligados_mensal(df_deslig, tipo, mask=None):
    base = df_deslig if mask is None else df_deslig[mask]
    base = base[base["tipo"] == tipo]
    contagem = base.groupby("mes").size()
    return contagem.reindex(MESES, fill_value=0)


# ---------------------------------------------------------------------------
# serie mensal geral
# ---------------------------------------------------------------------------
headcount = headcount_mensal(colab)
vol_mes = desligados_mensal(deslig, "Voluntario")
invol_mes = desligados_mensal(deslig, "Involuntario")

serie = pd.DataFrame({
    "headcount": headcount,
    "voluntario": vol_mes,
    "involuntario": invol_mes,
})
serie["total"] = serie["voluntario"] + serie["involuntario"]
serie["taxa_vol"] = serie["voluntario"] / serie["headcount"] * 100
serie["taxa_invol"] = serie["involuntario"] / serie["headcount"] * 100
serie["taxa_total"] = serie["taxa_vol"] + serie["taxa_invol"]
serie["media_movel_3m"] = serie["taxa_total"].rolling(3, min_periods=1).mean()

# ---------------------------------------------------------------------------
# resumo anual e do periodo
# ---------------------------------------------------------------------------
anos = sorted(MESES.year.unique())
resumo_anual = []
for ano in anos:
    sub = serie[serie.index.year == ano]
    hc_medio = sub["headcount"].mean()
    vol = sub["voluntario"].sum()
    invol = sub["involuntario"].sum()
    resumo_anual.append({
        "ano": ano,
        "headcount_medio": hc_medio,
        "voluntario": vol,
        "involuntario": invol,
        "total": vol + invol,
        "taxa_vol_%": vol / hc_medio * 100,
        "taxa_invol_%": invol / hc_medio * 100,
        "taxa_total_%": (vol + invol) / hc_medio * 100,
    })
resumo_anual = pd.DataFrame(resumo_anual)

hc_medio_periodo = serie["headcount"].mean()
total_vol = serie["voluntario"].sum()
total_invol = serie["involuntario"].sum()
total_geral = total_vol + total_invol
taxa_acumulada_3anos = total_geral / hc_medio_periodo * 100
taxa_media_anual = resumo_anual["taxa_total_%"].mean()

x = np.arange(len(serie))
slope, intercept = np.polyfit(x, serie["taxa_total_%"] if False else serie["taxa_total"], 1)
variacao_mensal_pp = slope  # pontos percentuais / mes, coeficiente da regressao linear
tendencia = "piorando (subindo)" if slope > 0.01 else ("melhorando (caindo)" if slope < -0.01 else "estavel")


# ---------------------------------------------------------------------------
# abertura por area e por modalidade (taxa anualizada = media dos 3 anos)
# ---------------------------------------------------------------------------
def abertura_por(coluna):
    linhas = []
    for valor in sorted(colab[coluna].dropna().unique()):
        mask_colab = colab[coluna] == valor
        mask_deslig = deslig[coluna] == valor
        hc = headcount_mensal(colab, mask_colab)
        vol = desligados_mensal(deslig, "Voluntario", mask_deslig).sum()
        invol = desligados_mensal(deslig, "Involuntario", mask_deslig).sum()
        hc_medio = hc.mean()
        total = vol + invol
        linhas.append({
            coluna: valor,
            "headcount_medio": hc_medio,
            "voluntario": vol,
            "involuntario": invol,
            "total": total,
            "pct_do_total_saidas": total / total_geral * 100,
            "taxa_vol_%_anual": vol / hc_medio / N_ANOS * 100,
            "taxa_invol_%_anual": invol / hc_medio / N_ANOS * 100,
            "taxa_total_%_anual": total / hc_medio / N_ANOS * 100,
        })
    return pd.DataFrame(linhas).sort_values("taxa_total_%_anual", ascending=False).reset_index(drop=True)


por_area = abertura_por("area")
por_modalidade = abertura_por("modalidade")

# ---------------------------------------------------------------------------
# relatorio de texto
# ---------------------------------------------------------------------------
print("=" * 78)
print(f"DIMENSIONAMENTO DO TURNOVER -- {MESES[0]} a {MESES[-1]}")
print("=" * 78)
print(f"\nHeadcount medio do periodo: {hc_medio_periodo:.0f} pessoas")
print(f"Total de saidas no periodo: {total_geral} ({total_vol} voluntarias + {total_invol} involuntarias)")
print(f"Taxa acumulada nos 3 anos:  {taxa_acumulada_3anos:.1f}%")
print(f"Taxa media anual:           {taxa_media_anual:.1f}%")
print(f"Tendencia mensal (regressao linear): {variacao_mensal_pp:+.3f} p.p./mes -> {tendencia}")

print("\n--- Por ano ---")
print(resumo_anual.round(1).to_string(index=False))

print("\n--- Por area (taxa anualizada, ordenado do pior pro melhor) ---")
print(por_area.round(1).to_string(index=False))

print("\n--- Por modalidade (taxa anualizada, ordenado do pior pro melhor) ---")
print(por_modalidade.round(1).to_string(index=False))

with open(OUT_DIR / "relatorio_turnover.txt", "w", encoding="utf-8") as f:
    f.write(f"Headcount medio do periodo: {hc_medio_periodo:.0f} pessoas\n")
    f.write(f"Total de saidas no periodo: {total_geral} ({total_vol} voluntarias + {total_invol} involuntarias)\n")
    f.write(f"Taxa acumulada nos 3 anos:  {taxa_acumulada_3anos:.1f}%\n")
    f.write(f"Taxa media anual:           {taxa_media_anual:.1f}%\n")
    f.write(f"Tendencia mensal: {variacao_mensal_pp:+.3f} p.p./mes -> {tendencia}\n\n")
    f.write("Por ano:\n" + resumo_anual.round(1).to_string(index=False) + "\n\n")
    f.write("Por area:\n" + por_area.round(1).to_string(index=False) + "\n\n")
    f.write("Por modalidade:\n" + por_modalidade.round(1).to_string(index=False) + "\n")


# ---------------------------------------------------------------------------
# dashboard visual
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(13, 10), facecolor=SURFACE)
gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 1], hspace=0.38, wspace=0.28)

# --- painel 1: evolucao mensal (stacked bar + tendencia) --------------------
ax1 = fig.add_subplot(gs[0, :])
xpos = np.arange(len(serie))
ax1.bar(xpos, serie["taxa_vol"], color=COR_VOL, width=0.8, label="Voluntario",
        edgecolor=SURFACE, linewidth=0.6)
ax1.bar(xpos, serie["taxa_invol"], bottom=serie["taxa_vol"], color=COR_INVOL, width=0.8,
        label="Involuntario", edgecolor=SURFACE, linewidth=0.6)
ax1.plot(xpos, serie["media_movel_3m"], color=COR_TENDENCIA, linewidth=2, linestyle="--",
         label="Media movel 3 meses")

# linhas verticais separando os anos + rotulo do ano
for ano in anos:
    idx_jan = serie.index.get_loc(pd.Period(f"{ano}-01", freq="M"))
    if ano != anos[0]:
        ax1.axvline(idx_jan - 0.5, color=COR_GRID, linewidth=1)
    meio_ano = idx_jan + 5.5
    ax1.text(meio_ano, ax1.get_ylim()[1] if False else None, "", visible=False)

ax1.set_xticks([serie.index.get_loc(pd.Period(f"{a}-07", freq="M")) for a in anos])
ax1.set_xticklabels([str(a) for a in anos], color=COR_TEXTO_SEC, fontsize=11)
ax1.set_ylabel("Saidas no mes / headcount do mes (%)")
ax1.set_title("Turnover mensal -- voluntario x involuntario", fontsize=13, color=COR_TEXTO, loc="left", pad=14)
ax1.yaxis.set_major_formatter(mticker.PercentFormatter())
ax1.grid(axis="y", color=COR_GRID, linewidth=0.8, zorder=0)
ax1.set_axisbelow(True)
for spine in ["top", "right", "left"]:
    ax1.spines[spine].set_visible(False)
ax1.spines["bottom"].set_color(COR_EIXO)
ax1.legend(frameon=False, loc="upper left", ncol=3, fontsize=10)
ax1.set_xlim(-0.7, len(serie) - 0.3)


# --- helper para os paineis de barra horizontal (area / modalidade) --------
def painel_barras(ax, df, coluna, titulo):
    df = df.sort_values("taxa_total_%_anual")
    y = np.arange(len(df))
    ax.barh(y, df["taxa_vol_%_anual"], color=COR_VOL, label="Voluntario",
            edgecolor=SURFACE, linewidth=0.6, height=0.65)
    ax.barh(y, df["taxa_invol_%_anual"], left=df["taxa_vol_%_anual"], color=COR_INVOL,
            label="Involuntario", edgecolor=SURFACE, linewidth=0.6, height=0.65)
    for yi, total in zip(y, df["taxa_total_%_anual"]):
        ax.text(total + 0.6, yi, f"{total:.0f}%", va="center", ha="left",
                fontsize=9.5, color=COR_TEXTO_SEC)
    ax.set_yticks(y)
    ax.set_yticklabels(df[coluna], fontsize=10, color=COR_TEXTO)
    ax.set_xlabel("Taxa de turnover anualizada (%)")
    ax.set_title(titulo, fontsize=12, color=COR_TEXTO, loc="left", pad=10)
    ax.grid(axis="x", color=COR_GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(COR_EIXO)
    ax.set_xlim(0, df["taxa_total_%_anual"].max() * 1.22)


ax2 = fig.add_subplot(gs[1, 0])
painel_barras(ax2, por_area, "area", "Turnover anualizado por area")

ax3 = fig.add_subplot(gs[1, 1])
painel_barras(ax3, por_modalidade, "modalidade", "Turnover anualizado por modalidade")

handles, labels = ax2.get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, fontsize=10, bbox_to_anchor=(0.5, -0.02))

fig.suptitle(f"Turnover -- {MESES[0]} a {MESES[-1]}", fontsize=15, color=COR_TEXTO, x=0.02, ha="left", y=0.98)

fig.savefig(OUT_DIR / "turnover.png", dpi=160, bbox_inches="tight", facecolor=SURFACE)
print(f"\nDashboard salvo em: {OUT_DIR / 'turnover.png'}")
