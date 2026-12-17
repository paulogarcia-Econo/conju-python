# AGENTS.md

Guide for agents working in this repository.

## What this project is

ABP (problem-based learning) project for *Introdução à Programação 1* (UnDF): a Brazilian macroeconomic conjuncture dashboard built from the students' per-group data tasks. `README.md` holds the project's indicator checklist plus the data transformation methodology (TABELA BASE → TI1/TI2 → TABELA FINAL); the appended section documents how to run everything.

Stack: **pandas + Plotly + Streamlit + streamlit-aggrid** (tables), all UI text in pt-BR, visual inspired by fortietwo.com/macroview.

## Commands

```bash
. .venv/bin/activate                  # Python 3.13 venv (has all deps)
pytest testes/                        # unit tests (transformations)
python -m conju baixar [g1_nivel_atividade ...]   # (re)fill cache/g*/ CSVs
streamlit run app.py                  # dashboard, one tab per group
```

- On first run with an empty `cache/`, the dashboard downloads all groups automatically.
- Never push; commit messages carry the per-group feedback summary.

## Structure

- `conju/` — the package: `dados.py` (fetchers: SGS/CSV, SIDRA, Ipeadata, Banco Mundial, BIS, DBnomics, STN/RTN via CKAN, FMI SDMX 3.0), `transformacoes.py` (TI1/TI2/TABELA FINAL), `grupos/g1..g7_*.py` (one module per student group: `baixar()` + `tabelas(data_ref)`), `viz.py` (Plotly charts), `relatorio.py` (LLM bonus), `__main__.py` (CLI).
- `grupos/` — the students' original source files, one folder per group (`g1_nivel_atividade/` … `g7_geopolitica/`), each with a feedback `README.md` and a documentation header inserted into every file (docstring/comment for `.py`, markdown cell for `.ipynb`).
- `cache/` — CSVs of TABELA BASE format (`periodo,indicador,valor`), git-ignored; the dashboard reads only these.
- `app.py` — Streamlit dashboard: reference date in the sidebar cuts tables/charts; "Relatório" tab sends tables as LLM context (OpenAI-compatible URL/model/key, key in memory only).

## Data flow

`baixar()` (fetchers, with retries) → `cache/g*/tabela.csv` → `tabelas(data_ref)` applies the README methodology (accumulations by nature: estoque/fluxo/variacao; last 3 observations; acumulado no ano / 12 meses) → dashboard displays AgGrid tables + Plotly charts (`linha`/`pizza`/`barras`). Charts need history, so each `Tabela` carries its long `base`.

## Gotchas (still true)

- **BCB/NFSP sign convention**: positive = deficit; do not invert (`abaixo_linha.py`). STN/RTN is the opposite: positive = surplus (`tesouro_rtn`, aba 1.1; regex labels in `RTN_PADROES` need `[-\s]*` after the number).
- **SIDRA responses carry metadata in row 0** — the fetcher drops it; D3N/D4N are label columns.
- **SGS**: use `formato=csv` (JSON is flaky); daily series reject windows > ~10 years (406) — the fetcher auto-retries with a 9y11m window. Decimal separator is `,` (parse as str then `to_numeric`).
- **Ipeadata** VALDATA is mixed tz-aware — normalize with `pd.to_datetime(x, utc=True).tz_localize(None)`.
- **BIS WS_CBPOL**: composite series keys (`M.AR.BR...`) return only the first area — fetch `M/all` and filter; the area column is `REF_AREA`.
- **SIDRA quarterly D3C** is `AAAA` + `0` + quarter (`202603` = Q3/2026) — parse the quarter from positions [4:6].
- **FMI SDMX 3.0 (BOP)**: `Accept: application/vnd.sdmx.data+csv;version=2.0.0` header is mandatory (else JSON); CSV values come in USD units with SCALE=6 constant (display decimals, not a power of 10); KAB (not KA) is the capital-account code for most countries; COL stopped reporting it in 1999.
- LLM key: never written to disk, cache, or logs; field is `type="password"`.
