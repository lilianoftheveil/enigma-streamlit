"""Interface do Enigma para Streamlit Community Cloud."""
import json
import logging
import base64
from io import BytesIO
from threading import Lock
import streamlit as st
from analises import ANALISES, CLASSES, LEXICAIS, analisar, ler_entrada

st.set_page_config(page_title="Enigma", page_icon="📚", layout="wide",
                   initial_sidebar_state="expanded")

DESCRICOES = {
    "Análise de Sentimento": "Classifique a tonalidade geral do texto e observe as proporções positiva, neutra e negativa, usando o SentiLex.",
    "Substantivos": "Identifique os 20 substantivos com mais ocorrências, segundo o classificador Mac-Morpho.",
    "Adjetivos": "Identifique os 20 adjetivos com mais ocorrências, segundo o classificador Mac-Morpho.",
    "Pronomes": "Identifique os 20 pronomes com mais ocorrências, segundo o classificador Mac-Morpho.",
    "Verbos": "Identifique os 20 verbos com mais ocorrências, segundo o classificador Mac-Morpho.",
    "Advérbios": "Identifique os 20 advérbios com mais ocorrências, segundo o classificador Mac-Morpho.",
    "Coleman-Liau Index": "Calcule o índice de Coleman-Liau e confira as contagens de letras, palavras e sentenças.",
    "Diversidade lexical": "Calcule a razão entre palavras únicas e o total de palavras.",
    "Densidade lexical": "Calcule a razão entre palavras de conteúdo e o total de palavras.",
    "Sofisticação lexical": "Calcule o índice de sofisticação lexical conforme a fórmula implementada originalmente no Enigma.",
}

ROTULOS = {
    "grade": "Índice de legibilidade",
    "numero_letras": "Número de letras",
    "numero_palavras": "Número total de palavras",
    "numero_sentencas": "Número de sentenças",
    "numero_unicas": "Número de palavras únicas",
    "diversidade_lexical": "Diversidade lexical",
    "numero_semantico": "Número de palavras de conteúdo",
    "densidade_lexical": "Densidade lexical",
    "numero_funcionais": "Palavras funcionais únicas",
    "numero_semantico_unico": "Palavras de conteúdo únicas",
    "sofisticacao_lexical": "Sofisticação lexical",
}

# Renderização estática (PNG) em alta resolução, sem redimensionamento no navegador.
DPI_GRAFICOS = 600
# Os cálculos linguísticos e as chaves dos resultados permanecem inalterados.
@st.cache_resource(show_spinner=False)
def _grafico_lock():
    return Lock()


def gerar_grafico(analise, chave, resultado):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.ticker import MaxNLocator

    azul = "#0E2F73"
    cinza = "#DCE6EF"

    def preparar(ax):
        ax.set_axisbelow(True)
        for lado in ("top", "right", "left", "bottom"):
            ax.spines[lado].set_visible(False)
        ax.tick_params(axis="both", length=0, labelcolor="#243746", labelsize=10)

    def barras_horizontais(titulo, nomes, valores, eixo):
        fig = Figure(figsize=(7.1, max(2.8, 1.55 + 0.40 * len(nomes))),
                     layout="constrained", facecolor="white")
        ax = fig.subplots()
        preparar(ax)
        posicoes = range(len(nomes))
        barras = ax.barh(posicoes, valores, color=azul, height=0.62)
        # O rótulo original completo continua disponível na tabela e no JSON.
        rotulos = [nome if len(nome) <= 35 else nome[:32] + "…" for nome in nomes]
        ax.set_yticks(list(posicoes), rotulos)
        for tick in ax.get_yticklabels():
            tick.set_parse_math(False)
        ax.invert_yaxis()
        maior = max(valores, default=0)
        ax.set_xlim(0, max(1, maior * 1.24))
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.bar_label(barras, padding=4, color="#243746", fontsize=9)
        ax.grid(axis="x", color=cinza, linewidth=0.8)
        ax.set_xlabel(eixo, color="#243746")
        ax.set_title(titulo, loc="left", fontsize=14, fontweight="bold", color=azul, pad=12)
        return fig

    # Matplotlib é chamado apenas depois de uma análise e protegido para sessões simultâneas.
    with _grafico_lock():
        if analise == "Análise de Sentimento":
            fig = Figure(figsize=(7.1, 4.1), layout="constrained", facecolor="white")
            ax = fig.subplots()
            preparar(ax)
            nomes = ["Positivo", "Neutro", "Negativo"]
            valores = [resultado["positivo"], resultado["neutro"], resultado["negativo"]]
            barras = ax.bar(nomes, valores, color=azul, width=0.58)
            ax.bar_label(barras, labels=[f"{v}%" for v in valores], padding=5,
                         color="#243746", fontsize=12, fontweight="bold")
            ax.set_ylim(0, 112)
            ax.set_yticks([0, 25, 50, 75, 100])
            ax.set_ylabel("Porcentagem (%)", color="#243746")
            ax.grid(axis="y", color=cinza, linewidth=0.8)
            ax.set_title("Análise de Sentimento", loc="left", fontsize=15,
                         fontweight="bold", color=azul, pad=12)
        elif analise in CLASSES:
            pares = resultado[chave]
            if not pares:
                return None
            fig = barras_horizontais(f"Frequência — {analise.lower()}", list(pares),
                                    list(pares.values()), "Ocorrências")
        elif analise == "Coleman-Liau Index":
            fig = barras_horizontais("Contagens do texto",
                                    ["Letras", "Palavras", "Sentenças"],
                                    [resultado["numero_letras"], resultado["numero_palavras"],
                                     resultado["numero_sentencas"]], "Contagem")
        elif analise in LEXICAIS:
            indice = resultado[f"{chave}_lexical"]
            fig = Figure(figsize=(7.1, 2.45), layout="constrained", facecolor="white")
            ax = fig.subplots()
            preparar(ax)
            ax.barh([0], [1], color=cinza, height=0.44)
            ax.barh([0], [indice], color=azul, height=0.44)
            ax.set_xlim(0, 1)
            ax.set_ylim(-0.55, 0.75)
            ax.set_yticks([])
            ax.set_xticks([0, 0.25, 0.5, 0.75, 1],
                          ["0", "0,25", "0,50", "0,75", "1"])
            ax.text(indice, 0.29, f"{indice:.4f}".replace(".", ","),
                    ha="right" if indice >= 0.85 else "left", va="bottom",
                    fontsize=12, fontweight="bold", color=azul)
            ax.set_xlabel("Escala de 0 a 1", color="#243746")
            ax.set_title(analise, loc="left", fontsize=14, fontweight="bold", color=azul)
        else:
            return None

        # Renderiza diretamente a partir da figura (não amplia uma imagem menor).
        with BytesIO() as buffer:
            FigureCanvasAgg(fig)
            try:
                fig.savefig(buffer, format="png", dpi=DPI_GRAFICOS, facecolor="white",
                            bbox_inches="tight", pad_inches=0.12)
                return buffer.getvalue()
            finally:
                # Libera a memória da figura de alta resolução após a exportação.
                fig.clear()
                fig.set_canvas(None)


def gerar_grafico_sentimento_alternativo(resultado):
    """PNG de contingência usando Pillow, que já acompanha o Streamlit."""
    from PIL import Image, ImageDraw, ImageFont

    escala = DPI_GRAFICOS / 240
    px = lambda n: round(n * escala)
    largura, altura = px(1440), px(900)
    imagem = Image.new("RGB", (largura, altura), "white")
    d = ImageDraw.Draw(imagem)
    azul, texto, grade = "#0E2F73", "#243746", "#DCE6EF"
    fonte = ImageFont.load_default(size=px(33))
    fonte_titulo = ImageFont.load_default(size=px(52))
    fonte_valor = ImageFont.load_default(size=px(42))
    x0, x1, y0, y1 = px(133), largura - px(55), px(255), altura - px(155)
    d.text((x0, px(45)), "Sentimento do texto", font=fonte_titulo, fill=azul)
    d.text((x0, px(120)), "Porcentagem (%)", font=fonte, fill=texto)
    for valor in (0, 25, 50, 75, 100):
        y = y1 - (y1 - y0) * valor / 100
        d.line((x0, y, x1, y), fill=grade, width=px(3))
        d.text((x0 - px(20), y), str(valor), font=fonte, fill=texto, anchor="rm")

    nomes = ("Positivo", "Neutro", "Negativo")
    valores = (resultado["positivo"], resultado["neutro"], resultado["negativo"])
    passo = (x1 - x0) / 3
    for i, (nome, valor) in enumerate(zip(nomes, valores)):
        cx = x0 + (i + 0.5) * passo
        metade = passo * 0.30
        y = y1 - (y1 - y0) * valor / 100
        if valor > 0:
            d.rectangle((cx - metade, y, cx + metade, y1), fill=azul)
        d.text((cx, y - px(16)), f"{valor}%", font=fonte_valor, fill=texto, anchor="mb")
        d.text((cx, y1 + px(42)), nome, font=fonte, fill=texto, anchor="mt")

    buffer = BytesIO()
    imagem.save(buffer, format="PNG", dpi=(DPI_GRAFICOS, DPI_GRAFICOS))
    return buffer.getvalue()


def exibir_grafico(analise, chave, resultado):
    """Exibe a imagem no resultado e conserva seu PNG para download."""
    try:
        # Nova chave de cache evita reaproveitar um gráfico antigo de outra revisão.
        chave_grafico = f"grafico_png_{DPI_GRAFICOS}dpi_{chave}"
        if chave_grafico not in st.session_state:
            if analise == "Análise de Sentimento":
                try:
                    grafico = gerar_grafico(analise, chave, resultado)
                except Exception:
                    # Mesmo que Matplotlib não esteja instalado, o sentimento tem gráfico.
                    grafico = gerar_grafico_sentimento_alternativo(resultado)
            else:
                grafico = gerar_grafico(analise, chave, resultado)
            st.session_state[chave_grafico] = grafico
        grafico = st.session_state[chave_grafico]
        if grafico:
            # Uma URL de dados PNG conserva os pixels originais; st.image com bytes
            # pode reduzir automaticamente a imagem para a largura da prévia.
            imagem_url = "data:image/png;base64," + base64.b64encode(grafico).decode("ascii")
            st.image(imagem_url, width="stretch")
            st.download_button(f"Baixar gráfico (PNG — {DPI_GRAFICOS} DPI)", data=grafico,
                               file_name=f"grafico_{chave}_{DPI_GRAFICOS}dpi.png", mime="image/png",
                               key=f"download_grafico_{chave}", use_container_width=True)
    except Exception as exc:
        logging.getLogger("enigma").error("Falha no gráfico %s (%s)", chave, type(exc).__name__)
        # Última alternativa visual para a análise de sentimento.
        if analise == "Análise de Sentimento":
            st.bar_chart({"Sentimento": ["Positivo", "Neutro", "Negativo"],
                          "Porcentagem": [resultado["positivo"], resultado["neutro"], resultado["negativo"]]},
                         x="Sentimento", y="Porcentagem", color="#0E2F73")
        else:
            st.warning("Não foi possível gerar a imagem do gráfico. Os valores e o JSON continuam disponíveis.")


with st.sidebar:
    st.title("Enigma")
    categoria = st.radio("Navegação", ("Sobre o App", "Análise de Sentimento",
                        "Classes de Palavras", "Coleman-Liau Index",
                        "Índices Lexicais e Sintáticos"), key="categoria")
    if categoria == "Classes de Palavras":
        analise = st.radio("Classe de palavras", CLASSES, key="classe")
    elif categoria == "Índices Lexicais e Sintáticos":
        analise = st.radio("Índice", LEXICAIS, key="indice")
    else:
        analise = categoria
    st.divider()
    st.markdown("**Desenvolvido por:** Lilian Carvalho de Oliveira")
    st.markdown("**Contato:** [lilianoftheveil@gmail.com](mailto:lilianoftheveil@gmail.com)")
    st.markdown("[Currículo Lattes](http://lattes.cnpq.br/2170886883377451)")

def mostrar_sobre():
    st.title("Enigma")
    st.markdown(
        "Ferramenta de análise linguística computacional de textos em português, "
        "destinada à investigação de polaridade, distribuição das classes de palavras, "
        "legibilidade, diversidade, densidade e sofisticação lexical."
    )
    st.subheader("Como utilizar")
    st.markdown(
        "Selecione uma função no menu lateral, digite ou cole um texto ou carregue um "
        "arquivo TXT em UTF-8 (até 5 MB) e clique em **Processar**. "
        "Os resultados podem ser exportados em JSON e os gráficos em PNG."
    )

    st.divider()
    st.header("Análise de Sentimento")
    st.markdown("""
A análise de sentimento identifica a **polaridade lexical** de um texto: positiva, neutra ou negativa. O Enigma utiliza o **SentiLex-PT**, um léxico de polaridades para a língua portuguesa, e não um modelo generativo.

**Critério adotado no Enigma**

- O texto é dividido em ocorrências de palavras por meio da expressão regular `\\w+`. Cada ocorrência é consultada no dicionário de polaridades. A consulta é literal, inclusive quanto a maiúsculas e minúsculas.
- A polaridade de uma entrada pode ser positiva (+1), negativa (−1) ou neutra (0). Quando há duas polaridades registradas, o script utiliza a média das duas, podendo obter também +0,5 ou −0,5.
- O sentimento geral é definido pelo sinal da soma das polaridades de todas as ocorrências reconhecidas: resultado maior que zero = positivo; igual a zero = neutro; menor que zero = negativo.
- As porcentagens indicam a proporção de ocorrências positivas (+1 ou +0,5), neutras (0) e negativas (−1 ou −0,5) entre as ocorrências identificadas no léxico. A repetição de uma palavra é contabilizada a cada ocorrência.
""")
    st.latex(r"P_{c}=\frac{n_{c}}{N_{\mathrm{reconhecidas}}}\times100")
    st.caption("P_c: porcentagem de uma categoria; n_c: número de ocorrências dessa categoria; N_reconhecidas: total de ocorrências encontradas no SentiLex.")
    st.markdown("""
**Interpretação do resultado.** O gráfico apresenta as três porcentagens, e o sentimento geral informa a direção da soma ponderada de polaridades. O arredondamento inteiro pode fazer com que a soma das porcentagens seja ligeiramente diferente de 100%. Quando não há ocorrências positivas nem negativas, inclusive quando nenhuma palavra é reconhecida pelo léxico, o script retorna 100% de neutralidade. Portanto, essa saída não comprova por si só que o texto inteiro seja semanticamente neutro.

O método é lexical: não interpreta automaticamente ironia, sarcasmo, negações compostas ou mudanças de sentido dependentes do contexto. O resultado deve ser lido como um indicador da polaridade das ocorrências reconhecidas.
""")

    st.divider()
    st.header("Classes de Palavras")
    st.markdown("""
Este conjunto de funções identifica a frequência de cinco classes gramaticais. O texto é convertido em minúsculas, segmentado com o tokenizador de português do NLTK e etiquetado por um classificador treinado com os primeiros 90% das sentenças do corpus **Mac-Morpho**, composto por textos jornalísticos do português brasileiro.

O modelo utiliza uma cadeia de etiquetadores de bigramas e unigramas, com a etiqueta padrão `N` como último recurso. Para cada classe selecionada, o Enigma filtra as etiquetas abaixo e apresenta até 20 formas com maior frequência, preservando suas contagens.
""")
    st.markdown("""
| Função | O que identifica | Etiquetas aceitas no script |
|---|---|---|
| Substantivos | Formas que nomeiam seres, objetos, lugares ou conceitos. | `N` ou prefixo `N-`; exclui as pontuações previstas no script. |
| Adjetivos | Formas que atribuem propriedades ou qualificações. | `ADJ` ou prefixo `ADJ-`. |
| Pronomes | Formas que substituem ou acompanham nomes e expressam referência. | `PROPESS`, `PROSUB`, `PROADJ`, `PRON`, `PRO-KS`, `PRO-KS-REL`. |
| Verbos | Formas que exprimem ações, estados, processos ou acontecimentos. | `V` ou prefixo `V-`. |
| Advérbios | Formas que modificam verbos, adjetivos ou outros elementos, expressando circunstâncias. | `ADV`. |
""")
    st.caption("A classificação é automática e depende das etiquetas do modelo. As contagens são de formas de superfície (não há lematização), e o resultado não equivale a uma anotação gramatical revisada por especialistas.")

    st.divider()
    st.header("Coleman-Liau Index — índice de legibilidade")
    st.markdown("""
O **Índice de Coleman-Liau**, proposto por Meri Coleman e T. L. Liau (1975), estima a dificuldade de leitura de um texto com base no comprimento médio das palavras e na quantidade de sentenças. Diferentemente de índices que contam sílabas, utiliza letras e sentenças por 100 palavras. Palavras mais longas e sentenças mais extensas tendem a aumentar o índice.

A medida original foi concebida como uma estimativa do nível de escolaridade necessário para a leitura, em referência ao sistema educacional dos Estados Unidos. No Enigma, ela é utilizada como um indicador aproximado de legibilidade de textos em português; não é uma equivalência validada com os anos escolares brasileiros ou portugueses.
""")
    st.markdown("**Como o Enigma calcula o índice**")
    st.latex(r"L=\frac{\text{letras}}{\text{palavras}}\times100\qquad S=\frac{\text{sentenças}}{\text{palavras}}\times100")
    st.latex(r"CLI=0{,}0588L-0{,}296S-15{,}8")
    st.markdown("""
O resultado é arredondado para um número inteiro. O script utiliza os seguintes critérios de contagem:

- **Letras:** caracteres alfabéticos identificados por `isalpha()`, inclusive letras acentuadas.
- **Palavras:** número de espaços simples no texto mais um. Trata-se de uma aproximação, não de uma tokenização linguística: espaços consecutivos e quebras de linha podem afetar essa estimativa.
- **Sentenças:** soma das ocorrências dos sinais de pontuação `.`, `!` e `?`. Cada ponto de uma sequência de reticências é contado separadamente; abreviações também podem afetar a contagem.

**Exemplo:** um texto com 480 letras, 100 palavras e 5 sentenças tem L = 480 e S = 5. O índice calculado é 10,944, arredondado para **11**.
""")
    st.markdown("**Notas possíveis e interpretação**")
    st.markdown("""
| Nota retornada | Legibilidade — interpretação indicativa |
|---|---|
| Pre-escolar (índice arredondado menor que 1) | Muito simples, abaixo do primeiro nível. |
| 1 a 5 | Muito fácil de ler. |
| 6 | Fácil de ler. |
| 7 | Relativamente fácil; faixa de transição para a dificuldade média. |
| 8 a 10 | Dificuldade média. |
| 11 a 12 | Relativamente difícil. |
| 13 a 16 | Difícil, associado a maior exigência de leitura. |
| 16+ (índice arredondado maior que 16) | Extremamente difícil. |
""")
    st.caption(
        "O script retorna todos os inteiros de 1 a 16, além das categorias «Pre-escolar» e «16+». "
        "As faixas são as referências interpretativas do Enigma: a descrição original incluía 7 tanto em "
        "«relativamente fácil» quanto em «médio»; aqui ele é apresentado como nível de transição. "
        "Uma nota mais alta não significa necessariamente melhor qualidade textual. O cálculo não avalia diretamente o significado nem a estrutura sintática das orações."
    )

    st.divider()
    st.header("Índices Lexicais e Sintáticos")
    st.markdown("""
Nesta seção, o Enigma calcula três indicadores quantitativos — **diversidade lexical, densidade lexical e sofisticação lexical** — em escala de **0 a 1**. Eles permitem descrever o vocabulário e a proporção de ocorrências de conteúdo e função. Embora a seção se chame “Índices Lexicais e Sintáticos”, as três medidas implementadas são índices lexicais: não realizam análise de dependências sintáticas nem medem diretamente a complexidade de orações.

**Preparação comum do texto.** Os três scripts convertem o texto em minúsculas, removem os sinais de pontuação da lista ASCII `string.punctuation` e segmentam o resultado por espaços em branco (`split()`). Não há lematização: formas como *livro* e *livros* são consideradas tipos distintos.

- **Token (ocorrência):** cada posição de palavra após essa preparação. Uma palavra repetida é contada novamente.
- **Tipo (forma única):** cada forma diferente, contabilizada apenas uma vez, independentemente do número de repetições.
""")
    st.subheader("Palavras funcionais e palavras de conteúdo")
    st.markdown("""
**Palavras funcionais** são unidades cujo papel predominante é gramatical, relacional ou discursivo, organizando a construção do enunciado. Por exemplo, artigos, preposições, pronomes e conjunções.

**Critério adotado no Enigma:** os scripts de densidade e sofisticação utilizam uma lista fixa de palavras funcionais definida manualmente, chamada `stopwords_pt`. Uma ocorrência é considerada funcional se sua forma, após a preparação do texto, estiver exatamente nessa lista. Entre as categorias contempladas estão:
""")
    st.markdown("""
| Categoria prevista na lista | Exemplos presentes no script |
|---|---|
| Artigos | o, a, os, as, um, uma |
| Preposições e contrações | de, em, para, com, do, da, ao |
| Pronomes e formas referenciais | eu, você, ele, nós, seu, este, quem |
| Conjunções e conectores | e, ou, mas, porque, portanto, embora |
| Advérbios selecionados e marcadores funcionais | aqui, agora, sempre, hoje, não, também |
""")
    st.markdown("""
**Palavras de conteúdo** são normalmente unidades com maior carga semântica, que exprimem entidades, propriedades, processos e circunstâncias, como substantivos (*menina*, *livro*), verbos (*ler*, *estudar*), adjetivos (*bonito*, *relevante*) e certos advérbios (*rapidamente*).

**Critério adotado no Enigma:** todo token que não estiver na lista `stopwords_pt` é contabilizado como palavra de conteúdo. Portanto, a divisão é operacional e baseada na presença ou ausência na lista, e não na classe gramatical contextual atribuída pelo Mac-Morpho. Numerais, formas desconhecidas e palavras funcionais ausentes da lista também podem ser contabilizados como conteúdo. Algumas entradas são locuções de várias palavras, mas o script faz a comparação token a token; essas locuções não são reconhecidas como unidades compostas.
""")
    with st.expander("Consultar a lista de palavras funcionais adotada no script"):
        from densidade import stopwords_pt
        st.caption(f"{len(stopwords_pt)} entradas distintas na lista original, apresentadas em ordem alfabética.")
        st.dataframe({"Entradas de stopwords_pt": sorted(stopwords_pt, key=str.casefold)},
                     hide_index=True, use_container_width=True, height=320)

    st.subheader("Diversidade lexical")
    st.markdown("""
Avalia a variedade das formas utilizadas no texto em relação ao número total de ocorrências, por meio da razão tipo/token (TTR, *type-token ratio*).
""")
    st.latex(r"\text{Diversidade lexical}=\frac{V}{N}")
    st.markdown("""
- **V:** número total de tipos (formas únicas).
- **N:** número total de tokens (ocorrências).
- **Interpretação:** valores próximos de 0 indicam maior repetição em relação ao total; valores próximos de 1 indicam maior variedade. O valor 1 significa que nenhuma forma se repete.
""")
    st.caption("A diversidade é sensível ao tamanho do texto; compare preferencialmente amostras de extensão semelhante.")

    st.subheader("Densidade lexical")
    st.markdown("Mede a proporção de ocorrências classificadas como palavras de conteúdo, conforme a lista funcional adotada pelo Enigma.")
    st.latex(r"\text{Densidade lexical}=\frac{C}{N}")
    st.markdown("""
- **C:** número de ocorrências de palavras de conteúdo (fora de `stopwords_pt`), contando repetições.
- **N:** número total de tokens.
- **Interpretação:** valores próximos de 0 indicam predomínio de formas funcionais; próximos de 1, predomínio de formas contabilizadas como conteúdo. Um valor de 0,70 significa que 70% dos tokens foram considerados de conteúdo segundo o critério do script.
""")

    st.subheader("Sofisticação lexical")
    st.markdown("""
Na implementação original do Enigma, este índice considera a quantidade de formas funcionais únicas e de formas de conteúdo únicas em relação ao total de ocorrências.
""")
    st.latex(r"\text{Sofisticação lexical}=\frac{V_f+V_c}{N}")
    st.markdown("""
- **V_f:** número de tipos funcionais únicos (presentes em `stopwords_pt`).
- **V_c:** número de tipos de conteúdo únicos (ausentes da lista).
- **N:** número total de tokens.
- **Interpretação:** quanto mais próximo de 1, maior a proporção de formas distintas em relação ao total de ocorrências; valores próximos de 0 indicam maior repetição.
""")
    st.info("Particularidade metodológica: como todo tipo pertence a um dos dois grupos, V_f + V_c é igual a V. No script atual, a sofisticação lexical coincide numericamente com a diversidade lexical. Essa definição operacional não mede, por exemplo, a raridade, a frequência em um corpus de referência ou a complexidade do vocabulário. A fórmula original foi preservada.")
    st.markdown("""
**Exemplo dos três índices.** No texto *A menina lê livros e lê poemas*, há 7 tokens, 6 tipos, 5 ocorrências de conteúdo, 2 tipos funcionais e 4 tipos de conteúdo. Assim:
""")
    st.markdown("""
| Índice | Cálculo | Resultado |
|---|---|---:|
| Diversidade | 6 / 7 | 0,8571 |
| Densidade | 5 / 7 | 0,7143 |
| Sofisticação | (2 + 4) / 7 | 0,8571 |
""")
    st.caption("Os três scripts arredondam os índices para quatro casas decimais. Quando, após a preparação, não há tokens, retornam 0 para evitar divisão por zero. Os valores descrevem propriedades do texto segundo as regras implementadas, não constituindo, isoladamente, uma medida de qualidade da escrita.")

    st.divider()
    st.subheader("Referências e recursos")
    st.markdown("""
- Coleman, M.; Liau, T. L. (1975). *A computer readability formula designed for machine scoring*. Journal of Applied Psychology, 60(2), 283–284. [DOI: 10.1037/h0076540](https://doi.org/10.1037/h0076540).
- [SentiLex-PT — descrição e documentação do léxico de polaridades](https://b2share.eudat.eu/records/cbyr7-dkf18).
- [NLTK — documentação do corpus Mac-Morpho para português](https://www.nltk.org/howto/portuguese_en.html).
- Critérios de classificação funcional e fórmulas específicas de diversidade, densidade e sofisticação: implementação original do Enigma, de Lilian Carvalho de Oliveira.
""")


if analise == "Sobre o App":
    mostrar_sobre()
    st.stop()

st.title(analise)
st.markdown(DESCRICOES[analise])
chave = ANALISES[analise][0]
esquerda, direita = st.columns([1, 1], gap="large")

with esquerda:
    st.subheader("Texto para análise")
    with st.form(key=f"form_{chave}"):
        arquivo = st.file_uploader("Carregue um arquivo de texto (TXT, UTF-8)", type=["txt"],
                                   key=f"arquivo_{chave}", help="Limite de 5 MB.")
        digitado = st.text_area("Ou digite seu texto", height=300, key=f"texto_{chave}",
                                 placeholder="Digite ou cole o texto aqui…")
        st.caption("Se houver um arquivo carregado, ele terá prioridade sobre o texto digitado.")
        processar = st.form_submit_button("Processar", type="primary", use_container_width=True)

if processar:
    st.session_state.pop(f"resultado_{chave}", None)
    st.session_state.pop(f"grafico_{chave}", None)
    st.session_state.pop(f"grafico_png_{chave}", None)
    st.session_state.pop(f"grafico_png_{DPI_GRAFICOS}dpi_{chave}", None)
    try:
        texto = ler_entrada(digitado, arquivo.getvalue() if arquivo is not None else None)
        aviso = ("Processando. No primeiro uso, os dados de tokenização podem precisar ser instalados."
                 if analise in CLASSES else "Processando texto…")
        with esquerda, st.spinner(aviso):
            resultado = analisar(analise, texto)
        st.session_state[f"resultado_{chave}"] = resultado
    except ValueError as exc:
        with esquerda:
            st.error(str(exc))
    except Exception as exc:
        # Não registrar textos de usuários ou caminhos fornecidos por visitantes.
        logging.getLogger("enigma").error("Falha na análise %s (%s)", chave, type(exc).__name__)
        with esquerda:
            st.error("Não foi possível concluir a análise. Tente novamente. Se for a primeira análise gramatical, verifique se os dados NLTK foram disponibilizados no servidor.")

with direita:
    st.subheader("Resultado")
    resultado = st.session_state.get(f"resultado_{chave}")
    if resultado is None:
        st.info("O resultado aparecerá aqui após o processamento.")
    else:
        st.caption("Resultado do último processamento.")
        if analise == "Análise de Sentimento":
            st.markdown(f"**Sentimento geral:** {resultado['geral']}")
            cols = st.columns(3)
            for col, categoria, k in zip(cols, ["Positivo", "Neutro", "Negativo"],
                                         ["positivo", "neutro", "negativo"]):
                col.metric(categoria, f"{resultado[k]}%")
            exibir_grafico(analise, chave, resultado)
        elif analise in CLASSES:
            pares = resultado[chave]
            if pares:
                st.dataframe({"Palavra": list(pares), "Ocorrências": list(pares.values())},
                             hide_index=True, use_container_width=True)
            else:
                st.info("Nenhuma ocorrência desta classe foi identificada.")
        else:
            for k, valor in resultado.items():
                st.metric(ROTULOS.get(k, k), valor)
        if analise != "Análise de Sentimento":
            exibir_grafico(analise, chave, resultado)
        st.download_button("Baixar JSON", data=json.dumps(resultado, ensure_ascii=False, indent=4),
                           file_name=f"resultado_{chave}.json", mime="application/json",
                           key=f"download_{chave}", use_container_width=True)
