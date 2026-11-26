import copy

from domain.entidades.hospital import Hospital
from domain.errores import RecursoNoEncontradoError
from domain.puertos.salida import RepositorioHospitalesPort


class RepositorioHospitalesMemoria(RepositorioHospitalesPort):
    """Guarda y devuelve copias (deepcopy) para comportarse igual que SQLite."""

    def __init__(self, iniciales: list[Hospital] | None = None) -> None:
        self._storage: dict[str, Hospital] = {}
        for hospital in iniciales or []:
            self.guardar(hospital)

    def obtener(self, id: str) -> Hospital:
        try:
            return copy.deepcopy(self._storage[id])
        except KeyError:
            raise RecursoNoEncontradoError(f"Hospital {id} no encontrado.") from None

    def listar(self) -> list[Hospital]:
        return [copy.deepcopy(h) for h in self._storage.values()]

    def guardar(self, hospital: Hospital) -> None:
        self._storage[hospital.id] = copy.deepcopy(hospital)
