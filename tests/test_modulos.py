import ast
import importlib
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA_SRC = RAIZ / "src"


def modulos_existentes() -> set[str]:
    return {caminho.stem for caminho in PASTA_SRC.glob("*.py")}


def arquivos_do_projeto() -> list[Path]:
    arquivos = sorted(PASTA_SRC.glob("*.py")) + sorted((RAIZ / "tests").glob("*.py"))
    principal = RAIZ / "app.py"
    if principal.exists():
        arquivos.append(principal)
    return arquivos


class TestTodoModuloImporta(unittest.TestCase):

    def test_cada_modulo_de_src_importa(self):
        for nome in sorted(modulos_existentes()):
            if nome == "__init__":
                continue
            with self.subTest(modulo=nome):
                importlib.import_module(f"src.{nome}")


class TestImportsApontamParaModulosQueExistem(unittest.TestCase):

    def _importados(self, arquivo: Path) -> set[str]:
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"), filename=str(arquivo))
        alvos = set()
        for no in ast.walk(arvore):
            if isinstance(no, ast.ImportFrom) and no.module and no.module.startswith("src"):
                partes = no.module.split(".")
                if len(partes) > 1:
                    alvos.add(partes[1])
                else:
                    alvos.update(a.name for a in no.names)
            elif isinstance(no, ast.Import):
                for alias in no.names:
                    partes = alias.name.split(".")
                    if partes[0] == "src" and len(partes) > 1:
                        alvos.add(partes[1])
        return alvos

    def test_nenhum_import_aponta_para_modulo_inexistente(self):
        existentes = modulos_existentes()
        for arquivo in arquivos_do_projeto():
            for alvo in sorted(self._importados(arquivo)):
                with self.subTest(arquivo=arquivo.name, modulo=alvo):
                    self.assertIn(alvo, existentes)


class TestEstrutura(unittest.TestCase):

    def test_src_e_um_pacote(self):
        self.assertTrue((PASTA_SRC / "__init__.py").exists())

    def test_tests_e_um_pacote(self):
        self.assertTrue((RAIZ / "tests" / "__init__.py").exists())

    def test_os_dados_brutos_nao_vao_para_o_git(self):
        ignorados = (RAIZ / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("data/raw", ignorados)

    def test_todo_modulo_tem_teste(self):
        com_teste = {c.stem.removeprefix("test_") for c in (RAIZ / "tests").glob("test_*.py")}
        for nome in modulos_existentes():
            if nome == "__init__":
                continue
            with self.subTest(modulo=nome):
                self.assertIn(nome, com_teste | {"modulos"})


if __name__ == "__main__":
    unittest.main()
