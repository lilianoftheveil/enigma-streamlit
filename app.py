"""Interface do Enigma para Streamlit Community Cloud."""
import json
import logging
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

# Renderização estática (PNG) independente da biblioteca gráfica do navegador.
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

        buffer = BytesIO()
        FigureCanvasAgg(fig)
        fig.savefig(buffer, format="png", dpi=240, facecolor="white",
                    bbox_inches="tight", pad_inches=0.12)
        return buffer.getvalue()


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

if analise == "Sobre o App":
    st.title("Enigma")
    st.markdown("Ferramenta de análise linguística de textos em português.")
    st.subheader("Como utilizar")
    st.markdown("Escolha uma funcionalidade no menu lateral, digite um texto ou carregue um arquivo TXT em UTF-8 e clique em **Processar**. Os resultados podem ser baixados em JSON e os gráficos em PNG.")
    a, b = st.columns(2)
    with a:
        st.markdown("#### Análise de Sentimento")
        st.markdown(DESCRICOES["Análise de Sentimento"])
        st.markdown("#### Classes de Palavras")
        st.markdown("Frequência de substantivos, adjetivos, pronomes, verbos e advérbios.")
    with b:
        st.markdown("#### Coleman-Liau Index")
        st.markdown(DESCRICOES["Coleman-Liau Index"])
        st.markdown("#### Índices Lexicais e Sintáticos")
        st.markdown("Diversidade, densidade e sofisticação lexical.")
    with st.expander("Referência de interpretação do índice Coleman-Liau"):
        st.markdown("Até 5: muito fácil; 6: fácil; 7: relativamente fácil; 7–10: médio; 11–12: relativamente difícil; 13–16: difícil; acima de 16: extremamente difícil. Faixas indicativas apresentadas no app original; o nível 7 aparece em duas faixas.")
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
        try:
            if f"grafico_{chave}" not in st.session_state:
                st.session_state[f"grafico_{chave}"] = gerar_grafico(analise, chave, resultado)
            grafico = st.session_state[f"grafico_{chave}"]
            if grafico:
                st.image(grafico, use_container_width=True)
                st.download_button("Baixar gráfico (PNG)", data=grafico,
                                   file_name=f"grafico_{chave}.png", mime="image/png",
                                   key=f"download_grafico_{chave}", use_container_width=True)
        except Exception as exc:
            logging.getLogger("enigma").error("Falha no gráfico %s (%s)", chave, type(exc).__name__)
            st.warning("Não foi possível gerar a imagem do gráfico. Os valores e o JSON continuam disponíveis.")
        st.download_button("Baixar JSON", data=json.dumps(resultado, ensure_ascii=False, indent=4),
                           file_name=f"resultado_{chave}.json", mime="application/json",
                           key=f"download_{chave}", use_container_width=True)
