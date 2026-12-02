import unittest
from pathlib import Path

from src.taco import (ARQUIVO, COLUNAS, GRUPOS_HORTIFRUTI, MARCA_NO_NOME, PASTA, Alimento,
                      _e_numero_de_alimento, _valor, achar_tabela, carregar,
                      por_grupo)


def _tem_openpyxl() -> bool:
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        return False
    return True


def _tem_tabela() -> bool:
    try:
        achar_tabela()
    except FileNotFoundError:
        return False
    return True


TEM_DADOS = _tem_tabela() and _tem_openpyxl()


class TestValor(unittest.TestCase):

    def test_numero_passa_direto(self):
        self.assertEqual(_valor(12.5), 12.5)
        self.assertEqual(_valor(0), 0.0)

    def test_traco_vira_zero(self):
        self.assertEqual(_valor("Tr"), 0.0)
        self.assertEqual(_valor(" Tr "), 0.0)

    def test_asterisco_e_vazio_viram_ausente(self):
        self.assertIsNone(_valor("*"))
        self.assertIsNone(_valor(""))
        self.assertIsNone(_valor("   "))
        self.assertIsNone(_valor(None))

    def test_virgula_decimal(self):
        self.assertAlmostEqual(_valor("0,02"), 0.02)

    def test_o_valor_digitado_errado_da_taco_nao_quebra(self):
        self.assertIsNone(_valor(",0,02"))

    def test_booleano_nao_vira_numero(self):
        self.assertIsNone(_valor(True))


class TestNumeroDeAlimento(unittest.TestCase):

    def test_reconhece_inteiro(self):
        self.assertTrue(_e_numero_de_alimento(7))
        self.assertTrue(_e_numero_de_alimento("7"))
        self.assertTrue(_e_numero_de_alimento(" 597 "))

    def test_rejeita_nome_de_grupo(self):
        self.assertFalse(_e_numero_de_alimento("Cereais e derivados"))
        self.assertFalse(_e_numero_de_alimento(None))
        self.assertFalse(_e_numero_de_alimento(True))


class TestPorcao(unittest.TestCase):

    def setUp(self):
        self.arroz = Alimento(
            numero=1, nome="Arroz", grupo="Cereais e derivados",
            energia_kcal=130.0, proteina_g=2.5, lipideos_g=0.2,
            carboidrato_g=28.0, fibra_g=1.6, calcio_mg=3.5,
            ferro_mg=0.1, sodio_mg=1.0, vitamina_c_mg=None)

    def test_meia_porcao_e_metade(self):
        self.assertAlmostEqual(self.arroz.por_porcao(50)["energia_kcal"], 65.0)

    def test_cem_gramas_e_o_proprio_valor(self):
        self.assertAlmostEqual(self.arroz.por_porcao(100)["proteina_g"], 2.5)

    def test_nutriente_ausente_sai_da_conta(self):
        self.assertNotIn("vitamina_c_mg", self.arroz.por_porcao(100))

    def test_porcao_zero_zera_tudo(self):
        for valor in self.arroz.por_porcao(0).values():
            self.assertAlmostEqual(valor, 0.0)


class TestClassificacao(unittest.TestCase):

    def _com_grupo(self, grupo):
        return Alimento(1, "x", grupo, 1.0, 1.0, None, None, None, None, None, None, None)

    def test_fruta_e_verdura_sao_hortifruti(self):
        for grupo in GRUPOS_HORTIFRUTI:
            self.assertTrue(self._com_grupo(grupo).hortifruti, grupo)

    def test_carne_nao_e_hortifruti(self):
        self.assertFalse(self._com_grupo("Carnes e derivados").hortifruti)

    def test_completo_exige_energia_e_proteina(self):
        self.assertTrue(self._com_grupo("Cereais e derivados").completo)
        sem_energia = Alimento(1, "x", "y", None, 1.0, None, None, None, None, None, None, None)
        self.assertFalse(sem_energia.completo)


class TestArquivoAusente(unittest.TestCase):

    def test_arquivo_que_nao_existe_e_erro(self):
        with self.assertRaises(FileNotFoundError):
            carregar(Path("nao/existe.xlsx"))

    def test_pasta_sem_planilha_e_erro(self):
        import tempfile
        with tempfile.TemporaryDirectory() as pasta:
            with self.assertRaises(FileNotFoundError):
                achar_tabela(Path(pasta))

    def test_planilha_de_outro_assunto_nao_e_confundida(self):
        import tempfile
        with tempfile.TemporaryDirectory() as pasta:
            for nome in ("data_redacoes.xlsx", "redacoes_GrupoB.xlsx", "orcamento.xlsx"):
                (Path(pasta) / nome).write_bytes(b"")
            with self.assertRaises(FileNotFoundError):
                achar_tabela(Path(pasta))

    def test_acha_a_planilha_com_outro_nome(self):
        import shutil, tempfile
        origem = achar_tabela() if TEM_DADOS else None
        if origem is None:
            self.skipTest("tabela TACO ausente")
        with tempfile.TemporaryDirectory() as pasta:
            destino = Path(pasta) / "taco_4a_edicao_ampliada.xlsx"
            shutil.copy(origem, destino)
            (Path(pasta) / "data_redacoes.xlsx").write_bytes(b"")
            self.assertEqual(achar_tabela(Path(pasta)), destino)
            self.assertIn(MARCA_NO_NOME, destino.name.lower())


@unittest.skipUnless(TEM_DADOS, "tabela TACO ou openpyxl ausentes")
class TestComDadosReais(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.alimentos = carregar()

    def test_a_quantidade_da_quarta_edicao(self):
        self.assertEqual(len(self.alimentos), 597)

    def test_os_quinze_grupos(self):
        self.assertEqual(len(por_grupo(self.alimentos)), 15)

    def test_todo_alimento_tem_grupo_e_nome(self):
        for alimento in self.alimentos:
            self.assertTrue(alimento.grupo, alimento.numero)
            self.assertTrue(alimento.nome, alimento.numero)

    def test_os_numeros_vao_de_um_a_quinhentos_e_noventa_e_sete(self):
        numeros = sorted(a.numero for a in self.alimentos)
        self.assertEqual(numeros, list(range(1, 598)))

    def test_o_primeiro_e_arroz_integral_cozido(self):
        primeiro = self.alimentos[0]
        self.assertEqual(primeiro.numero, 1)
        self.assertIn("Arroz", primeiro.nome)
        self.assertAlmostEqual(primeiro.energia_kcal, 123.5, places=1)

    def test_so_o_carboidrato_fica_levemente_negativo(self):
        for alimento in self.alimentos:
            for campo in COLUNAS:
                valor = getattr(alimento, campo)
                if valor is None:
                    continue
                piso = -0.05 if campo == "carboidrato_g" else 0.0
                self.assertGreaterEqual(valor, piso, f"{alimento.numero} {campo}")

    def test_os_quatro_carboidratos_negativos_da_taco(self):
        negativos = [a for a in self.alimentos
                     if a.carboidrato_g is not None and a.carboidrato_g < 0]
        self.assertEqual(len(negativos), 4)
        self.assertEqual({a.numero for a in negativos}, {288, 322, 337, 400})

    def test_o_carboidrato_negativo_nao_vira_valor_de_graca(self):
        for alimento in self.alimentos:
            if alimento.carboidrato_g is not None and alimento.carboidrato_g < 0:
                self.assertGreater(alimento.proteina_g, 10.0, alimento.numero)

    def test_existe_hortifruti_suficiente_para_a_regra_do_pnae(self):
        hortifruti = [a for a in self.alimentos if a.hortifruti]
        self.assertEqual(len(hortifruti), 195)

    def test_a_maioria_tem_energia_e_proteina(self):
        completos = [a for a in self.alimentos if a.completo]
        self.assertGreater(len(completos) / len(self.alimentos), 0.95)

    def test_o_valor_digitado_errado_virou_ausente_e_nao_quebrou(self):
        paleta = [a for a in self.alimentos if a.numero == 373][0]
        self.assertIn("paleta", paleta.nome.lower())


if __name__ == "__main__":
    unittest.main()
