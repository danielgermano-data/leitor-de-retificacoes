import tempfile
import unittest
from pathlib import Path
from pypdf import PdfWriter

from extracao import interpretar
from leitor import consultar, resolver

CABECALHO = "PREFEITURA MUNICIPAL DE RIO CLARO\nPREGÃO ELETRÔNICO Nº 7/2025\n"
CAMPO = "Fim do recebimento das propostas: "


def edital(texto, cabecalho=CABECALHO):
    return interpretar([cabecalho + texto], "edital.pdf")


class Interpretacao(unittest.TestCase):
    def test_prazo_em_outra_pagina_e_referencia(self):
        paginas = [CABECALHO, "Data limite de acolhimento de propostas:\n12/09/2025, até 8h59min (horário de\nBrasília/DF)."]
        r = resolver([interpretar(paginas, "separado.pdf")])
        self.assertEqual((r["data"], r["hora"], r["pagina"]), ("2025-09-12", "08:59", 2))
        self.assertIn("Brasília", r["referencia_horaria"]["trecho"])

    def test_sessao_com_data_e_hora_nao_e_prazo(self):
        self.assertEqual(resolver([edital("Abertura da sessão: 22/06/2025 às 10:00")])["estado"], "revisar")
        r = resolver([edital(CAMPO + "22/06/2025\nAbertura da sessão: 10:00")])
        self.assertEqual(r["estado"], "revisar")

    def test_conflito_entre_dois_prazos(self):
        doc = edital(CAMPO + "02/03/2025 às 09:00\n" + CAMPO + "03/03/2025 às 09:00")
        self.assertEqual(resolver([doc])["estado"], "revisar")

    def test_data_hora_invalidas_e_dois_horarios(self):
        for trecho in ("31/02/2025 às 09:00", "02/03/2025 às 24:00", "02/03/2025 às 09:00 ou 11:00"):
            with self.subTest(trecho=trecho):
                self.assertEqual(resolver([edital(CAMPO + trecho)])["estado"], "revisar")

    def test_redacao_substituida_entre_paginas(self):
        paginas = [CABECALHO + "ERRATA\nOnde se lê:\n" + CAMPO + "02/03/2025 às 09:00",
                   "Leia-se:\n" + CAMPO + "04 de março de 2025, às 08h"]
        r = resolver([interpretar(paginas, "errata.pdf")])
        self.assertEqual((r["pagina"], r["data"], r["hora"]), (2, "2025-03-04", "08:00"))
        self.assertIsNone(r["referencia_horaria"])

    def test_anotacao_sem_dados_novos(self):
        doc = edital("ERRATA\nOnde se lê:\n" + CAMPO + "02/03/2025 às 09:00\nLeia-se:\nA definir")
        self.assertEqual(resolver([doc])["estado"], "revisar")

    def test_mesmo_numero_em_dois_municipios(self):
        origem = edital(CAMPO + "02/03/2025 às 09:00")
        outro = CABECALHO.replace("RIO CLARO", "BOA VISTA")
        revisao = edital("ERRATA\nOnde se lê:\n" + CAMPO + "02/03/2025 às 09:00\nLeia-se:\n" + CAMPO + "03/03/2025 às 09:00", outro)
        self.assertEqual(resolver([origem, revisao])["estado"], "revisar")

    def test_prazo_substituido_incompativel(self):
        cab = CABECALHO + "CNPJ: 11.111.111/0001-11\n"
        origem = edital(CAMPO + "02/03/2025 às 09:00", cab)
        revisao = edital("ERRATA\nOnde se lê:\n" + CAMPO + "01/03/2025 às 09:00\nLeia-se:\n" + CAMPO + "03/03/2025 às 09:00", cab)
        self.assertEqual(resolver([origem, revisao])["estado"], "revisar")

    def test_multiplas_erratas_sem_ordem_demonstrada(self):
        a = edital("ERRATA\n" + CAMPO + "02/03/2025 às 09:00")
        b = edital("ERRATA\n" + CAMPO + "03/03/2025 às 09:00")
        self.assertEqual(resolver([b, a])["estado"], "revisar")

    def test_arquivos_ausente_quebrado_protegido_e_em_branco(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "edital.pdf"
            self.assertEqual(consultar([p])["estado"], "revisar")
            p.write_bytes(b"documento ilegivel")
            self.assertEqual(consultar([p])["estado"], "revisar")
            pdf = PdfWriter()
            pdf.add_blank_page(width=300, height=400)
            pdf.write(p)
            self.assertEqual(consultar([p])["estado"], "revisar")
            pdf.encrypt("segredo")
            pdf.write(p)
            self.assertIn("protegido", consultar([p])["motivo"])
