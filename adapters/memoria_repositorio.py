from typing import List, Dict
from domain.entities import Ambulancia
from domain.ports import RepositorioFlotaPort

class MemoriaRepositorioAdapter(RepositorioFlotaPort):
    """Adaptador de Salida: Implementa persistencia simple en memoria."""
    def __init__(self, ambulancias_iniciales: List[Ambulancia]):
        self._storage: Dict[str, Ambulancia] = {a.id: a for a in ambulancias_iniciales}

    def obtener_todas(self) -> List[Ambulancia]:
        return list(self._storage.values())

    def guardar(self, ambulancia: Ambulancia) -> None:
        self._storage[ambulancia.id] = ambulancia
