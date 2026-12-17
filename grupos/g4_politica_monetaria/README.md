# Grupo 4 — Política Monetária

Loaders em `conju/grupos/g4_politica_monetaria.py`; cache em `cache/g4_politica_monetaria/`.

| Tarefa | Aluno | Feedback | Ajuste |
|---|---|---|---|
| Meta de inflação | S. | Combinava a meta (SGS 13521) com **IGP-M** (189) — a tarefa pede IPCA | Corrigido: meta 13521 + IPCA total da SIDRA 1737 (v63 mensal, v2265 acumulada 12m) |
| Taxa Selic | Y. | Notebook correto (SGS 432, diária), apenas exibição | Loader baixa 432 (janela ~10 anos, limite da API p/ diárias) e mensaliza pelo último valor do mês |
| Volume de crédito | J. | 9 séries SGS corretas em R$ mi (estoque) | Mesmas séries desde 01/2023 (recorte do original); pizza por setor no dashboard |
| IPCA por componentes | k. | Notebook **vazio** | Implementado do zero: SIDRA 7060 (v63 variação + v66 peso, 9 grupos c315) |

**Dados validados**: IPCA nov/2026 — mensal 0,36 / acumulada 12m 4,82 (%); crédito total out/2026 = 7.466.155 R$ mi.

Mapeamento do notebook original (crédito): 20539 total; PJ 20540/20543/20594; PF 20541/20570/20606/20607/20610. A versão atualizada do notebook (re-salva pelo Colab na raiz) acrescentou gráficos de crescimento no ano/12 meses e participação PF×PJ; a cópia antiga foi substituída, mantendo o cabeçalho de documentação.
