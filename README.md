# conju-python
Projeto ABP da UC Introdução a Programação 1 - UnDF
## Indicadores visados pelo projeto

## NÍVEL NACIONAL

### Nível de atividade

- [x] variação do PIB (IBGE) 
- [x] variação do PIB setorial (IBGE)
- [ ] variação da Produção Física Industrial - Grandes categorias (IBGE)
- [ ] Variação da P. Industrial - seções/atividades (IBGE)
- [x] Volume de Vendas no Comércio (IBGE)
- [ ] Variação no volume de Serviços (IBGE)

### Inflação

- [x] IPCA índice geral (IBGE)
- [x] Componentes do IPCA (IBGE)
- [ ] INPC (IBGE)
- [ ] IGP-DI (FGV)
- [ ] IGP-DI desagregado (FGV)
- [ ] ICV (DIEESE)
- [ ] Cesta básica - componentes (DIEESE)


### Mercado de trabalho

- [x] Taxa de desemprego (IBGE)
- [ ] Taxa de desemprego total - subutilização da FT (IBGE)
- [ ] Taxa de desemprego - Aberto e Total (DIEESE)
- [x] Saldo de Admissões e Desligamentos (CAGED)

### Política Fiscal

- [x] Resultado Primário do Governo Central (STN e BCB)
- [x] Resultado primário "acima da linha" por rubrica (STN/RTN)
- [x] Transferências constitucionais a estados e municípios (STN/RTN)
- [ ] Resultado Primário e Nominal por Esfera (BCB)
- [x] Dívida Líquida do Setor Público / S. P. Consolidado (STN e BCB)
- [ ] Composição da Dívida pública Mobiliária Federal (STN)

### Política Monetária

- [ ] Base Monetária, Meios de pagamento (M1 a M4) e componentes (BCB)
- [x] Taxa Over/SELIC (BCB)
- [ ] Condicionantes da Base Monetária (BCB)
- [x] Saldo das Operações de Crédito no Sistema Financeiro (BCB)
- [ ] Endividamento por setor Institucional (BCB)
- [ ] Índice de Custo do Crédito (BCB)

### Setor Externo e América Latina

- [ ] Balanço de Pagamentos (BCB)
- [ ] Transações Correntes por Componente (BCB)
- [x] Balança Comercial (BCB)
- [x] Conta Cap. e Financeira por item (FMI/BOP, 5 países AL) *
- [ ] Dívida Externa Bruta (BCB)
- [x] Reservas internacionais (BCB)
- [ ] Dívida Externa Líquida (BCB)
- [ ] Posição Internacional de Investimento - Passivo Externo (BCB)
- [x] Argentina, Brasil, Chile, Colômbia e México - PIB trimestral

### Geopolítica e Economia Internacional
- [x] Cresc. Mundial e EUA, EURO e CHINA (Banco Mundial/FMI)
- [ ] Capital Fictício - Volume de credito e derivativos % PIB (BIS)
- [ ] Inflacãoo (IPC) p/ país (EUA, Euro, China,Japão, AL)
- [x] Déficit fiscal - primário e nominal - principais economias (EUA, China, Japão, Alemanha, França, Inglaterra, Rússia, China, África do Sul)


Conforme indicado, vamos trabalhar com o seguinte fluxo:

0) Obter via pacote que usa a api, para poder fazer apenas chamada a função necessária para obter as séries de base

1) Obtenção da tabela original , em formato longo . Ex:

TABELA BASE:
periodo----indicador/categoria----valor
20261001   IPCA Total              XXX
20261001   IPCA Alimentos          XXX
...
20261101   IPCA Total              ZZZ
20261101   IPCA Alimentos          ZZZ


2) Criação de funções para acumulado do ano e acumulado em 12 meses

- Como expliquei, é preciso fazer distinto conforme seja variável estoque ou fluxo, mensal ou trimestral o dado


3) Aplicação das funções para gerar 2 "tabelas intermediárias"

TABELA INTERMEDIARIA 1 (Acumulado no ano)


periodo----indicador/categoria----valor(acumulado no ano até o mês indicado no período)
20261001   IPCA Total              YYY
20261001   IPCA Alimentos          YYY
20261002   IPCA Total              AAA
20261002   IPCA Alimentos          AAA


TABELA INTERMEDIÁRIA 2 (Acumulado em 12 meses)

periodo----indicador/categoria----valor(acumulado nos 12 meses terminados no mês do período)
20261001   IPCA Total              KKK
20261001   IPCA Alimentos          KKK
20261002   IPCA Total              JJJ
20261002   IPCA Alimentos          JJJ

TABELA INTERMEDIARIA 3 (Var do Acumulado no ano em relação a Var Acumulado 12 meses antes)

vai ser pegar a Tabela Intermediária 2, adicionar uma coluna nova digamos "periodo_anterior", 
cujo valor será periodo com ano-1 ; juntar a tabela 2 à própria tabela 2, indicando que as colunas "chave" para junção serão indicador, e periodo REF a periodo_anterior,  o que deve anexar uma coluna com o valor de 12 meses antes (digamos que valor.y), para então, fazer valor/valor.y -1 .


TABELA INTERMEDIARIA 4 (Var de 12 meses em relação a 12 meses anteriores)

Procedimento similar feito entre 3 e 1, mas agora da tabela intermediária 2 para a 4





4) Junção de partes da tabela base e das tabelas intermediárias

da Tabela Base

=> transformação de longo para largo (long to wide) das 3 últimas observações , p. ex.:
-----------------------20261001   20261002
IPCA Total              XXX         ZZZ
IPCA Alimentos          XXX         ZZZ


das Tabelas Intermediárias:

de 1) Coluna Acumulada no ano para o último mês, p. ex:

de 2)Coluna Acumulada em 12 meses para o último mês, p. ex:

-----------------------Ac. no ano (até 20261002)   Ac. em 12 meses (até 20261002)
IPCA Total                           AAA                        JJJ
IPCA Alimentos                           AAA                        JJJ

Na própria quinta-feira, dividi aqui no AVA os grupos, e, na descrição dos mesmos, indiquei qual tabela cada pessoa estaria responsável. 

Como informado, aqueles que não quiserem participar do projeto, poderão normalmente escolher a 'trilha' de provas .  Teremos uma readequação pequena do calendário, para quem se manteve na trilha de avaliação tradicional, com sessão de exercícios hoje e dia 22, após o feriado, e primeira avaliação dia 29/10  . 


Aquelas e aqueles que não tiverem me informado opção pelo projeto, nem formado parte de algum grupo, serão automaticamente considerados, da 'trilha' de provas/avaliação tradicional.

Como base, conforme indicado em sala de aula, temos os boletins deste grupo relativamente antigo de conjuntura

https://gecebr.blogspot.com/p/publicacoes.html

Em particular, as tabelas e gráficos base serão as do último boletim, disponível aqui no AVA em

Boletim 11 de 2014 - GECEBR

Como base de pesquisa aplicada e de formatos intermediários e finais possíveis, foi possível recuperar pasta de trabalho colaborativo, acessível em:

https://drive.google.com/drive/folders/0B95Jt9NyYndVZWU1ZjZhODEtNmI5Ni00OWVjLTg4YzktMjk0ZWE2NDMzYmMz?resourcekey=0-NshkPkp11L_k-ARnMYpl8w&usp=sharing

Para inspiração, também podemos ver a iniciativa do IPEDF , 

https://www.ipe.df.gov.br/boletim-de-conjuntura-do-df/

Reproduzo aqui as informações contidas na divisão de tarefas na descrição dos grupos. Para hoje, pretendemos ver e ter avanços fortes na primeira etapa de coleta de dados brutos reprodutíveis a partir das fontes oficiais primárias de cada tabela.

1 - Nível de Atividade

P. - indicador volume de vendas no varejo -PMC IBGE (sidra)

V.R. - PIB tri / setores  (sidra)

Yi. - IBC-BR e compon. (Banco Central)

L. - componentes da demanda (sidra)

2. Mercado de Trabalho

Ly. - taxa de desemprego / desocupacao - total e por genero (IBGE SIDRA)

J.P. - informalidade por setor - PNADc (sidra)

V. - CAGED - vagas criadas , vagas destruidas e saldo por setor

3. Politica Fiscal

Ant. - DLSP e componentes

M. - transferencias constitucionais

R. - Resultado acima da linha

G. - resultado abaixo da linha

4. Política Monetária

Y. - taxa selic 

S. - meta de inflação e ipca total

k. - ipca e componentes 

J. - volume de credito por setor ( PF , PJ e submodalidades)

5. Setor Externo

M. - taxa de cambio e reservas internacionais (BACEN/ SGS)

S.R. - Balança Comercial (BACEN/SGS e MDIC)

6. América Latina

B. - PIB tri - Argentina, Brasil, Chile, Colombia e Mexico

7. Geopolítica e Economia Internacional

Y.A - cresc. mundial e Eua, euro e china (Banco Mundial?)

N. - volume de credito e derivativos (BIS)

A. - inflacao (IPC) p/ pais (EUA, Euro, China,Japão, AL)  

V. - def. fiscal principais economias

---

## Como o projeto está organizado (após a reorganização por grupo)

```
conju/                     pacote Python (loaders e transformações)
  dados.py                 fetchers das fontes: SGS (BCB), SIDRA (IBGE),
                           Ipeadata, Banco Mundial, BIS, DBnomics/OCDE,
                           STN/RTN (CKAN do Tesouro) e FMI (SDMX 3.0)
  transformacoes.py        TI1, TI2 e TABELA FINAL do fluxo deste README
                           (acumulado no ano / 12 meses por natureza:
                           estoque, fluxo, variacao)
  grupos/g1..g7_*.py       um módulo por grupo de alunos: baixar() grava o
                           cache; tabelas(data_ref) devolve as TABELAS
                           FINAIS prontas para exibição
  viz.py                   gráficos Plotly (linha, pizza, barras) em pt-BR
  relatorio.py             bônus: contexto das tabelas + chamada a um
                           endpoint OpenAI-compatível (URL, modelo e chave
                           configuráveis; a chave nunca é gravada)
  __main__.py              CLI: python -m conju baixar [módulos]
grupos/                    arquivos-fonte dos alunos, uma pasta por grupo
                           (g1_nivel_atividade/ ... g7_geopolitica/), com
                           README de feedback por tarefa e cabeçalho de
                           documentação em cada arquivo
cache/                     CSVs das TABELAS BASE (não versionado)
app.py                     dashboard Streamlit (aba por grupo)
PAINEL.md                  guia para iniciantes: composição do painel,
                           como o Streamlit funciona e passeio pelo app.py
testes/                    testes do pytest (transformações e fluxo)
```

### Uso

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

python -m conju baixar        # baixa/renova o cache de todos os grupos
streamlit run app.py          # abre o painel
```

O painel baixa automaticamente o cache na primeira execução e depois lê
apenas os CSVs locais; o botão "Atualizar dados" na barra lateral refaz o
download das fontes. A **data de referência** recorta tabelas e gráficos
(apenas o observado, sem interpolação). A aba **Relatório** envia as
tabelas finais como contexto de um prompt para o endpoint indicado
(ex.: `https://llm.grupo.pro.br/v1`), com URL, modelo e chave informados
na própria aba.

### Fontes efetivamente usadas por grupo

| Grupo | Tabelas | Fontes |
|---|---|---|
| 1 Atividade | PMC (8880), PIB tri/setores (1846), IBC-BR (SGS 24364) | IBGE/SIDRA, BCB/SGS |
| 2 Trabalho | Desocupação (4093), informalidade (8529), CAGED | IBGE/SIDRA, Ipeadata |
| 3 Fiscal | DLSP (4478/4468/4472/4473), resultado (4574/4640/4607), acima da linha e transferências (RTN aba 1.1) | BCB/SGS, STN/CKAN |
| 4 Monetária | Selic (432), meta (13521), IPCA (1737 e 7060), crédito (20539+) | BCB/SGS, IBGE/SIDRA |
| 5 Externo | Câmbio (SGS 1), reservas (BM12_RES12), balança (BPAG12_*) | BCB/SGS, Ipeadata |
| 6 América Latina | PIB tri (OCDE/DBnomics), PIB, trans. correntes, desemprego (BM), juros (BIS), conta capital e financeira (FMI/BOP) | DBnomics, Banco Mundial, BIS, FMI |
| 7 Geopolítica | PIB e inflação global, inflação AL, resultado fiscal, crédito privado | Banco Mundial |

Lacunas documentadas (ver `grupos/g*/README.md`): derivativos OTC do BIS
(tarefa N.); tabela 4094 por idade (mesma consulta da 4093 cobre o total e
por sexo). As antigas lacunas "acima da linha" e transferências
constitucionais foram resolvidas com o RTN do Tesouro (aba mensal 1.1).
