# Grupo 3 — Política Fiscal

Loaders em `conju/grupos/g3_politica_fiscal.py`; cache em `cache/g3_politica_fiscal/`.

| Tarefa | Aluno | Feedback | Ajuste |
|---|---|---|---|
| DLSP | Ant. | Códigos SGS certos e verificados: **4478 = 4468 + 4472 + 4473** (total = gov. central + estaduais + municipais). Os códigos 4516/4488/4467/4505 de outros materiais devolvem rótulos trocados e foram descartados | Mantidas exatamente as 4 séries (% do PIB, mensal) |
| Resultado acima da linha | R. | revisando | **Lacuna em revisão**:  |
| Resultado abaixo da linha | G. | Código correto: primário (4640) + juros (4607) = nominal (4574), R$ mi, convenção BCB (positivo = déficit) | Incorporado sem alteração de séries |
| Transferências constitucionais | M. | SGS 7545 termina 12/2015 e 7546 em 08/2019 (descontinuadas); 4192 viva mas com semântica duvidosa | **Lacuna documentada** — nenhuma série de transferências no dashboard |

**Validação empírica**: 4640 + 4607 = 4574; DLSP somando as três esferas.
