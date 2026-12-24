"""Verificações rápidas (sem download de corpus); execute na raiz do projeto."""
import json
import unittest
from unittest.mock import patch
from analises import ANALISES, analisar, ler_entrada
from classes import contar_classes
from sentimento import carregar_sentilex

TEXTO = "O texto é bom. O texto é útil e interessante."


class EnigmaTest(unittest.TestCase):
    def test_dez_analises(self):
        self.assertEqual(len(ANALISES), 10)

    def test_sentilex_local(self):
        self.assertGreater(len(carregar_sentilex()), 0)
        self.assertEqual(analisar("Análise de Sentimento", TEXTO),
                         {"geral": "Positivo", "positivo": 100, "neutro": 0, "negativo": 0})
        self.assertIs(carregar_sentilex(), carregar_sentilex())

    def test_coleman(self):
        self.assertEqual(analisar("Coleman-Liau Index", TEXTO),
                         {"grade":"Pre-escolar", "numero_letras":34, "numero_palavras":10, "numero_sentencas":2})

    def test_indices(self):
        self.assertEqual(analisar("Diversidade lexical", TEXTO),
                         {"numero_palavras": 10, "numero_unicas": 7, "diversidade_lexical": 0.7})
        self.assertEqual(analisar("Densidade lexical", TEXTO),
                         {"numero_palavras": 10, "numero_semantico": 7, "densidade_lexical": 0.7})
        self.assertEqual(analisar("Sofisticação lexical", TEXTO),
                         {"numero_palavras": 10, "numero_funcionais": 2, "numero_semantico_unico": 5,
                          "sofisticacao_lexical": 0.7})

    def test_classes(self):
        tagged = [("casa", "N"), ("casa", "N"), ("grande", "ADJ"), ("ela", "PROPESS"),
                  ("corre", "V"), ("hoje", "ADV"), (".", "N"), ("livros", "N-P"),
                  ("feita", "V-PCP"), ("linda", "ADJ-X"), ("mais", "ADV-X")]
        esperados = {"Substantivos": {"substantivos": {"casa":2, "livros":1}},
                     "Adjetivos": {"adjetivos": {"grande":1, "linda":1}},
                     "Pronomes": {"pronomes": {"ela":1}},
                     "Verbos": {"verbos": {"corre":1, "feita":1}},
                     "Advérbios": {"adverbios": {"hoje":1}}}
        with patch("classes.classificar", return_value=tagged):
            for nome, esperado in esperados.items():
                with self.subTest(nome=nome):
                    self.assertEqual(analisar(nome, "exemplo"), esperado)

    def test_top20(self):
        self.assertEqual(len(contar_classes([(f"palavra{i}", "N") for i in range(25)], "substantivos")), 20)

    def test_upload_unicode(self):
        self.assertEqual(ler_entrada("ignorado", "\ufeffOlá!\r\nPortuguês.\r\n".encode()), "Olá!\nPortuguês.")
        self.assertEqual(ler_entrada("manual"), "manual")

    def test_invalidos(self):
        for texto, dado in [(" ", None), ("", b"\xff"), ("x", b"a"*(5*1024*1024+1))]:
            with self.assertRaises(ValueError):
                ler_entrada(texto, dado)

    def test_txt_nao_e_caminho(self):
        self.assertEqual(ler_entrada("sentilex.txt"), "sentilex.txt")
        self.assertEqual(analisar("Diversidade lexical", "sentilex.txt")["numero_palavras"], 1)


if __name__ == "__main__":
    unittest.main()
