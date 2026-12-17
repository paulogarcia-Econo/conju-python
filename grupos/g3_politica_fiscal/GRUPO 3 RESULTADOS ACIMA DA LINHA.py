# **Tarefa (R.) — Resultado acima da linha**
# Fonte certa: XLSX do Resultado do Tesouro Nacional (STN), aba mensal 1.1, descoberto
# via CKAN do Tesouro Transparente; 12 rubricas da receita à despesa do Governo Central.
# **Ajuste**: o loader reproduz o recorte em `tesouro_rtn()` (cache `resultadoacima.csv`);
# convenção STN mantida (positivo = superávit). Tabela "Resultado fiscal acima da linha".

import io
import os
import re
import tempfile
import urllib3
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import pandas as pd
import numpy as np
from tabulate import tabulate

# Desativa aviso do urllib3 quando verify=False é usado atrás de proxy corporativo
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

TIMEOUT_SEGUNDOS = 60
TIMEOUT_DOWNLOAD_XLSX = 90

# Cache local temporário para evitar baixar o Excel toda vez durante os testes
CAMINHO_CACHE_RTN = os.path.join(tempfile.gettempdir(), "cache_rtn_stn.xlsx")

# URL pública e estável da API CKAN do Tesouro Transparente para o RTN
URL_API_RTN_STN = (
    "https://www.tesourotransparente.gov.br/ckan/api/3/action/"
    "package_show?id=resultado-do-tesouro-nacional"
)

# ==============================================================================
# 0) ESTRUTURA OFICIAL — APENAS RESULTADO ACIMA DA LINHA (STN / RTN)
# ==============================================================================
ESTRUTURA_TABELA_X1 = [
    ('I_RECEITA_TOTAL',      'I RECEITA TOTAL',                         'titulo'),
    ('REC_TESOURO',          '  Receita do Tesouro',                    'item'),
    ('REC_PREVIDENCIA',      '  Receita Previdência Social',            'item'),
    ('REC_BCB',              '  Receitas do Banco Central',             'item'),
    ('II_TRANSFERENCIAS',    'II Transferência a Estados e Municípios', 'subtitulo'),
    ('III_RECEITA_LIQUIDA',  'III Receita Líquida Total (I-II)',        'titulo'),
    ('IV_DESPESA_TOTAL',     'IV DESPESA TOTAL',                        'titulo'),
    ('DESP_PESSOAL',         '  Pessoal e Encargos Sociais',            'item'),
    ('DESP_PREVIDENCIA',     '  Benefícios Previdenciários',            'item'),
    ('DESP_CUSTEIO_CAPITAL', '  Custeio e Capital',                     'item'),
    ('DESP_TRANSF_BCB',      '  Transferência do Tesouro ao BCB',       'item'),
    ('DESP_BCB',             '  Despesas do Banco Central',             'item'),
    ('V_RES_PRIM_ACIMA',     'V RES. PRIM. GOV. CENTRAL (III-IV)*',     'destaque'),
    ('VI_TESOURO',           '  VI Tesouro Nacional',                   'item'),
    ('VII_PREVIDENCIA',      '  VII Previdência Social (RGPS)',         'item'),
    ('VIII_BCB',             '  VIII Banco Central',                    'item'),
    ('RES_PRIM_PIB',         'RES. PRIMÁRIO (% PIB) - Acima da Linha',  'pct_pib'),
]


# ==============================================================================
# 1) SESSÃO HTTP COM RETRY AUTOMÁTICO (REQUESTS)
# ==============================================================================
def _criar_sessao_http():
    """Cria sessão requests com retry automático para erros 500/502/503/504."""
    sessao = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=2,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    adapter = HTTPAdapter(max_retries=retry)
    sessao.mount("https://", adapter)
    sessao.mount("http://", adapter)
    sessao.headers.update({"User-Agent": "Mozilla/5.0"})
    sessao.verify = False  # Contorna erro de certificado autoassinado em proxy corporativo
    return sessao


def _baixar_excel_rtn_stn(usar_cache=True):
    """Baixa o RTN da API CKAN da STN ou reutiliza o cache local se disponível."""
    if usar_cache and os.path.exists(CAMINHO_CACHE_RTN):
        print(f"[OK] Usando RTN em cache local: {CAMINHO_CACHE_RTN}")
        with open(CAMINHO_CACHE_RTN, "rb") as f:
            return io.BytesIO(f.read())

    sessao = _criar_sessao_http()

    resp = sessao.get(URL_API_RTN_STN, timeout=TIMEOUT_SEGUNDOS)
    resp.raise_for_status()
    payload = resp.json()

    if not payload.get("success"):
        raise RuntimeError("A API do Tesouro Transparente retornou success=False.")

    recursos = payload["result"].get("resources", [])
    candidatos = [
        r for r in recursos
        if r.get("format", "").upper() in ("XLSX", "XLS") and r.get("url")
    ]
    if not candidatos:
        raise FileNotFoundError("Nenhum recurso XLSX encontrado no pacote do RTN.")

    recurso_alvo = next(
        (r for r in candidatos if re.search(r"s[eé]rie|rtn|anexo", r.get("name", ""), re.I)),
        candidatos[0]
    )
    url_xlsx = recurso_alvo["url"]
    print(f"[OK] Baixando RTN oficial da STN: {recurso_alvo.get('name')} (timeout={TIMEOUT_DOWNLOAD_XLSX}s)")

    resp_xlsx = sessao.get(url_xlsx, timeout=TIMEOUT_DOWNLOAD_XLSX)
    resp_xlsx.raise_for_status()
    conteudo = resp_xlsx.content

    with open(CAMINHO_CACHE_RTN, "wb") as f:
        f.write(conteudo)

    return io.BytesIO(conteudo)


def _baixar_pib_mensal_bcb(start="2024-01-01"):
    """
    Busca o PIB acumulado em 12 meses (SGS 4382) diretamente da API do BCB.
    Observação: cada ponto mensal da série 4382 já representa o PIB acumulado em 12 meses (R$ milhões).
    """
    sessao = _criar_sessao_http()
    data_ini = pd.to_datetime(start).strftime("%d/%m/%Y")
    url_sgs = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.4382/dados?formato=json&dataInicial={data_ini}"
    resp = sessao.get(url_sgs, timeout=TIMEOUT_SEGUNDOS)
    resp.raise_for_status()
    dados = resp.json()

    df = pd.DataFrame(dados)
    df["periodo"] = pd.to_datetime(df["data"], format="%d/%m/%Y").dt.to_period("M").dt.to_timestamp()
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df["indicador"] = "PIB_MENSAL"
    return df[["periodo", "indicador", "valor"]].dropna(subset=["valor"])


def _extrair_df_rtn(buffer_excel, start):
    excel = pd.ExcelFile(buffer_excel)
    aba_alvo = next((s for s in excel.sheet_names if "1.1" in s), excel.sheet_names[1])
    print(f"-> Lendo aba '{aba_alvo}' da planilha oficial do RTN...")
    raw = pd.read_excel(excel, sheet_name=aba_alvo, header=None)

    linha_datas = next(
        idx for idx, row in raw.iterrows()
        if sum(
            isinstance(v, (pd.Timestamp, np.datetime64))
            or bool(re.search(r"(199\d|20[0-2]\d)", str(v)))
            for v in row.values[1:]
        ) >= 12
    )
    datas = pd.to_datetime(raw.iloc[linha_datas, 1:], errors="coerce")
    cols_validas = datas.notna()
    datas = datas[cols_validas]

    padroes_rtn = {
        "I_RECEITA_TOTAL":      r"(^|\s)1\.?\s*RECEITA\s+TOTAL",
        "REC_TESOURO":          r"1\.1\.?\s*Receita\s+(Administrada|do\s+Tesouro)",
        "REC_PREVIDENCIA":      r"1\.2\.?\s*(Arrecada[çc][ãa]o\s+L[íi]quida.*RGPS|Receita\s+Previd)",
        "REC_BCB":              r"1\.[34]\.?\s*Receitas.*Banco\s+Central",
        "II_TRANSFERENCIAS":    r"(^|\s)2\.?\s*Transfer[êe]ncias\s+por\s+Reparti[çc][ãa]o",
        "III_RECEITA_LIQUIDA":  r"(^|\s)3\.?\s*RECEITA\s+L[ÍI]QUIDA",
        "IV_DESPESA_TOTAL":     r"(^|\s)4\.?\s*DESPESA\s+TOTAL",
        "DESP_PESSOAL":         r"4\.2\.?\s*Pessoal\s+e\s+Encargos",
        "DESP_PREVIDENCIA":     r"4\.1\.?\s*Benef[íi]cios\s+Previdenci[áa]rios",
        "DESP_CUSTEIO_CAPITAL": r"4\.3\.?\s*(Outras\s+Despesas\s+Correntes\s+e\s+de\s+Capital|Custeio\s+e\s+Capital)",
        "DESP_TRANSF_BCB":      r"Transfer[êe]ncia.*Banco\s+Central",
        "DESP_BCB":             r"Despesas\s+do\s+Banco\s+Central",
        "V_RES_PRIM_ACIMA":     r"RESULTADO\s+PRIM[ÁA]RIO\s+DO\s+GOVERNO\s+CENTRAL",
        "VI_TESOURO":           r"5\.1\.?\s*Tesouro\s+Nacional",
        "VII_PREVIDENCIA":      r"5\.2\.?\s*Previd[êe]ncia\s+Social",
        "VIII_BCB":             r"5\.3\.?\s*Banco\s+Central",
    }
    registros = []
    for idx in range(linha_datas + 1, len(raw)):
        discriminacao = re.sub(r"\s+", " ", str(raw.iloc[idx, 0])).strip()
        for chave, regex in padroes_rtn.items():
            if re.search(regex, discriminacao, flags=re.IGNORECASE):
                vals = pd.to_numeric(raw.iloc[idx, 1:][cols_validas], errors="coerce")
                for dt, val in zip(datas, vals):
                    if pd.notna(val):
                        registros.append({
                            "periodo": dt.to_period("M").to_timestamp(),
                            "indicador": chave,
                            "valor": float(val)
                        })
                break

    if not registros:
        raise ValueError(
            f"Nenhum indicador encontrado na aba '{aba_alvo}'. Abas disponíveis: {excel.sheet_names}"
        )

    df_rtn = pd.DataFrame(registros).drop_duplicates(subset=["periodo", "indicador"])
    df_rtn = df_rtn[df_rtn["periodo"] >= pd.to_datetime(start)]

    # Garante leitura oficial de V_RES_PRIM_ACIMA; só calcula III-IV se a linha 5 não existir
    if "V_RES_PRIM_ACIMA" not in df_rtn["indicador"].values:
        piv = df_rtn.pivot(index="periodo", columns="indicador", values="valor")
        if {"III_RECEITA_LIQUIDA", "IV_DESPESA_TOTAL"}.issubset(piv.columns):
            res = (piv["III_RECEITA_LIQUIDA"] - piv["IV_DESPESA_TOTAL"]).dropna().reset_index()
            res.columns = ["periodo", "valor"]
            res["indicador"] = "V_RES_PRIM_ACIMA"
            df_rtn = pd.concat([df_rtn, res[["periodo", "indicador", "valor"]]], ignore_index=True)

    return df_rtn


def _finalizar_calculos_base(df_base):
    df_base = df_base.copy()
    df_base["periodo"] = pd.to_datetime(df_base["periodo"])
    piv = df_base.pivot(index="periodo", columns="indicador", values="valor")

    if {"PIB_MENSAL", "V_RES_PRIM_ACIMA"}.issubset(piv.columns):
        # SGS 4382 já está acumulado em 12 meses: divisão direta pelo PIB do próprio mês
        s_pp = ((piv["V_RES_PRIM_ACIMA"] / piv["PIB_MENSAL"]) * 100).dropna().reset_index()
        s_pp.columns = ["periodo", "valor"]
        s_pp["indicador"] = "RES_PRIM_PIB"
        df_base = pd.concat([df_base, s_pp], ignore_index=True)

    df_base["periodo"] = pd.to_datetime(df_base["periodo"])
    df_base = df_base.sort_values(["indicador", "periodo"]).reset_index(drop=True)
    df_base["periodo_str"] = df_base["periodo"].dt.strftime("%Y%m%d")
    return df_base[["periodo", "periodo_str", "indicador", "valor"]]


def obter_tabela_base_completa(start="2024-01-01", usar_cache=True):
    print(f"-> Consultando API CKAN da STN (timeout={TIMEOUT_SEGUNDOS}s)...")
    buffer_rtn = _baixar_excel_rtn_stn(usar_cache=usar_cache)
    df_rtn = _extrair_df_rtn(buffer_rtn, start)

    print(f"-> Buscando SGS/BCB PIB_MENSAL (4382) (timeout={TIMEOUT_SEGUNDOS}s)...")
    df_pib_long = _baixar_pib_mensal_bcb(start=start)

    df_base = pd.concat([df_rtn, df_pib_long], ignore_index=True)
    fonte_usada = "Dados Reais (API CKAN STN/RTN + PIB 12m SGS 4382)"
    return _finalizar_calculos_base(df_base), fonte_usada


# ==============================================================================
# 2) TABELAS INTERMEDIÁRIAS 1, 2, 3 E 4 (CORREÇÃO DO % PIB)
# ==============================================================================
def gerar_tabelas_intermediarias(df_base):
    piv = df_base.pivot(index="periodo", columns="indicador", values="valor").sort_index()
    anos = piv.index.year

    ytd_wide = piv.groupby(anos).cumsum()
    ltm_wide = piv.rolling(window=12, min_periods=12).sum()

    if {"PIB_MENSAL", "V_RES_PRIM_ACIMA"}.issubset(piv.columns):
        # CORREÇÃO: SGS 4382 já vem acumulado em 12 meses!
        # Portanto NÃO se soma PIB_MENSAL (nem cumsum nem rolling).
        ytd_wide["RES_PRIM_PIB"] = (ytd_wide["V_RES_PRIM_ACIMA"] / piv["PIB_MENSAL"]) * 100
        ltm_wide["RES_PRIM_PIB"] = (ltm_wide["V_RES_PRIM_ACIMA"] / piv["PIB_MENSAL"]) * 100

    def _to_long(df_w):
        dl = df_w.reset_index().melt(id_vars="periodo", var_name="indicador", value_name="valor").dropna(subset=["valor"])
        dl["periodo"] = pd.to_datetime(dl["periodo"])
        dl["periodo_str"] = dl["periodo"].dt.strftime("%Y%m%d")
        return dl[["periodo", "periodo_str", "indicador", "valor"]]

    tab_1 = _to_long(ytd_wide)
    tab_2 = _to_long(ltm_wide)

    def _var_ano_anterior(df_interm):
        df = df_interm.copy()
        df["periodo_anterior"] = df["periodo"] - pd.DateOffset(years=1)
        ref = df[["periodo", "indicador", "valor"]].rename(columns={"periodo": "periodo_anterior", "valor": "valor_y"})
        m = pd.merge(df, ref, on=["indicador", "periodo_anterior"], how="inner")
        saldos = {"V_RES_PRIM_ACIMA", "VI_TESOURO", "VII_PREVIDENCIA", "VIII_BCB", "RES_PRIM_PIB"}
        m["valor"] = np.where(
            m["indicador"].isin(saldos),
            m["valor"] - m["valor_y"],
            ((m["valor"] / m["valor_y"]) - 1) * 100
        )
        return m[["periodo", "periodo_str", "indicador", "valor"]]

    return tab_1, tab_2, _var_ano_anterior(tab_1), _var_ano_anterior(tab_2)


# ==============================================================================
# 3) JUNÇÃO FINAL NO FORMATO DA TABELA X.1
# ==============================================================================
def montar_tabela_boletim_x1(df_base, tab_1, tab_2, n_meses_atuais=4):
    datas_disp = sorted(df_base[df_base["indicador"] == "V_RES_PRIM_ACIMA"]["periodo"].unique())
    ult_data = pd.Timestamp(datas_disp[-1])
    ano_atual = ult_data.year
    ano_ant = ano_atual - 1
    mes_ref = ult_data.month
    data_equiv_ant = ult_data - pd.DateOffset(years=1)

    meses_pt = {
        1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
        7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez"
    }

    ultimas_datas_atual = [pd.Timestamp(d) for d in datas_disp[-n_meses_atuais:]]
    piv_base = df_base.pivot(index="indicador", columns="periodo", values="valor")
    piv_ytd = tab_1.pivot(index="indicador", columns="periodo", values="valor")
    piv_ltm = tab_2.pivot(index="indicador", columns="periodo", values="valor")

    colunas_ordenadas = []
    dados_cols = {}

    col_ant_mes = f"{meses_pt[mes_ref]}/{ano_ant}"
    col_ant_ano = f"No ano ({ano_ant})*"
    dados_cols[col_ant_mes] = piv_base[data_equiv_ant] if data_equiv_ant in piv_base.columns else pd.Series(dtype=float)
    dados_cols[col_ant_ano] = piv_ytd[data_equiv_ant] if data_equiv_ant in piv_ytd.columns else pd.Series(dtype=float)
    colunas_ordenadas.extend([col_ant_mes, col_ant_ano])

    for dt in ultimas_datas_atual:
        nome_c = f"{meses_pt[dt.month]}/{dt.year}"
        dados_cols[nome_c] = piv_base[dt]
        colunas_ordenadas.append(nome_c)

    col_atual_ano = f"No ano ({ano_atual})"
    col_12m = f"12 meses ({meses_pt[mes_ref]}/{str(ano_atual)[2:]})"
    dados_cols[col_atual_ano] = piv_ytd[ult_data]
    dados_cols[col_12m] = piv_ltm[ult_data]
    colunas_ordenadas.extend([col_atual_ano, col_12m])

    df_final = pd.DataFrame(dados_cols)[colunas_ordenadas]
    chaves_ordenadas = [item[0] for item in ESTRUTURA_TABELA_X1 if item[0] in df_final.index]
    return df_final.reindex(chaves_ordenadas), ano_ant, ano_atual


# ==============================================================================
# 4) RENDERIZAÇÃO COM TABULATE
# ==============================================================================
def exibir_tabela_x1_tabulate(df_final, ano_ant, ano_atual, fonte_usada):
    meta_map = {chave: (rotulo, estilo) for chave, rotulo, estilo in ESTRUTURA_TABELA_X1}
    linhas = []

    for chave, row in df_final.iterrows():
        rotulo, nivel = meta_map.get(chave, (chave, "item"))
        casas = 2 if nivel == "pct_pib" else 1
        valores_fmt = []
        for val in row.values:
            if pd.isna(val):
                valores_fmt.append("—")
            else:
                num_str = f"{val:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
                valores_fmt.append(num_str)
        linhas.append([rotulo] + valores_fmt)

    print(f"\nTabela X.1 - Resultado Primário do Governo Central — Acima da Linha (R$ milhões)")
    print(f"Comparativo {ano_ant} vs. {ano_atual} | Fonte: {fonte_usada}\n")
    print(tabulate(
        linhas,
        headers=["Discriminação"] + list(df_final.columns),
        tablefmt="github",
        stralign="left",
        numalign="right"
    ))
    print(
        "\n* Acumulado no ano até o mês de referência equivalente. "
        "Na metodologia acima da linha (STN), valores positivos indicam superávit e negativos indicam déficit.\n"
    )


if __name__ == "__main__":
    print("=" * 72)
    print("BOLETIM DE CONJUNTURA — POLÍTICA FISCAL (ACIMA DA LINHA / STN)")
    print("=" * 72)

    tabela_base, fonte = obter_tabela_base_completa(start="2024-01-01", usar_cache=True)
    tab_1, tab_2, tab_3, tab_4 = gerar_tabelas_intermediarias(tabela_base)
    tabela_x1, ano_ant, ano_atual = montar_tabela_boletim_x1(tabela_base, tab_1, tab_2, n_meses_atuais=4)
    exibir_tabela_x1_tabulate(tabela_x1, ano_ant, ano_atual, fonte)
