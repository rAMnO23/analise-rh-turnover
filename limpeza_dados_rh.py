"""
Limpeza dos dados de RH.
Le os 5 CSVs originais, corrige os problemas de qualidade encontrados na
inspecao (formatos mistos, duplicatas, encoding, categorias inconsistentes,
valores impossiveis) e grava versoes limpas em ./dados_limpos/.

Saida: CSVs com separador ';', encoding utf-8, datas em ISO (AAAA-MM-DD),
numeros como numero (nao texto), categorias padronizadas.
Tambem imprime um relatorio do que foi corrigido em cada etapa.
"""
import re
import shutil
import unicodedata
from pathlib import Path

import pandas as pd

IN_DIR = Path(__file__).parent
OUT_DIR = IN_DIR / "dados_limpos"
BACKUP_DIR = IN_DIR / "backup_original"
OUT_DIR.mkdir(exist_ok=True)
BACKUP_DIR.mkdir(exist_ok=True)

ARQUIVOS_ORIGINAIS = [
    "colaboradores.csv",
    "historico_mensal.csv",
    "pesquisa_clima.csv",
    "desligamentos.csv",
    "faixas_salariais.csv",
]


def faz_backup():
    """Copia os CSVs originais para backup_original/ antes de qualquer limpeza."""
    for nome in ARQUIVOS_ORIGINAIS:
        shutil.copy2(IN_DIR / nome, BACKUP_DIR / nome)
    log(f"[backup] copiados {len(ARQUIVOS_ORIGINAIS)} arquivos originais para {BACKUP_DIR}")

relatorio = []


def log(msg):
    relatorio.append(msg)
    print(msg)


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def normaliza_chave(s: str) -> str:
    """minusculo, sem acento, sem espaco extra -- usado so pra comparar/mapear"""
    return strip_accents(str(s)).strip().lower()


# ---------------------------------------------------------------------------
# colaboradores.csv
# ---------------------------------------------------------------------------
def limpa_colaboradores():
    df = pd.read_csv(IN_DIR / "colaboradores.csv", sep=";", encoding="utf-8")
    n0 = len(df)

    # 1) duplicatas exatas
    dups = df.duplicated().sum()
    df = df.drop_duplicates()
    log(f"[colaboradores] removidas {dups} linhas duplicadas exatas ({n0} -> {len(df)})")

    # 2) area: colapsar grafias/encoding diferentes para a mesma area
    mapa_area = {
        "atendimento": "Atendimento",
        "operacoes": "Operacoes",
        "comercial": "Comercial",
        "logistica": "Logistica",
        "tecnologia": "Tecnologia",
        "ti": "Tecnologia",
        "t.i.": "Tecnologia",
        "financeiro": "Financeiro",
        "marketing": "Marketing",
        "rh": "RH",
    }
    antes = df["area"].nunique()
    df["area"] = df["area"].map(lambda x: mapa_area.get(normaliza_chave(x), x))
    log(f"[colaboradores] area: {antes} valores distintos -> {df['area'].nunique()}")

    # 3) cargo: caixa alta / espaco sobrando
    antes = df["cargo"].nunique()
    df["cargo"] = df["cargo"].str.strip().str.lower().str.capitalize()
    log(f"[colaboradores] cargo: {antes} valores distintos -> {df['cargo'].nunique()}")

    # 4) modalidade: colapsar variantes (inclui "Home Office" como categoria propria)
    mapa_modalidade = {
        "presencial": "Presencial",
        "hibrido": "Hibrido",
        "remoto": "Remoto",
        "home office": "Home Office",
    }
    antes = df["modalidade"].nunique()
    df["modalidade"] = df["modalidade"].map(lambda x: mapa_modalidade.get(normaliza_chave(x), x))
    log(f"[colaboradores] modalidade: {antes} valores distintos -> {df['modalidade'].nunique()}")

    # 5) salario: texto "R$ 2.044,13" ou "2044.13" -> float
    def parse_salario(v):
        v = str(v).strip()
        if v.startswith("R$"):
            v = v.replace("R$", "").strip().replace(".", "").replace(",", ".")
        return float(v)

    n_moeda = df["salario"].astype(str).str.contains("R$", regex=False).sum()
    df["salario"] = df["salario"].apply(parse_salario)
    log(f"[colaboradores] salario: convertidas {n_moeda} linhas de formato 'R$ X.XXX,XX' para numero")

    # 6) datas: DD/MM/AAAA -> datetime (ISO na saida)
    for col in ["data_admissao", "data_desligamento", "data_nascimento", "data_ultima_promocao"]:
        df[col] = pd.to_datetime(df[col], format="%d/%m/%Y", errors="coerce")

    # 7) desligamento anterior a admissao (impossivel) -> tratar como erro de
    #    cadastro: a data de desligamento nao e confiavel, entao anula-se so ela
    #    (mantem a pessoa como "ativa" ate confirmacao, em vez de inventar uma data)
    invalido = df["data_desligamento"].notna() & (df["data_desligamento"] < df["data_admissao"])
    log(f"[colaboradores] {invalido.sum()} linha(s) com data_desligamento anterior a data_admissao "
        f"-> data_desligamento anulada (tratada como erro de digitacao)")
    df.loc[invalido, "data_desligamento"] = pd.NaT

    # 8) gestor_id/gestor em branco: mantido como esta (ausencia legitima -
    #    provavelmente reporta direto a diretoria), so documentado
    n_sem_gestor = df["gestor_id"].isna().sum()
    log(f"[colaboradores] {n_sem_gestor} linha(s) sem gestor (mantido em branco, nao e erro)")

    df.to_csv(OUT_DIR / "colaboradores.csv", sep=";", index=False, encoding="utf-8",
              date_format="%Y-%m-%d")
    return df


# ---------------------------------------------------------------------------
# historico_mensal.csv
# ---------------------------------------------------------------------------
MESES_PT = {
    "jan": "01", "fev": "02", "mar": "03", "abr": "04", "mai": "05", "jun": "06",
    "jul": "07", "ago": "08", "set": "09", "out": "10", "nov": "11", "dez": "12",
}


def normaliza_mes(v: str) -> str:
    v = str(v).strip()
    if re.match(r"^\d{4}-\d{2}$", v):
        return v
    m = re.match(r"^([a-z]{3})/(\d{2})$", v.lower())
    if m:
        mes, ano2 = m.groups()
        return f"20{ano2}-{MESES_PT[mes]}"
    return v


def limpa_historico(ids_validos: set):
    df = pd.read_csv(IN_DIR / "historico_mensal.csv", sep=";", encoding="utf-8")
    n0 = len(df)

    # 1) duplicatas exatas
    dups = df.duplicated().sum()
    df = df.drop_duplicates()
    log(f"[historico_mensal] removidas {dups} linhas duplicadas exatas ({n0} -> {len(df)})")

    # 2) linhas orfas: colaborador_id que nao existe no cadastro
    orfaos = ~df["colaborador_id"].isin(ids_validos)
    log(f"[historico_mensal] removidas {orfaos.sum()} linhas orfas (colaborador_id inexistente em colaboradores.csv)")
    df = df[~orfaos]

    # 3) mes: formato misto -> AAAA-MM
    df["mes"] = df["mes"].apply(normaliza_mes)

    # 4) horas_extras negativas (impossivel) -> corrige sinal (erro de digitacao)
    neg = (df["horas_extras"] < 0).sum()
    df["horas_extras"] = df["horas_extras"].abs()
    log(f"[historico_mensal] corrigido sinal de {neg} valor(es) negativo(s) em horas_extras")

    # 5) faltas_dias: "3 dias" -> 3
    df["faltas_dias"] = df["faltas_dias"].astype(str).str.extract(r"(\d+)").astype(int)

    df.to_csv(OUT_DIR / "historico_mensal.csv", sep=";", index=False, encoding="utf-8")
    return df


# ---------------------------------------------------------------------------
# pesquisa_clima.csv
# ---------------------------------------------------------------------------
MAPA_LIKERT = {
    "discordo totalmente": 1,
    "discordo": 2,
    "neutro": 3,
    "concordo": 4,
    "concordo totalmente": 5,
}


def limpa_pesquisa_clima():
    df = pd.read_csv(IN_DIR / "pesquisa_clima.csv", sep=";", encoding="utf-8")

    # 1) enps: "8 - nota 8" -> 8
    df["enps"] = df["enps"].astype(str).str.extract(r"^(\d+)").astype(int)

    # 2) satisfacao_gestor: rotulo Likert -> escala 1-5
    def parse_gestor(v):
        v = str(v).strip()
        if v.isdigit():
            return int(v)
        return MAPA_LIKERT[normaliza_chave(v)]

    n_texto = df["satisfacao_gestor"].apply(lambda v: not str(v).strip().isdigit()).sum()
    df["satisfacao_gestor"] = df["satisfacao_gestor"].apply(parse_gestor)
    log(f"[pesquisa_clima] satisfacao_gestor: convertidos {n_texto} rotulos Likert (ex.: 'Concordo totalmente') para escala 1-5")

    # 3) satisfacao_carreira: nulo mantido como nulo (nao inventar resposta)
    n_nulo = df["satisfacao_carreira"].isna().sum()
    log(f"[pesquisa_clima] satisfacao_carreira: {n_nulo} valor(es) em branco mantidos como nulo (nao imputado)")

    # 4) data: DD/MM/AAAA -> ISO
    df["data_pesquisa"] = pd.to_datetime(df["data_pesquisa"], format="%d/%m/%Y", errors="coerce")

    df.to_csv(OUT_DIR / "pesquisa_clima.csv", sep=";", index=False, encoding="utf-8",
              date_format="%Y-%m-%d")
    return df


# ---------------------------------------------------------------------------
# desligamentos.csv
# ---------------------------------------------------------------------------
def limpa_desligamentos():
    # arquivo original nao esta em utf-8
    df = pd.read_csv(IN_DIR / "desligamentos.csv", sep=";", encoding="cp1252")

    df["tipo"] = df["tipo"].str.strip().str.lower().str.capitalize()
    log(f"[desligamentos] tipo: casing padronizado -> {sorted(df['tipo'].unique())}")

    df["data_desligamento"] = pd.to_datetime(df["data_desligamento"], format="%d/%m/%Y", errors="coerce")

    df.to_csv(OUT_DIR / "desligamentos.csv", sep=";", index=False, encoding="utf-8",
              date_format="%Y-%m-%d")
    log("[desligamentos] regravado em utf-8 (original estava em cp1252)")
    return df


# ---------------------------------------------------------------------------
# faixas_salariais.csv -- ja limpo, so copia
# ---------------------------------------------------------------------------
def limpa_faixas():
    df = pd.read_csv(IN_DIR / "faixas_salariais.csv", sep=";", encoding="utf-8")
    df.to_csv(OUT_DIR / "faixas_salariais.csv", sep=";", index=False, encoding="utf-8")
    log("[faixas_salariais] nenhum problema encontrado, copiado como esta")
    return df


if __name__ == "__main__":
    log("=" * 70)
    log("LIMPEZA DE DADOS DE RH")
    log("=" * 70)

    faz_backup()
    log("")

    colaboradores = limpa_colaboradores()
    ids_validos = set(colaboradores["colaborador_id"])
    log("")
    historico = limpa_historico(ids_validos)
    log("")
    pesquisa = limpa_pesquisa_clima()
    log("")
    desligamentos = limpa_desligamentos()
    log("")
    faixas = limpa_faixas()

    log("")
    log("=" * 70)
    log(f"OK. Arquivos limpos gravados em: {OUT_DIR}")
    log("=" * 70)

    with open(OUT_DIR / "relatorio_limpeza.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(relatorio))
