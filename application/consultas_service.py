from application.puertos.entrada import ListarPendientesUseCase, PendienteDTO
from domain.politicas.prioridad_cola import PoliticaPrioridadCola
from domain.puertos.salida import RelojPort, RepositorioEmergenciasPort


class ConsultasService(ListarPendientesUseCase):
    """Consultas de solo lectura (crece en la Fase 7)."""

    def __init__(
        self,
        emergencias: RepositorioEmergenciasPort,
        politica_cola: PoliticaPrioridadCola,
        reloj: RelojPort,
    ) -> None:
        self._emergencias = emergencias
        self._politica = politica_cola
        self._reloj = reloj

    def ejecutar(self) -> list[PendienteDTO]:
        ahora = self._reloj.ahora()
        ordenadas = self._politica.ordenar(self._emergencias.listar_en_espera())
        return [
            PendienteDTO(
                emergencia_id=e.id,
                paciente=e.paciente,
                gravedad=e.gravedad,
                posicion=posicion,
                minutos_espera=int((ahora - e.recibida_en).total_seconds() // 60),
            )
            for posicion, e in enumerate(ordenadas, start=1)
        ]
