from application.asignador_hospital import AsignadorHospital
from application.puertos.entrada import (
    LiberarCamaUseCase,
    ReasignarHospitalUseCase,
    ResultadoReasignacion,
)
from domain.puertos.salida import RepositorioEmergenciasPort, RepositorioHospitalesPort


class HospitalService(ReasignarHospitalUseCase, LiberarCamaUseCase):
    """Casos de uso sobre hospitales: reasignar destino y dar de alta (liberar cama)."""

    def __init__(
        self,
        emergencias: RepositorioEmergenciasPort,
        hospitales: RepositorioHospitalesPort,
        asignador: AsignadorHospital,
    ) -> None:
        self._emergencias = emergencias
        self._hospitales = hospitales
        self._asignador = asignador

    def reasignar_hospital(self, emergencia_id: str) -> ResultadoReasignacion:
        emergencia = self._emergencias.obtener(emergencia_id)
        destino = self._asignador.reservar(emergencia)  # valida estado y destino previo
        self._emergencias.guardar(emergencia)
        self._asignador.anunciar(emergencia, destino)
        hospital_id = destino.hospital.id if destino.hospital is not None else None
        return ResultadoReasignacion(emergencia.id, hospital_id)

    def liberar_cama(self, hospital_id: str, requiere_uci: bool = False) -> None:
        hospital = self._hospitales.obtener(hospital_id)
        hospital.liberar_cama(requiere_uci)
        self._hospitales.guardar(hospital)
