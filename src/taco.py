from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PASTA = Path("data/raw")
ARQUIVO = PASTA / "Taco-4a-Edicao.xlsx"
PADRAO = "*.xlsx"
MARCA_NO_NOME = "taco"
ABA = "CMVCol taco3"

TRACO = "Tr"
NAO_ANALISADO = "*"
ROTULOS_DE_CABECALHO = ("Número do", "Alimento", "Legenda")

GRUPOS_HORTIFRUTI = ("Verduras, hortaliças e derivados", "Frutas e derivados")

COLUNAS = {
    "energia_kcal": 3,
    "proteina_g": 5,
    "lipideos_g": 6,
    "carboidrato_g": 8,
    "fibra_g": 9,
    "calcio_mg": 11,
    "ferro_mg": 16,
    "sodio_mg": 17,
    "vitamina_c_mg": 28,
}


@dataclass(frozen=True)
class Alimento:
    numero: int
    nome: str
    grupo: str
    energia_kcal: float | None
    proteina_g: float | None
    lipideos_g: float | None
    carboidrato_g: float | None
    fibra_g: float | None
    calcio_mg: float | None
    ferro_mg: float | None
    sodio_mg: float | None
    vitamina_c_mg: float | None

    @property
    def hortifruti(self) -> bool:
        return self.grupo in GRUPOS_HORTIFRUTI

    @property
    def completo(self) -> bool:
        return self.energia_kcal is not None and self.proteina_g is not None

    def por_porcao(self, gramas: float) -> dict[str, float]:
        fator = gramas / 100.0
        return {
            campo: getattr(self, campo) * fator
            for campo in COLUNAS
            if getattr(self, campo) is not None
        }


def _valor(bruto) -> float | None:
    if bruto is None:
        return None
    if isinstance(bruto, bool):
        return None
    if isinstance(bruto, (int, float)):
        return float(bruto)
    texto = str(bruto).strip()
    if texto == TRACO:
        return 0.0
    if texto in ("", NAO_ANALISADO):
        return None
    try:
        return float(texto.replace(",", "."))
    except ValueError:
        return None


def _e_numero_de_alimento(bruto) -> bool:
    if bruto is None or isinstance(bruto, bool):
        return False
    try:
        int(str(bruto).strip())
    except (TypeError, ValueError):
        return False
    return True


def achar_tabela(pasta: Path = PASTA) -> Path:
    pasta = Path(pasta)
    preferido = pasta / ARQUIVO.name
    if preferido.exists():
        return preferido
    candidatos = sorted(
        c for c in pasta.glob(PADRAO)
        if MARCA_NO_NOME in c.name.lower() and not c.name.startswith("~$")
    )
    if not candidatos:
        raise FileNotFoundError(f"{pasta}/*{MARCA_NO_NOME}*.xlsx")
    return candidatos[0]


def carregar(caminho: Path | None = None) -> list[Alimento]:
    try:
        from openpyxl import load_workbook
    except ImportError as erro:
        raise ImportError(
            "a leitura da TACO precisa do openpyxl: pip install -r requirements.txt"
        ) from erro

    caminho = Path(caminho) if caminho is not None else achar_tabela()
    if not caminho.exists():
        raise FileNotFoundError(caminho)

    livro = load_workbook(caminho, read_only=True, data_only=True)
    if ABA not in livro.sheetnames:
        raise ValueError(f"aba {ABA!r} não encontrada em {caminho}")

    alimentos: list[Alimento] = []
    grupo = ""
    for linha in livro[ABA].iter_rows(values_only=True):
        if not linha:
            continue
        primeira = linha[0]
        nome = linha[1] if len(linha) > 1 else None
        if primeira is None:
            continue
        if not _e_numero_de_alimento(primeira):
            rotulo = str(primeira).strip()
            if nome is None and rotulo and rotulo not in ROTULOS_DE_CABECALHO:
                grupo = rotulo
            continue
        if nome is None:
            continue
        valores = {
            campo: _valor(linha[indice] if len(linha) > indice else None)
            for campo, indice in COLUNAS.items()
        }
        alimentos.append(
            Alimento(numero=int(primeira), nome=str(nome).strip(), grupo=grupo, **valores)
        )
    livro.close()
    return alimentos


def por_grupo(alimentos: list[Alimento]) -> dict[str, list[Alimento]]:
    tabela: dict[str, list[Alimento]] = {}
    for alimento in alimentos:
        tabela.setdefault(alimento.grupo, []).append(alimento)
    return tabela


def _main() -> int:
    try:
        alimentos = carregar()
    except FileNotFoundError as erro:
        print(f"não encontrei {erro} — veja o README")
        return 1
    print(f"{len(alimentos)} alimentos")
    grupos = por_grupo(alimentos)
    for grupo in sorted(grupos, key=lambda g: -len(grupos[g])):
        print(f"  {len(grupos[grupo]):>4}  {grupo}")
    hortifruti = [a for a in alimentos if a.hortifruti]
    incompletos = [a for a in alimentos if not a.completo]
    print(f"\nhortifrúti: {len(hortifruti)}")
    print(f"sem energia ou proteína: {len(incompletos)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
