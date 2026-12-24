"""Classes de palavras: um único modelo NLTK, carregado somente quando necessário."""
import json
import gzip
import os
from collections import Counter
from functools import lru_cache
from pathlib import Path
from threading import Lock

PONTUACOES = frozenset(["<blank>", ".", ",", ":", ";", "...", "?", "!", "—", "--",
                        '"', "(", ")", "'", "/", "*", "_", "%", "$", "&", "=", "+",
                        "<", ">", "~", "…"])
PRONOMES = frozenset(["PROPESS", "PROSUB", "PROADJ", "PRON", "PRO-KS", "PRO-KS-REL"])
_lock = Lock()
MODELO = Path(__file__).resolve().with_name("modelo_mac_morpho.json.gz")


def preparar_dados(incluir_corpus=False):
    """Usa os recursos oficiais NLTK instalados; baixa apenas os que faltarem."""
    import nltk
    # Pode ser substituído por diretório provisionado na hospedagem.
    pasta = Path(os.environ.get("ENIGMA_NLTK_DATA", Path.home() / "nltk_data"))
    pasta.mkdir(parents=True, exist_ok=True)
    if str(pasta) not in nltk.data.path:
        nltk.data.path.insert(0, str(pasta))
    recursos = [("punkt_tab", ("tokenizers/punkt_tab/portuguese/",))]
    if incluir_corpus:
        recursos.insert(0, ("mac_morpho", ("corpora/mac_morpho", "corpora/mac_morpho.zip")))
    for pacote, caminhos in recursos:
        for caminho in caminhos:
            try:
                nltk.data.find(caminho)
                break
            except LookupError:
                continue
        else:
            if not nltk.download(pacote, download_dir=str(pasta), quiet=True, raise_on_error=True):
                raise RuntimeError(f"Não foi possível instalar o recurso NLTK: {pacote}.")


def _treinar():
    import nltk
    from nltk.corpus import mac_morpho
    preparar_dados(incluir_corpus=True)
    tagged_sents = mac_morpho.tagged_sents()
    # Mesma divisão e mesma cadeia de fallback dos cinco scripts originais.
    train_data = tagged_sents[:int(0.9 * len(tagged_sents))]
    default_tagger = nltk.DefaultTagger("N")
    unigram_tagger = nltk.UnigramTagger(train_data, backoff=default_tagger)
    return nltk.BigramTagger(train_data, backoff=unigram_tagger)


def salvar_modelo(tagger, caminho=MODELO):
    """Serializa apenas as tabelas aprendidas; não inclui textos do corpus nem pickle."""
    import nltk
    dados = {
        "formato": 1,
        "nltk": nltk.__version__,
        "corpus": "mac_morpho",
        "fracao_treino": 0.9,
        "default": "N",
        "unigram": tagger.backoff._context_to_tag,
        "bigram": [[list(ctx), word, tag] for (ctx, word), tag in tagger._context_to_tag.items()],
    }
    with gzip.open(caminho, "wt", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))


def ler_modelo(caminho=MODELO):
    import nltk
    with gzip.open(caminho, "rt", encoding="utf-8") as f:
        dados = json.load(f)
    if dados.get("formato") != 1 or dados.get("nltk") != nltk.__version__:
        raise ValueError("Modelo incompatível com a versão instalada do NLTK.")
    base = nltk.DefaultTagger(dados["default"])
    uni = nltk.UnigramTagger(model=dados["unigram"], backoff=base)
    bi = {(tuple(ctx), word): tag for ctx, word, tag in dados["bigram"]}
    return nltk.BigramTagger(model=bi, backoff=uni)


@lru_cache(maxsize=1)
def _carregar():
    preparar_dados()
    if MODELO.is_file():
        return ler_modelo()
    # Mantém o treinamento original como alternativa se o modelo não foi incluído.
    return _treinar()


def classificar(texto):
    from nltk.tokenize import word_tokenize
    with _lock:
        tagger = _carregar()
    words = word_tokenize(texto.lower(), language="portuguese")
    return tagger.tag(words)


def contar_classes(tagged_words, classe):
    def incluir(word, tag):
        if classe == "substantivos":
            return word not in PONTUACOES and (tag == "N" or tag.startswith("N-"))
        if classe == "adjetivos":
            return tag == "ADJ" or tag.startswith("ADJ-")
        if classe == "pronomes":
            return tag in PRONOMES
        if classe == "verbos":
            return tag == "V" or tag.startswith("V-")
        if classe == "adverbios":
            return tag == "ADV"
        raise ValueError(f"Classe inválida: {classe}")
    return dict(Counter(word for word, tag in tagged_words if incluir(word, tag)).most_common(20))


def _processar(texto, classe):
    return json.dumps({classe: contar_classes(classificar(texto), classe)}, ensure_ascii=False, indent=4)


def processar_subs(texto):
    return _processar(texto, "substantivos")


def processar_adj(texto):
    return _processar(texto, "adjetivos")


def processar_pron(texto):
    return _processar(texto, "pronomes")


def processar_verb(texto):
    return _processar(texto, "verbos")


def processar_adv(texto):
    return _processar(texto, "adverbios")


if __name__ == "__main__":
    # Permite reconstruir o mesmo modelo com os dados oficiais do NLTK.
    print("Preparando e treinando o classificador NLTK…")
    with _lock:
        salvar_modelo(_treinar())
    print(f"Modelo salvo em {MODELO.name}.")
