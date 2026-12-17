# -*- coding: utf-8 -*-
"""Grupo 3 — Política Fiscal.

Tarefas (feedback por aluno/tabela):

- **Ant. (DLSP)**: séries verificadas empiricamente — 4478 (total) ≈
  4468 (governo central) + 4472 (estaduais) + 4473 (municipais). Os
  códigos 4516/4488/4467/4505 citados no material original devolvem
  séries com rótulos trocados e foram descartados.
- **M. (transferências constitucionais)**: lacuna antiga resolvida. As
  séries SGS 7545/7546 estão descontinuadas, mas o novo
  ``transferencias.ipynb`` localizou a fonte pública estável: o RTN da
  STN descoberto pela API CKAN do Tesouro Transparente. A aba mensal
  ``1.1`` traz as transferências por repartição de receita; a versão
  ``Resumida`` agrega FPM, FPE e IPI-EE numa única linha (2.1), então o
  dashboard mostra a quebra observada (2.1 a 2.6), não os rótulos FPE e
  FPM separados que o notebook procurava.
- **R. (resultado acima da linha)**: lacuna antiga resolvida pelo
  ``GRUPO 3 RESULTADOS ACIMA DA LINHA.py`` atualizado, que trocou o
  ``rtn.xlsx`` local (sem URL pública) pela mesma API CKAN da STN. O
  loader ``tesouro_rtn()`` reaproveita a descoberta: aba ``1.1`` em
  formato TABELA BASE, com receitas, despesas e o resultado primário
  ``acima da linha``. Convenção STN: positivo = superávit (a inversa da
  convenção do BCB, da tabela abaixo da linha).
- **G. (abaixo da linha)**: verificado com exatidão — primário (4640) +
  juros (4607) = nominal (4574). A convenção do BCB é positivo = déficit.

A tabela do Grupo 6 sobre resultado primário/nominal (Banco Mundial,
12 países) está na pasta do Grupo 7.
"""
from __future__ import annotations

import pandas as pd

from ..dados import ler_cache, salvar_cache, sgs, tesouro_rtn
from . import Tabela, finalizar

PASTA = "g3_politica_fiscal"
NOME = "Grupo 3 — Política Fiscal"
DESCRICAO = (
    "Dívida líquida do setor público, resultado nominal/primário/juros, "
    "resultado acima da linha (STN) e transferências constitucionais."
)

DLSP_SERIES = {
    4478: "DLSP - Setor público consolidado (% do PIB)",
    4468: "DLSP - Governo central (% do PIB)",
    4472: "DLSP - Governos estaduais (% do PIB)",
    4473: "DLSP - Governos municipais (% do PIB)",
}
RESULTADO_SERIES = {
    4574: "Resultado nominal (R$ mi)",
    4640: "Resultado primário (R$ mi)",
    4607: "Juros nominais (R$ mi)",
}

# Linhas da TABELA FINAL "acima da linha" em ordem fixa (resultado por
# último, como a linha "Saldo" das tabelas do Boletim 11 do GECEBR).
ACIMA_DA_LINHA = (
    "Receita do Tesouro (RFB)",
    "Receita da Previdência Social",
    "Receitas não administradas pela RFB",
    "Receita total",
    "Transferências por repartição (total)",
    "Receita líquida",
    "Benefícios previdenciários",
    "Pessoal e encargos sociais",
    "Outras despesas obrigatórias",
    "Despesas com programação financeira",
    "Despesa total",
    "Resultado primário (acima da linha)",
)
# Linhas da TABELA FINAL de transferências em ordem fixa (total por último).
TRANSFERENCIAS = (
    "FPM / FPE / IPI-EE",
    "Fundos constitucionais (N/NE/CO)",
    "Salário-educação",
    "Exploração de recursos naturais",
    "CIDE-combustíveis",
    "Demais transferências",
    "Transferências por repartição (total)",
)


def baixar():
    baixadas, erros = [], {}
    for nome, series in (("dlsp", DLSP_SERIES), ("resultado", RESULTADO_SERIES)):
        partes = []
        for codigo, rotulo in series.items():
            try:
                partes.append(sgs(codigo, rotulo))
            except Exception as exc:
                erros[f"{nome}/{codigo}"] = str(exc)
        if partes:
            salvar_cache(PASTA, nome, pd.concat(partes, ignore_index=True))
            baixadas.append(nome)
    try:
        # Um download do RTN alimenta as duas tabelas novas; o cache
        # separado preserva os nomes já usados pelo dashboard.
        rtn = tesouro_rtn()
        salvar_cache(PASTA, "resultadoacima", rtn[rtn["indicador"].isin(ACIMA_DA_LINHA)])
        salvar_cache(PASTA, "transferencias", rtn[rtn["indicador"].isin(TRANSFERENCIAS)])
        baixadas.extend(["resultadoacima", "transferencias"])
    except Exception as exc:
        erros["rtn"] = str(exc)
    return baixadas, erros


def tabelas(data_ref: pd.Timestamp | None = None) -> list[Tabela]:
    dlsp = ler_cache(PASTA, "dlsp")
    resultado = ler_cache(PASTA, "resultado")
    resultadoacima = ler_cache(PASTA, "resultadoacima")
    transferencias = ler_cache(PASTA, "transferencias")
    return [
        Tabela(
            titulo="Dívida líquida do setor público (% do PIB, mensal)",
            df=finalizar(dlsp, "estoque", "M", data_ref),
            base=dlsp,
            natureza="estoque", frequencia="M", grafico="linha",
            observacoes=[
                "Estoque: o acumulado no ano é o próprio valor do período.",
                "Convenção BCB: 4478 = 4468 + 4472 + 4473.",
            ],
        ),
        Tabela(
            titulo="Resultado fiscal abaixo da linha (R$ mi, fluxo mensal)",
            df=finalizar(resultado, "fluxo", "M", data_ref),
            base=resultado,
            natureza="fluxo", frequencia="M", grafico="linha",
            observacoes=[
                "Convenção BCB: valor positivo = déficit; primário (4640) + "
                "juros (4607) = nominal (4574).",
                "Contrapartida contábil da tabela 'acima da linha' (STN), "
                "com convenção de sinal invertida.",
            ],
        ),
        _tabela_rtn(
            titulo="Resultado fiscal acima da linha (R$ mi, fluxo mensal)",
            rtn=resultadoacima, rotulos=ACIMA_DA_LINHA, data_ref=data_ref,
            observacoes=[
                "Fonte: STN, Resultado do Tesouro Nacional (RTN), aba "
                "mensal 1.1, descoberta via API CKAN do Tesouro Transparente.",
                "Convenção STN: valor positivo = superávit (inversa da do "
                "BCB, da tabela abaixo da linha).",
                "Identidades da planilha: receita total - transferências = "
                "receita líquida; receita líquida - despesa total = "
                "resultado primário.",
            ],
        ),
        _tabela_rtn(
            titulo="Transferências constitucionais a estados e municípios "
                   "(R$ mi, fluxo mensal)",
            rtn=transferencias, rotulos=TRANSFERENCIAS, data_ref=data_ref,
            observacoes=[
                "Fonte: STN, RTN (aba mensal 1.1), transferências por "
                "repartição de receita.",
                "A aba 'Resumida' agrega FPM, FPE e IPI-EE numa única linha "
                "(2.1); a quebra por fundo não é observada nessa aba.",
            ],
        ),
    ]


def _tabela_rtn(titulo: str, rtn: pd.DataFrame, rotulos: tuple,
                data_ref: pd.Timestamp | None, observacoes: list[str]) -> Tabela:
    """TABELA FINAL de um bloco do RTN (acima da linha ou transferências).

    Linhas = rubricas em ordem fixa (resultado/total por último, como a
    linha 'Saldo' das tabelas do Boletim 11 do GECEBR); colunas = últimos
    meses + acumulado no ano e em 12 meses. Natureza fluxo: acumulados
    somam os R$ mi mensais.
    """
    bloco = rtn[rtn["indicador"].isin(rotulos)]
    df = finalizar(bloco, "fluxo", "M", data_ref)
    df = df.set_index("indicador").reindex(list(rotulos)).reset_index()
    return Tabela(
        titulo=titulo,
        df=df,
        base=bloco,
        natureza="fluxo", frequencia="M", grafico="linha",
        observacoes=observacoes,
    )
