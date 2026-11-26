"""Reglas de dependencia de la arquitectura hexagonal, verificadas sobre el código fuente."""
import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def importados(carpeta: str) -> dict[Path, set[str]]:
    resultado: dict[Path, set[str]] = {}
    for archivo in (RAIZ / carpeta).rglob("*.py"):
        modulos: set[str] = set()
        for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Import):
                modulos.update(a.name.split(".")[0] for a in nodo.names)
            elif isinstance(nodo, ast.ImportFrom) and nodo.module:
                modulos.add(nodo.module.split(".")[0])
        resultado[archivo] = modulos
    return resultado


def violaciones(carpeta: str, prohibidos: set[str]) -> list[str]:
    return [
        f"{ruta.relative_to(RAIZ)} importa {mod}"
        for ruta, mods in importados(carpeta).items()
        for mod in sorted(mods & prohibidos)
    ]


def test_domain_no_depende_de_nada_externo():
    prohibidos = {"adapters", "application", "fastapi", "sqlite3", "pydantic", "bootstrap"}
    assert violaciones("domain", prohibidos) == []


def test_application_solo_depende_de_domain():
    prohibidos = {"adapters", "fastapi", "sqlite3", "pydantic", "bootstrap"}
    assert violaciones("application", prohibidos) == []


def test_fastapi_y_pydantic_solo_existen_en_el_adaptador_de_entrada_api():
    fuera = [
        f"{ruta.relative_to(RAIZ)} importa {mod}"
        for carpeta in ("domain", "application", "adapters/salida")
        for ruta, mods in importados(carpeta).items()
        for mod in sorted(mods & {"fastapi", "pydantic", "starlette"})
    ]
    assert fuera == []


def test_sqlite3_solo_existe_en_el_adaptador_sqlite():
    fuera = [
        f"{ruta.relative_to(RAIZ)}"
        for carpeta in ("domain", "application", "adapters/entrada")
        for ruta, mods in importados(carpeta).items()
        if "sqlite3" in mods
    ]
    assert fuera == []


def test_la_api_no_importa_adaptadores_de_salida():
    assert violaciones("adapters/entrada", {"sqlite3"}) == []
    apis = [
        ruta.name for ruta, mods in importados("adapters/entrada").items()
        if "adapters" in mods
        and any(
            n.module and n.module.startswith("adapters.salida")
            for n in ast.walk(ast.parse(ruta.read_text(encoding="utf-8")))
            if isinstance(n, ast.ImportFrom)
        )
    ]
    assert apis == []
