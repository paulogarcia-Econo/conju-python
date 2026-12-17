# -*- coding: utf-8 -*-
"""Grupo 6 — América Latina (PIB, transações correntes e juros).

Tarefas (feedback por aluno/tabela):

- **B. (PIB trimestral AL)**: o notebook ``PIBTabela.ipynb`` acertava na
  estratégia — FMI (403 sem User-Agent de navegador), CEPAL desativada e
  OCDE/dbnomics como única fonte trimestral. O loader adota o mesmo
  caminho (DBnomics, transformação GY = variação % interanual, volume)
  sem o pacote intermediário. O crescimento anual vem do Banco Mundial.
- **Transações correntes**: ``Grupo6-Déficit em transações correntes do
  PIB.ipynb`` usava ``wbdata``; substituído pela chamada REST direta
  (mesmo indicador BN.CAB.XOKA.GD.ZS, 5 países).
- **Taxas de juros de política monetária**: o arquivo "Grupo 6: Taxa de
  Juros" (JSON de notebook sem extensão) consultava o BIS WS_CBPOL com
  ``endPeriod=2025-12`` hardcoded (desatualizado). O loader usa
  ``startPeriod=2014-01`` sem data final, sempre atualizado.
- O notebook de desemprego internacional (SL.UEM.TOTL.ZS, mesmos 5
  países) também é tabela do grupo.
- **Conta capital e financeira**: o script ``trabalho_int_programação.py``
  consultava o SDMX 3.0 do FMI (BOP, BPM6) por país e montava o gráfico
  de composição. O loader reproduz o mesmo recorte (5 países, 2016+,
  US$ milhões, positivo = entrada líquida, sem reservas) em
  ``fmi_bop``, incluindo os agregados Conta Financeira e Conta Capital
  e Financeira. Colômbia não reporta conta capital desde 2000 e
  derivativos ausentes contam como zero — apenas o observado.
"""
from __future__ import annotations

import pandas as pd

from ..dados import (FMI_BOP_PAISES, banco_mundial, bis_politica_monetaria, dbnomics,
                     fmi_bop, ler_cache, salvar_cache)
from . import Tabela, finalizar

PASTA = "g6_america_latina"
NOME = "Grupo 6 — América Latina"
DESCRICAO = "PIB trimestral e anual, transações correntes e taxas de política (AL)."

PAISES_AL = "ARG;BRA;CHL;COL;MEX"
BIS_PAISES = ["AR", "BR", "CL", "CO", "MX"]
DBNOMICS_DIMENSOES = {
    "FREQ": ["Q"],
    "REF_AREA": ["ARG", "BRA", "CHL", "COL", "MEX"],
    "TRANSACTION": ["B1GQ"],
    "ADJUSTMENT": ["Y"],
    "PRICE_BASE": ["L"],
    "UNIT_MEASURE": ["PC"],
    "TRANSFORMATION": ["GY"],
    "TABLE_IDENTIFIER": ["T0102"],
}
FMI_BOP_ORDEM = [
    f"{pais} - {item}"
    for item in (
        "Conta Capital", "Conta Financeira", "Investimento Direto",
        "Investimento em Carteira", "Derivativos", "Outros Investimentos",
        "Conta Capital e Financeira",
    )
    for pais in FMI_BOP_PAISES.values()
]


def baixar():
    baixadas, erros = [], {}

    def _baixar(nome, funcao):
        try:
            resultado = funcao()
            salvar_cache(PASTA, nome, resultado)
            baixadas.append(nome)
        except Exception as exc:
            erros[nome] = str(exc)

    _baixar("pib_trimestral", lambda: dbnomics("OECD", "DSD_NAMAIN1@DF_QNA", DBNOMICS_DIMENSOES))
    _baixar("pib_anual", lambda: banco_mundial("NY.GDP.MKTP.KD.ZG", PAISES_AL))
    _baixar("transacoes_correntes", lambda: banco_mundial("BN.CAB.XOKA.GD.ZS", PAISES_AL))
    _baixar("desemprego", lambda: banco_mundial("SL.UEM.TOTL.ZS", PAISES_AL))
    _baixar("taxas_politica", lambda: bis_politica_monetaria(BIS_PAISES))
    _baixar("conta_capital", fmi_bop)
    return baixadas, erros


def tabelas(data_ref: pd.Timestamp | None = None) -> list[Tabela]:
    return [
        Tabela(
            titulo="PIB trimestral em volume — variação % interanual (OCDE)",
            df=finalizar(ler_cache(PASTA, "pib_trimestral"), "variacao", "Q", data_ref),
            base=ler_cache(PASTA, "pib_trimestral"),
            natureza="variacao", frequencia="Q", grafico="linha",
        ),
        Tabela(
            titulo="Crescimento anual do PIB (% a.a., Banco Mundial)",
            df=finalizar(ler_cache(PASTA, "pib_anual"), "variacao", "A", data_ref),
            base=ler_cache(PASTA, "pib_anual"),
            natureza="variacao", frequencia="A", grafico="linha",
        ),
        Tabela(
            titulo="Transações correntes (% do PIB, Banco Mundial)",
            df=finalizar(ler_cache(PASTA, "transacoes_correntes"), "estoque", "A", data_ref),
            natureza="estoque", frequencia="A",
        ),
        Tabela(
            titulo="Desemprego total (% da força de trabalho, Banco Mundial)",
            df=finalizar(ler_cache(PASTA, "desemprego"), "estoque", "A", data_ref),
            natureza="estoque", frequencia="A",
        ),
        Tabela(
            titulo="Taxas de política monetária (BIS, % a.a. mensal)",
            df=finalizar(ler_cache(PASTA, "taxas_politica"), "estoque", "M", data_ref),
            base=ler_cache(PASTA, "taxas_politica"),
            natureza="estoque", frequencia="M", grafico="linha",
        ),
        Tabela(
            titulo="Conta capital e financeira (FMI, US$ mi, fluxo anual)",
            df=_tabela_bop(data_ref),
            base=ler_cache(PASTA, "conta_capital"),
            natureza="fluxo", frequencia="A",
            observacoes=[
                "BOP/BPM6 do FMI (SDMX); positivo = entrada líquida de "
                "recursos, sinal invertido em relação ao registro de ativos.",
                "Reservas internacionais ficam de fora; derivativos não "
                "reportados contam como zero, como no material original.",
                "Colômbia não reporta conta capital desde 2000: o agregado "
                "'Conta Capital e Financeira' fica vazio para ela (apenas o "
                "observado).",
            ],
        ),
    ]


def _tabela_bop(data_ref: pd.Timestamp | None = None) -> pd.DataFrame:
    base = ler_cache(PASTA, "conta_capital")
    df = finalizar(base, "fluxo", "A", data_ref)
    df = df.set_index("indicador").reindex(FMI_BOP_ORDEM).reset_index()
    return df.dropna(how="all", subset=df.columns[1:])
