import unittest
from leitor import BASE, consultar

class Leitura(unittest.TestCase):
    def test_edital_original(self):
        r = consultar([BASE / "edital-original.pdf"])
        self.assertEqual((r["data"], r["hora"], r["pagina"]), ("2025-09-12", "08:59", 1))
        self.assertEqual(r["referencia_horaria"]["pagina"], 2)

    def test_retificacao_em_qualquer_ordem(self):
        arquivos = sorted(BASE.glob("*.pdf"))
        r = consultar(list(reversed(arquivos)))
        self.assertEqual(r, consultar(arquivos))
        self.assertEqual((r["data"], r["hora"], r["arquivo"]), ("2025-09-30", "08:59", "edital-retificado.pdf"))
        self.assertEqual(r["referencia_horaria"]["pagina"], 7)

    def test_sem_documentos(self):
        self.assertEqual(consultar([])["estado"], "revisar")
