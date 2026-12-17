# -*- coding: utf-8 -*-
"""Grupo 3 — Política Fiscal.

Tarefas (feedback por aluno/tabela):

- **Ant. (DLSP)**: séries verificadas empiricamente — 4478 (total) ≈
  4468 (governo central) + 4472 (estaduais) + 4473 (municipais). Os
  códigos 4516/4488/4467/4505 citados no material original devolvem
  séries com rótulos trocados e foram descartados.
- **M. (transferências constitucionais)**: lacuna documentada. As séries
  SGS 7545 (termina em 12/2015) e 7546 (termina em 08/2019) estão
  descontinuadas; a 4192 está viva mas com semântica duvidosa; a fonte
  ``rtn.xlsx`` (STN) usada pelo aluno não está versionada no repositório
  e não há URL pública estável.
- **R. (resultado acima da linha)**: lacuna documentada — exige os
  arquivos ``rtn`` da STN, indisponíveis programaticamente. O dashboard
  mostra o resultado oficial **abaixo da linha** (BCB), que é a
  contrapartida contábil.
- **G. (abaixo da linha)**: verificado com exatidão — primário (4640) +
  juros (4607) = nominal (4574). A convenção do BCB é positivo = déficit.

A tabela do Grupo 6 sobre resultado primário/nominal (Banco Mundial,
12 países) está na pasta do Grupo 7.
"""
from __future__ import annotations

import pandas as pd

from ..dados import ler_cache, salvar_cache, sgs
from . import Tabela, finalizar

PASTA = "g3_politica_fiscal"
NOME = "Grupo 3 — Política Fiscal"
DESCRICAO = "Dívida líquida do setor público e resultado nominal/primário/juros."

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
    return baixadas, erros


def tabelas(data_ref: pd.Timestamp | None = None) -> list[Tabela]:
    dlsp = ler_cache(PASTA, "dlsp")
    resultado = ler_cache(PASTA, "resultado")
    resultadoacima = ler_cache(PASTA,"resultadoacima")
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
                "juros (4607) = nominal (4574)."
            ],
        ),
        Tabela(
            titulo="Resultado fiscal acima da linha (R$ mi, fluxo mensal)",
            df=finalizar(resultadoacima, "fluxo", "M", data_ref),
            base=resultadoacima,
            natureza="fluxo", frequencia="M", grafico="linha",
            observacoes=[
                "Convenção Acima da linha: valor positivo = superávit;  "
            ],
    ]
