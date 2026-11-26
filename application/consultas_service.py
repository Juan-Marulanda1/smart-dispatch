from application.puertos.entrada import (
    HospitalDTO,
    ListarHospitalesUseCase,
    ListarPendientesUseCase,
    PendienteDTO,
)
from domain.politicas.prioridad_cola import PoliticaPrioridadCola
from domain.puertos.salida import (
    RelojPort,
    RepositorioEmergenciasPort,
    RepositorioHospitalesPort,
)


class ConsultasService(ListarPendientesUseCase, ListarHospitalesUseCase):
    """Consultas de solo lectura (crece en la Fase 7)."""

    def __init__(
        self,
        emergencias: RepositorioEmergenciasPort,
        hospitales: RepositorioHospitalesPort,
        politica_cola: PoliticaPrioridadCola,
        reloj: RelojPort,
    ) -> None:
        self._emergencias = emergencias
        self._hospitales = hospitales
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

    def listar_hospitales(self) -> list[HospitalDTO]:
        return [
            HospitalDTO(
                id=h.id,
                nombre=h.nombre,
                latitud=h.ubicacion.latitud,
                longitud=h.ubicacion.longitud,
                especialidades=h.especialidades,
                camas_disponibles=h.camas_disponibles,
                camas_uci_disponibles=h.camas_uci_disponibles,
            )
            for h in self._hospitales.listar()
        ]
