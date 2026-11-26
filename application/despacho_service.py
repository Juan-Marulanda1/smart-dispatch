from typing import List, Dict
from domain.entities import Emergencia, Ambulancia
from domain.ports import RepositorioFlotaPort, ObservadorEmergenciaPort
from domain.strategies import EstrategiaDespacho, EstrategiaCodigoRojo, EstrategiaCodigoAmarillo

class DespachoService:
    """Núcleo de Aplicación (Hexagonal): Orquesta el triaje sin conocer detalles de infraestructura."""
    def __init__(self, repositorio: RepositorioFlotaPort):
        self.repositorio = repositorio
        self.observadores: List[ObservadorEmergenciaPort] = []
        self._estrategias: Dict[str, EstrategiaDespacho] = {
            "ROJO": EstrategiaCodigoRojo(),
            "AMARILLO": EstrategiaCodigoAmarillo()
        }

    def suscribir(self, observador: ObservadorEmergenciaPort) -> None:
        self.observadores.append(observador)

    def _notificar_todos(self, mensaje: str) -> None:
        for obs in self.observadores:
            obs.notificar(mensaje)

    def procesar_emergencia(self, emergencia: Emergencia) -> Ambulancia:
        estrategia = self._estrategias.get(emergencia.gravedad.upper())
        if not estrategia:
            raise ValueError(f"Nivel de triaje no soportado: {emergencia.gravedad}")

        flota = self.repositorio.obtener_todas()
        unidad = estrategia.seleccionar_unidad(emergencia, flota)

        if not unidad:
            self._notificar_todos(f"[ALERTA] Sin unidades disponibles para emergencia {emergencia.id} ({emergencia.paciente}).")
            raise RuntimeError("No hay ambulancias disponibles en este momento.")

        unidad.despachar()
        self.repositorio.guardar(unidad)
        self._notificar_todos(
            f"[DESPACHO] Emergencia {emergencia.id} (Triaje {emergencia.gravedad}) -> "
            f"Unidad {unidad.id} ({unidad.tipo}) asignada a {emergencia.paciente}."
        )
        return unidad

    def liberar_unidad(self, ambulancia_id: str) -> None:
        flota = self.repositorio.obtener_todas()
        unidad = next((a for a in flota if a.id == ambulancia_id), None)
        if not unidad:
            raise ValueError(f"Ambulancia {ambulancia_id} no encontrada.")

        unidad.finalizar_servicio()
        self.repositorio.guardar(unidad)
        self._notificar_todos(f"[LIBERADA] Unidad {unidad.id} vuelve a estado {unidad.estado.nombre()}.")
