# -*- coding: utf-8 -*-
"""Gráficos Plotly em português brasileiro, minimalistas (estilo boletim).

Regras do projeto:

- eixos, títulos e hover **em pt-BR** (meses abreviados, T1..T4 para
  trimestres);
- apenas o observado: nenhuma linha de tendência ou média inventada;
- tema claro com grade suave e margens enxutas — inspirado em
  fortietwo.com/macroview.
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

CORES = px.colors.qualitative.Set2
FUNDO = "rgba(0,0,0,0)"

_LAYOUT_BASE = dict(
    template="plotly_white",
    margin=dict(l=10, r=10, t=36, b=10),
    plot_bgcolor=FUNDO,
    paper_bgcolor=FUNDO,
    font=dict(family="Inter, Segoe UI, sans-serif", size=13, color="#333"),
    hovermode="x unified",
    legend=dict(orientation="h", y=-0.15),
)


def grafico_linha(base: pd.DataFrame, titulo: str) -> go.Figure:
    """Linha por indicador a partir de uma TABELA BASE (long)."""
    df = base.copy()
    df["periodo"] = pd.to_datetime(df["periodo"])
    df = df.sort_values("periodo")
    meses_span = max(1, (df["periodo"].max() - df["periodo"].min()).days // 30)
    figura = px.line(
        df,
        x="periodo",
        y="valor",
        color="indicador",
        title=titulo,
        color_discrete_sequence=CORES,
        line_shape="spline",
        render_mode="svg",
    )
    figura.update_xaxes(
        dtick=("M3" if meses_span <= 36 else "M12"),
        tickformat="%b\n%Y",
        gridcolor="#eee",
        tickfont=dict(size=11),
    )
    figura.update_yaxes(gridcolor="#eee", tickformat=",.1f", separatethousands=True)
    figura.update_traces(hovertemplate="%{y:,.2f}<extra>%{fullData.name}</extra>")
    figura.update_layout(**_LAYOUT_BASE)
    return figura


def grafico_pizza(base: pd.DataFrame, titulo: str, ultima_data=None) -> go.Figure:
    """Pizza/treemap da última observação de cada indicador (estoques).

    ``ultima_data`` recorta o momento de referência; sem ele, usa a última
    observação disponível da base.
    """
    df = base.copy()
    df["periodo"] = pd.to_datetime(df["periodo"])
    if ultima_data is not None:
        df = df[df["periodo"] <= pd.Timestamp(ultima_data)]
    df = df.sort_values("periodo").groupby("indicador", as_index=False).last()
    # Evita duplicar totais e subtotais no gráfico de crédito: quando as
    # quatro categorias existem, elas já somam o total (Crédito total,
    # PF - Total e PJ - Total sobrepõem; rural e imobiliário estão dentro
    # de PF - Recursos direcionados).
    categorias_credito = {
        "PF - Recursos livres", "PF - Recursos direcionados",
        "PJ - Recursos livres", "PJ - Recursos direcionados",
    }
    if categorias_credito.issubset(set(df["indicador"])):
        df = df[df["indicador"].isin(categorias_credito)]
    figura = px.pie(
        df,
        names="indicador",
        values="valor",
        title=titulo,
        color_discrete_sequence=CORES,
        hole=0.55,
    )
    figura.update_traces(
        texttemplate="%{label}<br>%{percent:.1%}",
        textposition="outside",
        hovertemplate="%{label}: %{value:,.0f}<extra></extra>",
    )
    figura.update_layout(**_LAYOUT_BASE)
    return figura


def grafico_barras(base: pd.DataFrame, titulo: str) -> go.Figure:
    """Barras por indicador (últimas observações), com negativos em vermelho."""
    df = base.copy()
    df["periodo"] = pd.to_datetime(df["periodo"])
    df = df.sort_values("periodo").groupby("indicador", as_index=False).last()
    cores = ["#d62728" if v < 0 else "#1f77b4" for v in df["valor"]]
    figura = go.Figure(
        go.Bar(
            x=df["valor"],
            y=df["indicador"],
            orientation="h",
            marker_color=cores,
            hovertemplate="%{y}: %{x:,.0f}<extra></extra>",
        )
    )
    figura.update_xaxes(gridcolor="#eee")
    figura.update_yaxes(gridcolor="#eee", tickfont=dict(size=11))
    figura.update_layout(title_text=titulo, **_LAYOUT_BASE)
    return figura
