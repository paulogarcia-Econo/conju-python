import io
import unicodedata
import pandas as pd
import requests
from rich.console import Console
from rich.table import Table
from rich import box

console = Console()

URL_CKAN_RTN = (
    "https://www.tesourotransparente.gov.br/ckan/api/3/action/"
    "package_search?q=resultado+do+tesouro+nacional&rows=5"
)

# Expressões ordenadas da mais específica para a mais geral para evitar falsos positivos
RUBRICAS_ALVO = {
    "Transferências por Repartição de Receita (Total)": [
        "transferencias por reparticao de receita",
        "reparticao de receita",
    ],
    "FPE - Fundo de Participação dos Estados": [
        "fundo de participacao dos estados",
        "fpe",
    ],
    "FPM - Fundo de Participação dos Municípios": [
        "fundo de participacao dos municipios",
        "fpm",
    ],
    "IPI - Exportação": [
        "ipi - exportacao",
        "ipi-exportacao",
        "ipi exportacao",
    ],
    "CIDE - Combustíveis": [
        "cide-combustiveis",
        "cide combustiveis",
        "cide",
    ],
    "FUNDEB": [
        "fundeb",
    ],
}


def normalizar_texto(texto: str) -> str:
    texto = str(texto).strip().lower()
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )


def descobrir_recurso_rtn() -> tuple[str, str]:
    """Localiza automaticamente o recurso CSV ou XLSX ativo do RTN na API CKAN."""
    resp = requests.get(URL_CKAN_RTN, timeout=20)
    resp.raise_for_status()
    resultados = resp.json().get("result", {}).get("results", [])

    for pacote in resultados:
        titulo = normalizar_texto(pacote.get("title", ""))
        if "resultado do tesouro nacional" not in titulo:
            continue

        recursos = pacote.get("resources", [])
        csvs = [r for r in recursos if r.get("format", "").upper() == "CSV" and r.get("url")]
        xlsxs = [r for r in recursos if r.get("format", "").upper() in ("XLSX", "XLS") and r.get("url")]

        for lista, fmt in [(csvs, "CSV"), (xlsxs, "XLSX")]:
            for r in lista:
                nome = normalizar_texto(r.get("name", ""))
                if any(p in nome for p in ("serie historica", "anexo", "rtn", "transfer")):
                    return r["url"], fmt

        if csvs:
            return csvs[0]["url"], "CSV"
        if xlsxs:
            return xlsxs[0]["url"], "XLSX"

    raise RuntimeError("Recurso ativo do RTN não encontrado na API do Tesouro Transparente.")


def carregar_dataframe_rtn(url: str, formato: str) -> pd.DataFrame:
    """Baixa o arquivo oficial do RTN e detecta aba/cabeçalho automaticamente."""
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    conteudo = io.BytesIO(resp.content)

    if formato == "CSV":
        for sep in (";", ","):
            for enc in ("utf-8", "latin1"):
                try:
                    df = pd.read_csv(io.BytesIO(resp.content), sep=sep, encoding=enc)
                    if df.shape[1] > 2:
                        return df
                except Exception:
                    continue
        raise ValueError("Formato CSV do RTN não reconhecido.")

    # Para XLSX: procura a aba "1.1" ou a primeira aba que contenha colunas de data e transferências
    xls = pd.ExcelFile(conteudo)
    abas_candidatas = [a for a in xls.sheet_names if "1.1" in str(a) or "receita" in normalizar_texto(a)]
    abas_candidatas += [a for a in xls.sheet_names if a not in abas_candidatas]

    for aba in abas_candidatas:
        preview = pd.read_excel(xls, sheet_name=aba, header=None, nrows=20)
        for idx_linha in range(len(preview)):
            linha_vals = preview.iloc[idx_linha].tolist()
            datas_validas = sum(
                1 for v in linha_vals[1:] if pd.notna(pd.to_datetime(v, errors="coerce"))
            )
            if datas_validas >= 6:
                df = pd.read_excel(xls, sheet_name=aba, header=idx_linha)
                col0_norm = df.iloc[:, 0].astype(str).apply(normalizar_texto)
                if col0_norm.str.contains("reparticao|transferencia|fpe|fpm", na=False).any():
                    console.print(f"[dim]Aba detectada: '{aba}' | Linha de cabeçalho: {idx_linha + 1}[/dim]")
                    return df

    raise ValueError(f"Nenhuma aba válida encontrada no XLSX. Abas disponíveis: {xls.sheet_names}")


def encontrar_linha_rubrica(series_norm: pd.Series, termos: list[str]) -> int | None:
    """Busca primeiro por correspondência exata; depois por prefixo; por fim por substring."""
    for termo in termos:
        exata = series_norm[series_norm == termo]
        if not exata.empty:
            return exata.index[0]

    for termo in termos:
        # Evita linhas de notas de rodapé muito longas
        pref = series_norm[series_norm.str.startswith(termo, na=False) & (series_norm.str.len() < 80)]
        if not pref.empty:
            return pref.index[0]

    for termo in termos:
        sub = series_norm[series_norm.str.contains(termo, na=False) & (series_norm.str.len() < 80)]
        if not sub.empty:
            return sub.index[0]

    return None


# ==============================================================================
# 1) OBTENÇÃO DA TABELA ORIGINAL EM FORMATO LONGO (periodo | indicador | valor)
# ==============================================================================
def obter_tabela_base_longa(data_inicio: str = "2024-01-01") -> pd.DataFrame:
    url, formato = descobrir_recurso_rtn()
    console.print(f"[dim]Fonte oficial ({formato}): {url}[/dim]\n")
    df_raw = carregar_dataframe_rtn(url, formato)

    col_rubrica = df_raw.columns[0]
    df_raw = df_raw.dropna(subset=[col_rubrica]).reset_index(drop=True)
    series_norm = df_raw[col_rubrica].apply(normalizar_texto)

    cols_data = []
    for col in df_raw.columns[1:]:
        dt = pd.to_datetime(col, errors="coerce")
        if pd.notna(dt):
            cols_data.append((col, dt))

    registros = []
    for nome_indicador, termos in RUBRICAS_ALVO.items():
        idx = encontrar_linha_rubrica(series_norm, termos)
        if idx is None:
            continue

        linha = df_raw.loc[idx]
        console.print(f"[dim]Rubrica mapeada: '{nome_indicador}' <- '{linha[col_rubrica]}'[/dim]")

        for col, dt in cols_data:
            bruto = linha[col]
            if isinstance(bruto, str):
                bruto = bruto.replace(".", "").replace(",", ".").strip()
            val = pd.to_numeric(bruto, errors="coerce")
            if pd.notna(val):
                registros.append({
                    "data": dt,
                    "periodo": int(dt.strftime("%Y%m%d")),
                    "indicador": nome_indicador,
                    "valor": float(val),
                })

    df_long = pd.DataFrame(registros)
    if df_long.empty:
        raise ValueError("Nenhuma rubrica de Transferências Constitucionais foi extraída do RTN.")

    df_long = df_long[df_long["data"] >= pd.to_datetime(data_inicio)]
    return (
        df_long[["periodo", "indicador", "valor"]]
        .sort_values(["indicador", "periodo"])
        .reset_index(drop=True)
    )


# ==============================================================================
# 2) FUNÇÕES DE ACUMULADO NO ANO, ACUMULADO EM 12 MESES E VARIAÇÃO YoY (FLUXO)
# ==============================================================================
def calcular_acumulado_ano(df_long: pd.DataFrame) -> pd.DataFrame:
    df = df_long.copy()
    df["ano"] = df["periodo"] // 10000
    df["valor"] = df.groupby(["indicador", "ano"])["valor"].cumsum()
    return df[["periodo", "indicador", "valor"]]


def calcular_acumulado_12m(df_long: pd.DataFrame) -> pd.DataFrame:
    df = df_long.copy().sort_values(["indicador", "periodo"])
    df["valor"] = (
        df.groupby("indicador")["valor"]
        .rolling(window=12, min_periods=12)
        .sum()
        .reset_index(level=0, drop=True)
    )
    return df.dropna(subset=["valor"])[["periodo", "indicador", "valor"]].reset_index(drop=True)


def calcular_variacao_yoy(df_intermediaria: pd.DataFrame, nome_col_var: str) -> pd.DataFrame:
    df = df_intermediaria.copy()
    df["periodo_anterior"] = df["periodo"] - 10000

    df_merged = pd.merge(
        df,
        df[["periodo", "indicador", "valor"]],
        left_on=["indicador", "periodo_anterior"],
        right_on=["indicador", "periodo"],
        how="left",
        suffixes=("", "_y"),
    )
    df_merged[nome_col_var] = ((df_merged["valor"] / df_merged["valor_y"]) - 1) * 100
    return (
        df_merged[["periodo", "indicador", "valor", "valor_y", nome_col_var]]
        .dropna()
        .reset_index(drop=True)
    )


# ==============================================================================
# EXIBIÇÃO COM RICH
# ==============================================================================
def exibir_tabela_rich(df: pd.DataFrame, titulo: str, subtitulo: str = ""):
    tabela = Table(
        title=f"[bold white]{titulo}[/bold white]\n[dim]{subtitulo}[/dim]",
        box=box.ROUNDED,
        header_style="bold bright_blue",
        show_lines=True,
    )
    for col in df.columns:
        tabela.add_column(str(col), justify="left" if col == "indicador" else "right")

    for _, row in df.iterrows():
        linha_fmt = []
        for col in df.columns:
            v = row[col]
            if isinstance(v, float):
                linha_fmt.append(f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
            else:
                linha_fmt.append(str(v))
        tabela.add_row(*linha_fmt)

    console.print(tabela)
    console.print()


# ==============================================================================
# EXECUÇÃO COMPLETA (PASSOS 1 A 4)
# ==============================================================================
if __name__ == "__main__":
    # Passo 1: Tabela Base (Formato Longo — dados reais do RTN/STN)
    tabela_base = obter_tabela_base_longa(data_inicio="2024-01-01")
    exibir_tabela_rich(
        tabela_base.tail(9),
        "TABELA BASE (Últimas Observações - Formato Longo)",
        "Fonte: Secretaria do Tesouro Nacional / RTN (API Tesouro Transparente) | R$ Milhões",
    )

    # Passo 3: 4 Tabelas Intermediárias
    tab_interm_1 = calcular_acumulado_ano(tabela_base)
    exibir_tabela_rich(
        tab_interm_1.tail(6),
        "TABELA INTERMEDIÁRIA 1 — Acumulado no Ano (R$ Milhões)",
        "Soma acumulada dentro do exercício até o período de referência",
    )

    tab_interm_2 = calcular_acumulado_12m(tabela_base)
    exibir_tabela_rich(
        tab_interm_2.tail(6),
        "TABELA INTERMEDIÁRIA 2 — Acumulado em 12 Meses (R$ Milhões)",
        "Soma móvel dos 12 meses encerrados no período",
    )

    tab_interm_3 = calcular_variacao_yoy(tab_interm_1, "Var. Acum. Ano (%)")
    exibir_tabela_rich(
        tab_interm_3.tail(6),
        "TABELA INTERMEDIÁRIA 3 — Variação % do Acumulado no Ano (YoY)",
        "Self-merge via periodo_anterior (ano - 1) sobre a Tabela Intermediária 1",
    )

    tab_interm_4 = calcular_variacao_yoy(tab_interm_2, "Var. 12 Meses (%)")
    exibir_tabela_rich(
        tab_interm_4.tail(6),
        "TABELA INTERMEDIÁRIA 4 — Variação % do Acumulado em 12 Meses (YoY)",
        "Self-merge via periodo_anterior (ano - 1) sobre a Tabela Intermediária 2",
    )

    # Passo 4: Junção Final (Long-to-Wide das 3 últimas observações + Acumulados/Variações)
    ultimos_3_periodos = sorted(tabela_base["periodo"].unique())[-3:]
    ultimo_periodo = ultimos_3_periodos[-1]

    base_wide_3m = (
        tabela_base[tabela_base["periodo"].isin(ultimos_3_periodos)]
        .pivot(index="indicador", columns="periodo", values="valor")
        .reset_index()
    )
    base_wide_3m.columns = ["indicador"] + [str(p) for p in ultimos_3_periodos]

    ac_ano_ult = tab_interm_1[tab_interm_1["periodo"] == ultimo_periodo][["indicador", "valor"]].rename(
        columns={"valor": f"Ac. no ano ({ultimo_periodo})"}
    )
    ac_12m_ult = tab_interm_2[tab_interm_2["periodo"] == ultimo_periodo][["indicador", "valor"]].rename(
        columns={"valor": f"Ac. 12m ({ultimo_periodo})"}
    )
    var_ano_ult = tab_interm_3[tab_interm_3["periodo"] == ultimo_periodo][["indicador", "Var. Acum. Ano (%)"]]
    var_12m_ult = tab_interm_4[tab_interm_4["periodo"] == ultimo_periodo][["indicador", "Var. 12 Meses (%)"]]

    tabela_final = (
        base_wide_3m
        .merge(ac_ano_ult, on="indicador", how="left")
        .merge(ac_12m_ult, on="indicador", how="left")
        .merge(var_ano_ult, on="indicador", how="left")
        .merge(var_12m_ult, on="indicador", how="left")
    )

    exibir_tabela_rich(
        tabela_final,
        "TABELA FINAL — POLÍTICA FISCAL: TRANSFERÊNCIAS CONSTITUCIONAIS",
        f"Fonte: RTN/STN (Tesouro Transparente) | 3 últimos meses + acumulados até {ultimo_periodo}",
    )

    arquivo_saida = "transferencias_constitucionais_rtn.xlsx"
    with pd.ExcelWriter(arquivo_saida, engine="openpyxl") as writer:
        tabela_base.to_excel(writer, sheet_name="0_Tabela_Base_Longa", index=False)
        tab_interm_1.to_excel(writer, sheet_name="1_Interm_Acum_Ano", index=False)
        tab_interm_2.to_excel(writer, sheet_name="2_Interm_Acum_12m", index=False)
        tab_interm_3.to_excel(writer, sheet_name="3_Interm_Var_Ano", index=False)
        tab_interm_4.to_excel(writer, sheet_name="4_Interm_Var_12m", index=False)
        tabela_final.to_excel(writer, sheet_name="5_Tabela_Final_Boletim", index=False)

    console.print(f"[bold green]✓ Arquivo '{arquivo_saida}' gerado com sucesso a partir do RTN/STN![/bold green]")
