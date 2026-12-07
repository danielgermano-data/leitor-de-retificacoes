import unittest
from extracao import interpretar
from leitor import resolver

class Auditoria(unittest.TestCase):
    def test_janela_com_data_final_quebrada(self):
        texto = ("PREGÃO ELETRÔNICO Nº 9/2025\nRecebimento das propostas: 26 de setembro de 2025 "
                 "a partir das 10h até dia 09\nde outubro de 2025 às 10h")
        r = resolver([interpretar([texto], "edital.pdf")])
        self.assertEqual((r["data"], r["hora"]), ("2025-10-09", "10:00"))

    def test_do_prazo_a_sessao_com_evidencia(self):
        capa = "PREGÃO ELETRÔNICO Nº 6/2025\nAbertura da sessão\nData: 10/08/2025\nHorário de Brasília: 09h00"
        regra = "O licitante deve cadastrar proposta até a data e horário marcados para abertura da sessão."
        doc = interpretar([capa, regra], "edital.pdf")
        r = resolver([doc])
        self.assertEqual((r["hora"], r["vinculo_com_sessao"]["pagina"]), ("09:00", 2))
        self.assertEqual(resolver([interpretar([capa], "edital.pdf")])["estado"], "revisar")
        conflito = "Participam empresas que apresentarem propostas até às 08:59."
        self.assertEqual(resolver([interpretar([capa, regra, conflito], "edital.pdf")])["estado"], "revisar")

    def test_eventos_com_rotulo_conjunto(self):
        texto = "PREGÃO ELETRÔNICO 9/2025\nEncerramento de recebimento das propostas e início da sessão pública:\nÀs 09h00min do dia 05/05/2025"
        r = resolver([interpretar([texto], "edital.pdf")])
        self.assertEqual((r["data"], r["hora"]), ("2025-05-05", "09:00"))

    def test_coletanea(self):
        texto = "PREGÃO ELETRÔNICO 4/2025\nPREGÃO ELETRÔNICO 8/2025\nFim do recebimento das propostas: 10/02/2025 às 08:00"
        self.assertEqual(resolver([interpretar([texto], "jornal.pdf")])["estado"], "revisar")
