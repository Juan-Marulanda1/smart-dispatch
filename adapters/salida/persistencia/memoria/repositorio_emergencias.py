import copy

from domain.entidades.emergencia import Emergencia
from domain.errores import RecursoNoEncontradoError
from domain.estados.estados_emergencia import EstadoEmergenciaNombre
from domain.puertos.salida import RepositorioEmergenciasPort


class RepositorioEmergenciasMemoria(RepositorioEmergenciasPort):
    """Guarda y devuelve copias (deepcopy) para comportarse igual que SQLite."""

    def __init__(self) -> None:
        self._storage: dict[str, Emergencia] = {}
        self._contador = 0

    def obtener(self, id: str) -> Emergencia:
        try:
            return copy.deepcopy(self._storage[id])
        except KeyError:
            raise RecursoNoEncontradoError(f"Emergencia {id} no encontrada.") from None

    def listar(self) -> list[Emergencia]:
        return [copy.deepcopy(e) for e in self._storage.values()]

    def listar_en_espera(self) -> list[Emergencia]:
        return [
            e for e in self.listar() if e.estado.nombre is EstadoEmergenciaNombre.EN_ESPERA
        ]

    def guardar(self, emergencia: Emergencia) -> None:
        self._storage[emergencia.id] = copy.deepcopy(emergencia)

    def siguiente_id(self) -> str:
        self._contador += 1
        return f"EMG-{self._contador:04d}"
