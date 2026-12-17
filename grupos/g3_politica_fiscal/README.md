# Grupo 3 — Política Fiscal

Loaders em `conju/grupos/g3_politica_fiscal.py`; cache em `cache/g3_politica_fiscal/`.

| Tarefa | Aluno | Feedback | Ajuste |
|---|---|---|---|
| DLSP | Ant. | Códigos SGS certos e verificados: **4478 = 4468 + 4472 + 4473** (total = gov. central + estaduais + municipais). Os códigos 4516/4488/4467/4505 de outros materiais devolvem rótulos trocados e foram descartados | Mantidas exatamente as 4 séries (% do PIB, mensal) |
| Resultado acima da linha | R. | Script baixa o XLSX do RTN (STN) via CKAN do Tesouro Transparente, aba mensal 1.1; rubricas corretas (12 linhas, receita → resultado) | **Lacuna resolvida**: `tesouro_rtn()` reproduz o recorte (cache `resultadoacima.csv`); convenção STN (positivo = superávit) |
| Resultado abaixo da linha | G. | Código correto: primário (4640) + juros (4607) = nominal (4574), R$ mi, convenção BCB (positivo = déficit) | Incorporado sem alteração de séries |
| Transferências constitucionais | M. | Notebook baixa o RTN (aba 1.1) e extrai as transferências por repartição; SGS 7545/7546 descontinuadas e 4192 com semântica duvidosa | **Lacuna resolvida**: as 7 linhas observadas da aba 1.1 via `tesouro_rtn()` (cache `transferencias.csv`), sem interpolar |

**Validação empírica**: 4640 + 4607 = 4574; DLSP somando as três esferas; RTN: receita total − transferências = receita líquida; receita líquida − despesa total = resultado primário.
