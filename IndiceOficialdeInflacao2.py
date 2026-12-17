# -*- coding: utf-8 -*-
"""IndiceOficialdeInflacao.py

Inflação (CPI) via Banco Mundial, FMI e CEPAL + taxa de juros de política
monetária via BIS (WS_CBPOL).
"""

import io
import pandas as pd
import numpy as np
import requests
import wbgapi as wb

pd.set_option('display.max_columns', None)
pd.set_option('display.width', 140)

# ==============================================================================
# 0) FUNÇÕES DE EXTRAÇÃO VIA APIs (Banco Mundial, FMI, CEPAL e BIS)
# ==============================================================================
PAISES_ISO3 = ['ARG', 'BRA', 'CHL', 'COL', 'MEX']
PAISES_ISO2 = ['AR', 'BR', 'CL', 'CO', 'MX']  # códigos usados pelo BIS
MAPA_NOMES = {
    'ARG': 'Argentina',
    'BRA': 'Brasil',
    'CHL': 'Chile',
    'COL': 'Colômbia',
    'MEX': 'México'
}
MAPA_NOMES_ISO2 = {
    'AR': 'Argentina',
    'BR': 'Brasil',
    'CL': 'Chile',
    'CO': 'Colômbia',
    'MX': 'México'
}

def obter_banco_mundial_cpi(paises=PAISES_ISO3, ano_inicio=2020):
    """Inflação anual (% a.a., CPI) via pacote wbgapi (FP.CPI.TOTL.ZG)."""
    df = wb.data.DataFrame('FP.CPI.TOTL.ZG', economy=paises, time=range(ano_inicio, 2027)).reset_index()
    df_long = df.melt(id_vars='economy', var_name='ano_raw', value_name='valor')
    df_long['ano'] = df_long['ano_raw'].str.replace('YR', '', regex=False).astype(int)
    df_long['periodo'] = df_long['ano'].astype(str) + '1201'
    df_long['indicador'] = 'CPI Banco Mundial - ' + df_long['economy'].map(MAPA_NOMES)
    df_long['fonte'] = 'Banco Mundial'
    return df_long[['periodo', 'indicador', 'valor', 'fonte']].dropna(subset=['valor'])

def obter_fmi_cpi(paises=PAISES_ISO3, ano_inicio=2020):
    """Variação percentual do CPI via FMI DataMapper API (PCPIPCH)."""
    url = f"https://www.imf.org/external/datamapper/api/v1/PCPIPCH/{'/'.join(paises)}"
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    dados = r.json().get('values', {}).get('PCPIPCH', {})

    linhas = []
    for pais, anos_dict in dados.items():
        if pais not in paises:
            continue
        for ano, val in anos_dict.items():
            if int(ano) >= ano_inicio and val is not None:
                linhas.append({
                    'periodo': f"{ano}1201",
                    'indicador': f"CPI FMI - {MAPA_NOMES.get(pais, pais)}",
                    'valor': float(val),
                    'fonte': 'FMI'
                })
    return pd.DataFrame(linhas)

def obter_cepal_cpi(indicator_id=2218, ano_inicio=2020):
    """Consulta a API pública CEPALSTAT."""
    url = f"https://api-cepalstat.cepal.org/cepalstat/api/v1/indicator/{indicator_id}/data?lang=pt&format=json"
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        registros = r.json().get('body', {}).get('data', [])
        linhas = []
        for reg in registros:
            pais_nome = reg.get('country', '')
            if any(p in pais_nome for p in ['Argentina', 'Brasil', 'Brazil', 'Chile', 'Colômbia', 'Colombia', 'México', 'Mexico']):
                ano = str(reg.get('year', ''))
                if ano.isdigit() and int(ano) >= ano_inicio:
                    mes = str(reg.get('month', '12')).zfill(2)
                    linhas.append({
                        'periodo': f"{ano}{mes}01",
                        'indicador': f"IPC CEPAL - {pais_nome}",
                        'valor': float(reg['value']),
                        'fonte': 'CEPAL'
                    })
        return pd.DataFrame(linhas)
    except Exception as e:
        print(f"[Aviso CEPAL] Não foi possível extrair diretamente (ID {indicator_id}): {e}")
        return pd.DataFrame(columns=['periodo', 'indicador', 'valor', 'fonte'])

def obter_bis_taxa_juros(paises=PAISES_ISO2, start_period='2014-01'):
    """Taxa de juros de política monetária (% a.a., mensal) via BIS WS_CBPOL.

    Ajustes:
      - startPeriod=2014-01 e SEM endPeriod (antes estava fixo em 2025-12,
        o que cortava os dados mais recentes).
      - A notação composta M.AR.BR.CL.CO.MX devolve só a primeira área;
        por isso o loader consulta M/all e filtra os 5 países localmente.
    """
    url = "https://stats.bis.org/api/v1/data/WS_CBPOL/M/all"
    params = {'startPeriod': start_period, 'format': 'csv'}  # sem endPeriod
    try:
        r = requests.get(url, params=params, timeout=60)
        r.raise_for_status()
        raw = pd.read_csv(io.StringIO(r.text))
    except Exception as e:
        print(f"[Aviso BIS] Não foi possível extrair WS_CBPOL: {e}")
        return pd.DataFrame(columns=['periodo', 'indicador', 'valor', 'fonte'])

    raw = raw[raw['REF_AREA'].isin(paises)].copy()
    raw['valor'] = pd.to_numeric(raw['OBS_VALUE'], errors='coerce')
    raw['data'] = pd.to_datetime(raw['TIME_PERIOD'], format='%Y-%m')
    raw['periodo'] = raw['data'].dt.strftime('%Y%m%d')
    raw['indicador'] = 'Taxa de juros BIS - ' + raw['REF_AREA'].map(MAPA_NOMES_ISO2)
    raw['fonte'] = 'BIS'
    return (raw[['periodo', 'indicador', 'valor', 'fonte']]
            .dropna(subset=['valor'])
            .sort_values(['indicador', 'periodo'])
            .reset_index(drop=True))

# ==============================================================================
# 1) OBTENÇÃO DA TABELA BASE (FORMATO LONGO)
# ==============================================================================
df_wb = obter_banco_mundial_cpi(ano_inicio=2020)
df_fmi = obter_fmi_cpi(ano_inicio=2020)
df_cepal = obter_cepal_cpi(ano_inicio=2020)

# Corrige o FutureWarning ao ignorar DataFrames vazios da concatenação
dfs_para_concatenar = [df for df in [df_wb, df_fmi, df_cepal] if not df.empty]

if dfs_para_concatenar:
    tabela_base = pd.concat(dfs_para_concatenar, ignore_index=True)
    tabela_base['data'] = pd.to_datetime(tabela_base['periodo'], format='%Y%m%d')
    tabela_base = tabela_base.sort_values(['indicador', 'data']).reset_index(drop=True)
else:
    tabela_base = pd.DataFrame(columns=['periodo', 'indicador', 'valor', 'fonte', 'data'])

# Taxa de juros (BIS) - tabela separada, pois é uma série mensal de ESTOQUE
# (nível da taxa), e não de taxa de variação como o CPI.
tabela_juros = obter_bis_taxa_juros(start_period='2014-01')
if not tabela_juros.empty:
    tabela_juros['data'] = pd.to_datetime(tabela_juros['periodo'], format='%Y%m%d')
    print("Último dado de taxa de juros por país (BIS):")
    display(tabela_juros.groupby('indicador')[['data', 'valor']].last())

# ==============================================================================
# 2) FUNÇÕES DE ACUMULADO NO ANO E EM 12 MESES (TAXA / FLUXO / ESTOQUE)
# ==============================================================================
def _acumular(serie, tipo_variavel='taxa'):
    if tipo_variavel == 'taxa':
        return (np.prod(1 + serie / 100.0) - 1) * 100.0
    elif tipo_variavel == 'fluxo':
        return np.sum(serie)
    elif tipo_variavel == 'estoque':
        return serie.iloc[-1]
    else:
        raise ValueError("tipo_variavel deve ser 'taxa', 'fluxo' ou 'estoque'.")

def calcular_acumulado_ano(df, tipo_variavel='taxa'):
    if df.empty:
        return pd.DataFrame()
    d = df.copy()
    d['data'] = pd.to_datetime(d['periodo'], format='%Y%m%d')
    d['ano'] = d['data'].dt.year
    d = d.sort_values(['indicador', 'data'])

    resultados = []
    for (_, _), grupo in d.groupby(['indicador', 'ano']):
        grupo = grupo.sort_values('data')
        vals_acum = [_acumular(grupo['valor'].iloc[:i+1], tipo_variavel) for i in range(len(grupo))]
        temp = grupo[['periodo', 'indicador', 'data']].copy()
        temp['valor'] = vals_acum
        resultados.append(temp)

    return pd.concat(resultados, ignore_index=True) if resultados else pd.DataFrame()

# Exibe o topo da tabela gerada
display(tabela_base.head())

# Aplica a função de acumulado ao longo do ano para a tabela base
# Como os dados já são anuais, isso servirá de demonstração da função de acumulação
df_acumulado = calcular_acumulado_ano(tabela_base, tipo_variavel='taxa')

print("Amostra dos dados com o cálculo aplicado:")
display(df_acumulado.head(10))

import matplotlib.pyplot as plt
import seaborn as sns

# Configuração do estilo do gráfico
sns.set_theme(style="whitegrid")
plt.figure(figsize=(14, 8))

# Gera o gráfico de linhas usando a tabela base
sns.lineplot(data=tabela_base, x='data', y='valor', hue='indicador', marker='o')

# Formatação do gráfico
plt.title('Inflação Anual (CPI) - Comparação entre Países e Fontes (Banco Mundial vs FMI)', fontsize=16)
plt.xlabel('Ano', fontsize=12)
plt.ylabel('Inflação (% a.a.)', fontsize=12)

# Ajusta a legenda para fora do gráfico para não cobrir as linhas
plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', title='Indicador (Fonte - País)')
plt.tight_layout()
plt.show()

# Gráfico da taxa de juros de política monetária (BIS)
if not tabela_juros.empty:
    plt.figure(figsize=(14, 8))
    sns.lineplot(data=tabela_juros, x='data', y='valor', hue='indicador')
    plt.title('Taxa de Juros de Política Monetária (BIS) - 2014 em diante', fontsize=16)
    plt.xlabel('Data', fontsize=12)
    plt.ylabel('Taxa de juros (% a.a.)', fontsize=12)
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', title='País')
    plt.tight_layout()
    plt.show()
