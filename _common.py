"""
Funcoes compartilhadas pelos scripts de analise (analise_turnover.py,
analise_salario.py, analise_investigacao.py, gerar_dashboard.py).

Centraliza carga dos dados limpos e o calculo automatico do periodo/data
de referencia, para que os scripts nao tenham datas fixas "chumbadas" e
funcionem sozinhos a cada novo trimestre, sem edicao manual.
"""
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).parent
IN_DIR = BASE_DIR / "dados_limpos"
OUT_DIR = BASE_DIR / "graficos"
OUT_DIR.mkdir(exist_ok=True)


def carregar():
    colab = pd.read_csv(IN_DIR / "colaboradores.csv", sep=";", encoding="utf-8")
    for c in ["data_admissao", "data_desligamento", "data_nascimento", "data_ultima_promocao"]:
        colab[c] = pd.to_datetime(colab[c], format="%Y-%m-%d", errors="coerce")
    colab["ativo"] = colab["data_desligamento"].isna()

    deslig = pd.read_csv(IN_DIR / "desligamentos.csv", sep=";", encoding="utf-8")
    deslig["data_desligamento"] = pd.to_datetime(deslig["data_desligamento"], format="%Y-%m-%d", errors="coerce")

    hist = pd.read_csv(IN_DIR / "historico_mensal.csv", sep=";", encoding="utf-8")

    clima = pd.read_csv(IN_DIR / "pesquisa_clima.csv", sep=";", encoding="utf-8")
    clima["data_pesquisa"] = pd.to_datetime(clima["data_pesquisa"], format="%Y-%m-%d", errors="coerce")

    faixas = pd.read_csv(IN_DIR / "faixas_salariais.csv", sep=";", encoding="utf-8")

    return colab, deslig, hist, clima, faixas


def periodo_meses(hist):
    """Range de meses (jan/2023 a dez/2025 hoje; muda sozinho a cada trimestre)."""
    meses = pd.PeriodIndex(hist["mes"], freq="M")
    return pd.period_range(meses.min(), meses.max(), freq="M")


def data_referencia(colab, clima):
    """'Hoje', para calculo de tempo de casa/idade -- a data mais recente
    encontrada em qualquer coluna de data da base (nao e a data real de hoje,
    e sim o fim do periodo coberto pelos dados)."""
    candidatas = [colab["data_admissao"].max(), colab["data_desligamento"].max(), clima["data_pesquisa"].max()]
    return max(d for d in candidatas if pd.notna(d))
