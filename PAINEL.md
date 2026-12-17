# O Painel de Conjuntura para iniciantes

Este guia explica, para quem está começando, do que o painel é feito e
como o arquivo `app.py` transforma dados de APIs oficiais em um site
interativo. Ele complementa o `README.md` (metodologia das tabelas) e o
`AGENTS.md` (regras para agentes de código).

Se você nunca programou, leia na ordem. Se já conhece Python, pule direto
para "Como o Streamlit funciona".

## 1. Do que o painel é feito

Ao abrir o painel (`streamlit run app.py`) você vê:

| Elemento | O que é | Onde nasce no código |
|---|---|---|
| Barra lateral (esquerda) | Data de referência, botão de atualizar dados e status do cache | bloco `with st.sidebar` em `app.py:80` |
| 8 abas | Uma por grupo de alunos (Atividade, Trabalho, Fiscal, Monetária, Externo, América Latina, Geopolítica) + a aba Relatório | lista `ABAS` em `app.py:45` e `st.tabs` em `app.py:123` |
| Tabelas (grades interativas) | As TABELAS FINAIS de cada grupo: linhas = categorias, colunas = últimos períodos + acumulados | loop `for tabela in tabelas` em `app.py:137`, exibidas com `AgGrid` |
| Gráficos | Linha (ex.: Selic), pizza (ex.: crédito por setor) ou barras (ex.: contribuição do IPCA), conforme cada tabela | `conju/viz.py` chamado em `app.py:151-168` |
| Observações | Legenda em letras miúdas sob cada tabela (fonte, natureza, ajustes) | `tabela.observacoes` em `app.py:149` |
| Aba Relatório | Envia todas as tabelas como contexto para um modelo de linguagem gerar um texto de conjuntura | `app.py:173-203` |

No total são 26 tabelas finais, alimentadas por 41 arquivos CSV no cache
(pasta `cache/`, uma subpasta por grupo).

## 2. Como rodar

```bash
python -m venv .venv && . .venv/bin/activate   # cria/entra no ambiente
pip install -r requirements.txt                # instala pandas, streamlit, plotly...

python -m conju baixar        # (opcional) baixa o cache de todos os grupos
streamlit run app.py          # abre o painel no navegador
```

Na primeira execução com cache vazio, o próprio painel baixa tudo
automaticamente (leva alguns minutos) e mostra o resumo na barra lateral.
Depois disso ele lê apenas os CSVs locais — as APIs só voltam a ser
chamadas quando você clica em "Atualizar dados (fontes oficiais)".

## 3. Como o Streamlit funciona

O Streamlit é diferente de um site comum: **não existe HTML escrito à mão**.
Você escreve um script Python comum e ele vira um site.

O ponto mais importante para entender:

> **O script inteiro roda de novo, de cima a baixo, toda vez que você
> interage** — clica num botão, muda uma data, digita um texto.

Isso parece desperdício, mas é o que torna o Streamlit simples: cada
interação redesenha a página com o estado novo. Para não refazer trabalho
pesado a cada clique, o Streamlit oferece duas ferramentas:

- **`@st.cache_data`** — guarda o resultado de uma função; se ela for
  chamada de novo com os mesmos argumentos, devolve o resultado guardado
  em vez de recalculá-lo. No painel, `_tabelas()` (app.py:72) usa
  `ttl=300`: o cálculo é refeito no máximo a cada 5 minutos.
- **`st.session_state`** — um "caderno" que sobrevive entre as execuções
  do script dentro da mesma sessão do navegador. O painel usa para lembrar
  que a primeira execução já aconteceu e qual foi o resumo do download
  (app.py:93).

Os widgets são chamadas de função que **devolvem o valor escolhido**:

```python
data_ref = st.date_input("Data de referência", value=...)  # devolve um datetime.date
if st.button("Gerar relatório"):                           # True só no clique
    ...
```

A ordem importa: o valor de um widget só existe a partir da linha em que
ele é criado. E o texto é desenhado na ordem em que as funções são
chamadas — como `print`, só que na página.

Os blocos `with` organizam a página em contêineres: `with st.sidebar:`
move tudo para a barra lateral; `with aba:` desenha dentro de uma aba
(criadas por `st.tabs([...])`, que devolve uma lista de abas na mesma
ordem dos rótulos).

## 4. Passeio pelo app.py

O arquivo tem ~200 linhas e 6 partes. É um bom primeiro arquivo para ler
porque não tem classe nem arquitetura sofisticada — só funções e o fluxo
de cima para baixo.

### Parte 1 — configuração da página (app.py:27-43)

`st.set_page_config` define título da aba do navegador, ícone e layout
largura total. O `st.markdown` logo abaixo injeta um pouquinho de CSS
(apenas para encolher espaçamentos); tudo o mais usa o visual padrão do
Streamlit.

### Parte 2 — a lista ABAS (app.py:45-54)

```python
ABAS = [("Atividade", "g1"), ("Trabalho", "g2"), ..., ("Relatório", None)]
```

É só uma lista de pares (rótulo na tela, sufixo interno). O sufixo vira
parte da `key` de cada grade para o Streamlit diferenciá-las. Para
renomear uma aba, mude o primeiro elemento aqui.

### Parte 3 — formatação em pt-BR (app.py:57-69)

`_numero_ptbr` converte `1234567.89` em `1.234.567,89` (ponto de milhar e
vírgula decimal — o padrão brasileiro). `_tabela_exibicao` aplica isso a
todas as colunas numéricas antes de mostrar. As tabelas ficam como texto
formatado; os cálculos continuam sendo feitos com os números originais.

### Parte 4 — `_tabelas`, o motor do painel (app.py:72-74)

```python
@st.cache_data(ttl=300, show_spinner=False)
def _tabelas(data_ref_iso: str) -> dict[str, list]:
    return tabelas_de_todos(pd.Timestamp(data_ref_iso))
```

Uma linha de lógica real: chama `tabelas_de_todos` (do pacote `conju`),
que lê o cache e devolve `{nome do grupo: [Tabela, Tabela, ...]}`. Como
está em cache, trocar a data de referência no primeiro clique é
instantâneo; o recálculo completo acontece no máximo a cada 5 minutos
(ou quando o botão de atualizar chama `_tabelas.clear()`, app.py:98/103).

### Parte 5 — barra lateral (app.py:80-116)

1. `st.date_input("Data de referência")` — todas as tabelas e gráficos
   usam só observações até essa data ("apenas o observado", sem inventar
   períodos futuros).
2. Primeira execução: se não existe nenhum CSV no cache, chama
   `baixar_tudo()` e guarda o resumo em `st.session_state`.
3. Botão "Atualizar dados" — refaz o download de todos os grupos e
   limpa o cache do `_tabelas`.
4. Resumo: verde se todas as tabelas desceram; amarelo com a lista das
   que falharam (falha numa fonte não derruba as outras).

### Parte 6 — as abas (app.py:118-168)

```python
abas = st.tabs([rotulo for rotulo, _ in ABAS])
for indice, aba in enumerate(abas[:-1]):   # [:-1] exclui a última (Relatório)
```

Dentro de cada aba, para cada `tabela` do grupo:

- `st.subheader(tabela.titulo)` — o título;
- `AgGrid(...)` — a tabela. O AgGrid (pacote `streamlit-aggrid`) é uma
  grade interativa: colunas redimensionáveis, rolagem, tema integrado ao
  Streamlit. O `GridOptionsBuilder` monta a configuração da grade a
  partir do DataFrame (app.py:139-148);
- observações em `st.caption` (miúdo cinza);
- **gráfico**, se a tabela tiver: o campo `tabela.grafico` diz o tipo
  (`"linha"`, `"pizza"` ou `"barras"`) e `tabela.base` guarda o histórico
  no formato longo que os gráficos precisam. A base é recortada até a
  data de referência antes de desenhar (app.py:151-153).

### A aba Relatório (app.py:173-203)

É o "bônus" do projeto: as TABELAS FINAIS são convertidas em Markdown
(`conju/relatorio.py`, função `contexto`) e enviadas como contexto de um
prompt para um endpoint compatível com a API da OpenAI. Os três campos
(URL base, modelo e chave) ficam num `st.expander` — a chave usa
`type="password"` e **existe só em memória**: não vai para arquivo,
cache ou log. O `try/except` em volta da chamada mostra um erro limpo
(ex.: sem chave, sem internet) em vez de derrubar o painel.

## 5. De onde vêm os dados (o pacote conju)

O `app.py` não fala com nenhuma API. Quem busca dados é o pacote `conju`:

```
python -m conju baixar          (ou o botão "Atualizar dados")
        |
        v
conju/dados.py    ->  SGS (BCB), SIDRA (IBGE), Ipeadata, Banco Mundial,
                      BIS, DBnomics — com retries e User-Agent próprio
        |
        v
cache/g1_*/.../*.csv   TABELA BASE (formato longo: periodo, indicador, valor)
        |
        v
conju/grupos/g*.py  tabelas(data_ref)   lê o cache e roda o fluxo do README:
                     TI1 (acumulado no ano) + TI2 (acumulado 12m) + TABELA
                     FINAL (formato largo, últimas observações)
        |
        v
app.py + conju/viz.py + conju/relatorio.py    (painel, gráficos, relatório)
```

Três detalhes que aparecem nas observações das tabelas:

- **Natureza da variável** — como acumular cada série:
  `fluxo` soma (ex.: balança comercial), `variacao` compõe taxas
  (ex.: IPCA mensal), `estoque` repete o valor do período (ex.: Selic,
  dívida/PIB). Está detalhado no `README.md`.
- **Frequência** — mensal (janela de 12) ou trimestral (janela de 4);
  define o rótulo das colunas (`out/2026`, `T3/2026`).
- **TABELA BASE vs TABELA FINAL** — a base é longa (uma linha por
  período/indicador), ideal para gráficos e acumulados; a final é larga
  (linhas = categorias, colunas = períodos), ideal para leitura — o
  formato das tabelas do Boletim 11 do GECEBR, referência do projeto.

## 6. Mexa sem medo

Coisas fáceis de tentar (o painel recarrega sozinho quando o arquivo
salva):

- **Renomear uma aba**: edite a lista `ABAS`.
- **Ver números crus**: comente a chamada de `_tabela_exibicao` dentro
  de `AgGrid` e passe `tabela.df` direto.
- **Mudar o gráfico de uma tabela**: no `conju/grupos/g*.py`, troque o
  argumento `grafico="linha"` por `"pizza"` ou `"barras"` (e garanta que
  a tabela tem `base=`).
- **Adicionar uma tabela nova**: crie o loader em `baixar()`, salve no
  cache com `salvar_cache`, monte a `Tabela(...)` em `tabelas()` — a aba
  correspondente passa a exibi-la sem tocar no `app.py`.
- **Quebrar tudo**: apague uma linha, veja o erro vermelho que o
  Streamlit mostra na própria página, desfaça (`git checkout -- app.py`).
  É o jeito mais rápido de aprender o que cada parte faz.

Para rodar os testes que protegem as transformações:
`.venv/bin/python -m pytest testes/`.
