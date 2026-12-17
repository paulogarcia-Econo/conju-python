# -*- coding: utf-8 -*-
"""
PIB trimestral por setor e componentes da demanda (SIDRA/IBGE 1846, v585).

Módulo de coleta, cache em CSV (`pib_setores_demanda.csv`) e geração de tabelas
estruturadas em DataFrame (sem interação via terminal e sem códigos ANSI).
"""

from itertools import combinations
from pathlib import Path
import numpy as np
import pandas as pd
import sidrapy

TABELA_SIDRA = '1846'
NIVEL_TERRITORIAL = '1'
CODIGO_TERRITORIAL = 'all'
VARIAVEL_SIDRA = '585'
CLASSIFICACAO_SETORES = {'11255': 'all'}
PERIODO_PADRAO = 'all'

ARQUIVO_CACHE_PADRAO = Path('pib_setores_demanda.csv')
ARQUIVO_SAIDA_PADRAO = Path('pib_tabela_larga.csv')

AREAS_PRINCIPAIS = (
    'Agropecuária - total',
    'Indústria - total',
    'Serviços - total',
    'Valor adicionado a preços básicos',
    'PIB a preços de mercado',
)

_CACHE_MEMORIA = {}


def _garantir_colunas_base(df):
    """Normaliza tipos e garante colunas auxiliares para ordenação cronológica."""
    df_norm = df.copy()
    df_norm['Trimestre_Codigo'] = df_norm['Trimestre_Codigo'].astype(str)
    df_norm['Ano'] = df_norm['Ano'].astype(str)
    df_norm['Trim_Num'] = df_norm['Trim_Num'].astype(str)
    df_norm['Valor'] = pd.to_numeric(df_norm['Valor'], errors='coerce')
    df_norm = df_norm.dropna(subset=['Setor', 'Trimestre', 'Valor', 'Ano', 'Trim_Num']).copy()
    df_norm['Valor'] = df_norm['Valor'].astype(int)
    df_norm = df_norm.sort_values('Trimestre_Codigo', kind='stable').reset_index(drop=True)
    return df_norm


def carregar_dados_pib(
    periodo=PERIODO_PADRAO,
    caminho_cache=ARQUIVO_CACHE_PADRAO,
    forcar_atualizacao=False,
):
    """
    Carrega os dados do PIB (SIDRA 1846, v585) usando cache em disco e memória.

    Se `caminho_cache` existir e `forcar_atualizacao` for False, lê diretamente
    do CSV `pib_setores_demanda.csv` sem consultar a API do IBGE.
    """
    caminho_cache = Path(caminho_cache)
    chave_cache = (str(caminho_cache.resolve()), periodo)

    if not forcar_atualizacao and chave_cache in _CACHE_MEMORIA:
        return _CACHE_MEMORIA[chave_cache].copy()

    if not forcar_atualizacao and periodo == PERIODO_PADRAO and caminho_cache.exists():
        df_cache = pd.read_csv(
            caminho_cache,
            dtype={'Ano': str, 'Trim_Num': str, 'Trimestre_Codigo': str},
        )
        df_limpo = _garantir_colunas_base(df_cache)
        _CACHE_MEMORIA[chave_cache] = df_limpo
        return df_limpo.copy()

    dados = sidrapy.get_table(
        table_code=TABELA_SIDRA,
        territorial_level=NIVEL_TERRITORIAL,
        ibge_territorial_code=CODIGO_TERRITORIAL,
        variable=VARIAVEL_SIDRA,
        period=periodo,
        classifications=CLASSIFICACAO_SETORES,
    )

    if dados.empty or len(dados) < 2:
        raise ValueError(f"A consulta ao SIDRA não retornou dados para o período '{periodo}'.")

    dados.columns = dados.iloc[0]
    dados = dados.iloc[1:].reset_index(drop=True)

    df = dados.rename(columns={
        'Setores e subsetores': 'Setor',
        'Trimestre (Código)': 'Trimestre_Codigo',
    })[['Setor', 'Trimestre', 'Trimestre_Codigo', 'Valor']].copy()

    df['Valor'] = pd.to_numeric(df['Valor'], errors='coerce')
    df_limpo = df.dropna(subset=['Trimestre', 'Valor']).copy()
    df_limpo['Valor'] = df_limpo['Valor'].astype(int)

    df_limpo['Ano'] = df_limpo['Trimestre'].str.extract(r'(\d{4})')
    df_limpo['Trim_Num'] = df_limpo['Trimestre'].str.extract(r'(\d)º')
    df_limpo = _garantir_colunas_base(df_limpo)

    if periodo == PERIODO_PADRAO:
        caminho_cache.parent.mkdir(parents=True, exist_ok=True)
        df_limpo.to_csv(caminho_cache, index=False, encoding='utf-8-sig')

    _CACHE_MEMORIA[chave_cache] = df_limpo
    return df_limpo.copy()


def gerar_tabela_larga(
    df=None,
    n_trimestres=4,
    periodo=PERIODO_PADRAO,
    caminho_cache=ARQUIVO_CACHE_PADRAO,
):
    """
    Gera a tabela própria em formato largo contendo os `n_trimestres` mais
    recentes (ex.: T4/2025 a T3/2026) seguidos das colunas de acumulados:
    - Acumulado 4T (soma dos últimos 4 trimestres)
    - Acumulado no ano mais recente (ex.: Acumulado 2026)
    - Acumulado no ano anterior completo, quando disponível (ex.: Acumulado 2025)
    """
    df_limpo = (
        carregar_dados_pib(periodo=periodo, caminho_cache=caminho_cache)
        if df is None
        else _garantir_colunas_base(df)
    )

    df_limpo['Trim_Label'] = 'T' + df_limpo['Trim_Num'] + '/' + df_limpo['Ano']

    ordem_trimestres = (
        df_limpo[['Trimestre_Codigo', 'Trim_Label', 'Ano', 'Trim_Num']]
        .drop_duplicates()
        .sort_values('Trimestre_Codigo', kind='stable')
        .reset_index(drop=True)
    )

    if ordem_trimestres.empty:
        raise ValueError("Não há trimestres válidos para montar a tabela larga.")

    ultimos_trims = ordem_trimestres['Trim_Label'].tail(n_trimestres).tolist()
    ultimos_4t = ordem_trimestres['Trim_Label'].tail(4).tolist()

    ano_mais_recente = ordem_trimestres['Ano'].iloc[-1]
    trims_ano_recente = ordem_trimestres.loc[
        ordem_trimestres['Ano'] == ano_mais_recente, 'Trim_Label'
    ].tolist()

    ano_anterior = str(int(ano_mais_recente) - 1)
    trims_ano_anterior = ordem_trimestres.loc[
        ordem_trimestres['Ano'] == ano_anterior, 'Trim_Label'
    ].tolist()

    tabela_completa = df_limpo.pivot_table(
        index='Setor',
        columns='Trim_Label',
        values='Valor',
        aggfunc='sum',
        sort=False,
    )

    tabela_larga = tabela_completa[ultimos_trims].copy()
    tabela_larga.columns.name = None

    if len(ultimos_4t) == 4:
        tabela_larga['Acumulado 4T'] = tabela_completa[ultimos_4t].sum(axis=1)

    tabela_larga[f'Acumulado {ano_mais_recente}'] = tabela_completa[trims_ano_recente].sum(axis=1)

    if len(trims_ano_anterior) == 4:
        tabela_larga[f'Acumulado {ano_anterior}'] = tabela_completa[trims_ano_anterior].sum(axis=1)

    return tabela_larga.reset_index()


def tabela_pib(df=None, periodo=PERIODO_PADRAO, caminho_cache=ARQUIVO_CACHE_PADRAO):
    """Retorna DataFrame largo com todos os trimestres disponíveis (T{n}/{ano})."""
    df_limpo = (
        carregar_dados_pib(periodo=periodo, caminho_cache=caminho_cache)
        if df is None
        else _garantir_colunas_base(df)
    )

    df_limpo['Trim_Label'] = 'T' + df_limpo['Trim_Num'] + '/' + df_limpo['Ano']
    colunas_ordenadas = (
        df_limpo[['Trimestre_Codigo', 'Trim_Label']]
        .drop_duplicates()
        .sort_values('Trimestre_Codigo', kind='stable')['Trim_Label']
        .tolist()
    )

    tabela_trimestral = df_limpo.pivot_table(
        index='Setor',
        columns='Trim_Label',
        values='Valor',
        aggfunc='sum',
        sort=False,
    )[colunas_ordenadas]
    tabela_trimestral.columns.name = None
    return tabela_trimestral.reset_index()


def soma_ano(df=None, periodo=PERIODO_PADRAO, caminho_cache=ARQUIVO_CACHE_PADRAO):
    """Retorna DataFrame com a soma anual do PIB por setor."""
    df_limpo = (
        carregar_dados_pib(periodo=periodo, caminho_cache=caminho_cache)
        if df is None
        else _garantir_colunas_base(df)
    )

    df_limpo['Ano_Int'] = df_limpo['Ano'].astype(int)
    anos_ordenados = sorted(df_limpo['Ano_Int'].unique())

    tabela_ano = df_limpo.pivot_table(
        index='Setor',
        columns='Ano_Int',
        values='Valor',
        aggfunc='sum',
        sort=False,
    )[anos_ordenados]
    tabela_ano.columns = [str(ano) for ano in tabela_ano.columns]
    tabela_ano.columns.name = None
    return tabela_ano.reset_index()


def soma_4t(df=None, periodo=PERIODO_PADRAO, caminho_cache=ARQUIVO_CACHE_PADRAO):
    """Retorna DataFrame com somas móveis de 4 trimestres completos (T3+T4+T1+T2)."""
    df_limpo = (
        carregar_dados_pib(periodo=periodo, caminho_cache=caminho_cache)
        if df is None
        else _garantir_colunas_base(df)
    )

    ano_int = df_limpo['Ano'].astype(int)
    trim_int = df_limpo['Trim_Num'].astype(int)

    df_limpo['Ano_Inicio'] = ano_int - trim_int.isin([1, 2]).astype(int)
    df_limpo['Soma_4T'] = (
        df_limpo['Ano_Inicio'].astype(str) + '/' + (df_limpo['Ano_Inicio'] + 1).astype(str)
    )

    contagem = df_limpo.groupby('Soma_4T')['Trimestre'].nunique()
    periodos_completos = contagem[contagem == 4].index
    df_4t = df_limpo[df_limpo['Soma_4T'].isin(periodos_completos)].copy()

    if df_4t.empty:
        raise ValueError("Não há períodos completos de 4 trimestres (T3+T4+T1+T2) nos dados.")

    ordem_colunas = (
        df_4t[['Ano_Inicio', 'Soma_4T']]
        .drop_duplicates()
        .sort_values('Ano_Inicio')['Soma_4T']
        .tolist()
    )

    tabela_4t = df_4t.pivot_table(
        index='Setor',
        columns='Soma_4T',
        values='Valor',
        aggfunc='sum',
        sort=False,
    )[ordem_colunas]
    tabela_4t.columns.name = None
    return tabela_4t.reset_index()


def diferenca_semestres(df=None, periodo=PERIODO_PADRAO, caminho_cache=ARQUIVO_CACHE_PADRAO):
    """Retorna DataFrame comparando o 1º semestre mais recente com anos anteriores."""
    df_limpo = (
        carregar_dados_pib(periodo=periodo, caminho_cache=caminho_cache)
        if df is None
        else _garantir_colunas_base(df)
    )

    df_1sem = df_limpo[df_limpo['Trim_Num'].isin(['1', '2'])].copy()
    contagem_1sem = df_1sem.groupby('Ano')['Trim_Num'].nunique()
    anos_completos = sorted(contagem_1sem[contagem_1sem == 2].index)

    if len(anos_completos) < 2:
        raise ValueError("É necessário pelo menos 2 anos com 1º semestre completo (T1 e T2).")

    df_1sem_completo = df_1sem[df_1sem['Ano'].isin(anos_completos)].copy()
    tabela_semestral = df_1sem_completo.pivot_table(
        index='Setor',
        columns='Ano',
        values='Valor',
        aggfunc='sum',
        sort=False,
    )[anos_completos]

    ano_ref = anos_completos[-1]
    ano_curto = ano_ref[-2:]
    anos_anteriores = [col for col in tabela_semestral.columns if col != ano_ref]

    tabela_dif = tabela_semestral[anos_anteriores].apply(
        lambda col: tabela_semestral[ano_ref] - col
    )
    tabela_dif.columns = [f"{ano_curto}-{ano}" for ano in anos_anteriores]
    tabela_dif[f"{ano_ref}(1ºS)"] = tabela_semestral[ano_ref]
    tabela_dif.columns.name = None
    return tabela_dif.reset_index()


def comparar_trimestres(
    df=None,
    trimestres=None,
    trimestre_ref=None,
    periodo=PERIODO_PADRAO,
    caminho_cache=ARQUIVO_CACHE_PADRAO,
):
    """
    Compara trimestres de forma não interativa, retornando diferenças absolutas
    e variações percentuais em DataFrame.

    - Se `trimestre_ref` for informado, compara `trimestre_ref` contra `trimestres`.
    - Caso contrário, compara todos os `trimestres` entre si (padrão: 4 mais recentes).
    """
    df_limpo = (
        carregar_dados_pib(periodo=periodo, caminho_cache=caminho_cache)
        if df is None
        else _garantir_colunas_base(df)
    )

    df_limpo['Trim_Label'] = 'T' + df_limpo['Trim_Num'] + '/' + df_limpo['Ano']
    colunas_ordenadas = (
        df_limpo[['Trimestre_Codigo', 'Trim_Label']]
        .drop_duplicates()
        .sort_values('Trimestre_Codigo', kind='stable')['Trim_Label']
        .tolist()
    )

    tabela_base = df_limpo.pivot_table(
        index='Setor',
        columns='Trim_Label',
        values='Valor',
        aggfunc='sum',
        sort=False,
    )[colunas_ordenadas]

    if trimestre_ref is not None:
        ref = trimestre_ref.strip().upper()
        if ref not in tabela_base.columns:
            raise ValueError(f"Trimestre de referência '{ref}' não encontrado.")

        alvos = (
            [c.strip().upper() for c in trimestres if c.strip().upper() != ref]
            if trimestres
            else [c for c in colunas_ordenadas[-4:] if c != ref]
        )
        if not alvos:
            raise ValueError("Informe ao menos um trimestre diferente da referência para comparação.")
        for col in alvos:
            if col not in tabela_base.columns:
                raise ValueError(f"Trimestre '{col}' não encontrado.")
        pares = [(col, ref) for col in alvos]
    else:
        escolhidos = (
            [c.strip().upper() for c in trimestres]
            if trimestres
            else colunas_ordenadas[-4:]
        )
        for col in escolhidos:
            if col not in tabela_base.columns:
                raise ValueError(f"Trimestre '{col}' não encontrado.")
        cols_decrescente = [c for c in reversed(colunas_ordenadas) if c in escolhidos]
        if len(cols_decrescente) < 2:
            raise ValueError("Informe ao menos 2 trimestres distintos para comparação.")
        pares = [(t_base, t_alvo) for t_alvo, t_base in combinations(cols_decrescente, 2)]

    tabela_resultado = pd.DataFrame(index=tabela_base.index)
    for t_base, t_alvo in pares:
        dif = tabela_base[t_alvo] - tabela_base[t_base]
        pct = (dif / tabela_base[t_base].abs().replace(0, np.nan)) * 100
        tabela_resultado[f"{t_alvo} - {t_base} (Dif)"] = dif
        tabela_resultado[f"{t_alvo} - {t_base} (%)"] = pct.round(2)

    tabela_resultado.columns.name = None
    return tabela_resultado.reset_index()


def exportar_tabela(df_tabela, caminho_saida=ARQUIVO_SAIDA_PADRAO):
    """Exporta qualquer DataFrame gerado para CSV UTF-8 com BOM."""
    caminho_saida = Path(caminho_saida)
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    df_tabela.to_csv(caminho_saida, index=False, encoding='utf-8-sig')
    return caminho_saida
