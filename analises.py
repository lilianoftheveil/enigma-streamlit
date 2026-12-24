"""Registro unificado das dez análises do Enigma."""
import json
from classes import processar_subs, processar_adj, processar_pron, processar_verb, processar_adv
from sentimento import sentimento
from coleman import calcular_coleman_liau
from diversidade import diversidade_lexical
from densidade import densidade_lexical
from sofisticacao import sofisticacao_lexical

ANALISES = {
    "Análise de Sentimento": ("sentimento", sentimento),
    "Substantivos": ("substantivos", processar_subs),
    "Adjetivos": ("adjetivos", processar_adj),
    "Pronomes": ("pronomes", processar_pron),
    "Verbos": ("verbos", processar_verb),
    "Advérbios": ("adverbios", processar_adv),
    "Coleman-Liau Index": ("coleman", calcular_coleman_liau),
    "Diversidade lexical": ("diversidade", diversidade_lexical),
    "Densidade lexical": ("densidade", densidade_lexical),
    "Sofisticação lexical": ("sofisticacao", sofisticacao_lexical),
}
CLASSES = ("Substantivos", "Adjetivos", "Pronomes", "Verbos", "Advérbios")
LEXICAIS = ("Diversidade lexical", "Densidade lexical", "Sofisticação lexical")
MAX_BYTES = 5 * 1024 * 1024


def ler_entrada(texto_digitado, arquivo_bytes=None):
    """Lê exclusivamente o conteúdo fornecido. Nunca interpreta texto como caminho."""
    if arquivo_bytes is not None:
        if len(arquivo_bytes) > MAX_BYTES:
            raise ValueError("O arquivo deve ter no máximo 5 MB.")
        try:
            texto = arquivo_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("O arquivo deve estar codificado em UTF-8.") from exc
        # Equivalente a ler as linhas do upload no app R.
        texto = "\n".join(texto.splitlines())
    else:
        texto = texto_digitado
    if len(texto.encode("utf-8")) > MAX_BYTES:
        raise ValueError("O texto deve ter no máximo 5 MB.")
    if not texto.strip():
        raise ValueError("Insira ou carregue um texto para análise.")
    return texto


def analisar(nome, texto):
    """Resultado em dicionário, preservando as chaves dos JSONs originais."""
    return json.loads(ANALISES[nome][1](texto))
