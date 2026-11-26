import copy

from domain.entidades.ambulancia import Ambulancia
from domain.errores import RecursoNoEncontradoError
from domain.puertos.salida import RepositorioAmbulanciasPort


class RepositorioAmbulanciasMemoria(RepositorioAmbulanciasPort):
    """Guarda y devuelve copias (deepcopy) para comportarse igual que SQLite."""

    def __init__(self, iniciales: list[Ambulancia] | None = None) -> None:
        self._storage: dict[str, Ambulancia] = {}
        for ambulancia in iniciales or []:
            self.guardar(ambulancia)

    def obtener(self, id: str) -> Ambulancia:
        try:
            return copy.deepcopy(self._storage[id])
        except KeyError:
            raise RecursoNoEncontradoError(f"Ambulancia {id} no encontrada.") from None

    def listar(self) -> list[Ambulancia]:
        return [copy.deepcopy(a) for a in self._storage.values()]

    def listar_disponibles(self) -> list[Ambulancia]:
        return [a for a in self.listar() if a.esta_disponible()]

    def guardar(self, ambulancia: Ambulancia) -> None:
        self._storage[ambulancia.id] = copy.deepcopy(ambulancia)
