from dataclasses import dataclass

from application.bus_eventos import BusEventos
from application.registros import RegistroEstrategiasHospital
from domain.entidades.emergencia import Emergencia
from domain.entidades.hospital import Hospital
from domain.eventos import HospitalAsignado, SinCapacidadHospitalaria
from domain.puertos.salida import RelojPort, RepositorioHospitalesPort


@dataclass(frozen=True)
class DestinoHospital:
    hospital: Hospital | None
    requiere_destino: bool  # False = no aplica (Null Object); True con hospital None = sin capacidad


class AsignadorHospital:
    """Elige hospital con la estrategia de la gravedad y reserva la cama.

    Lo comparten el despacho (inicial y desde la cola) y la reasignación, para que
    la regla de destino viva en un solo lugar (SRP).
    """

    def __init__(
        self,
        hospitales: RepositorioHospitalesPort,
        estrategias: RegistroEstrategiasHospital,
        bus: BusEventos,
        reloj: RelojPort,
    ) -> None:
        self._hospitales = hospitales
        self._estrategias = estrategias
        self._bus = bus
        self._reloj = reloj

    def reservar(self, emergencia: Emergencia) -> DestinoHospital:
        """Muta la emergencia (destino) y guarda el hospital; no publica eventos."""
        estrategia = self._estrategias.obtener(emergencia.gravedad)
        hospital = estrategia.seleccionar(emergencia, self._hospitales.listar())
        if hospital is not None:
            emergencia.asignar_hospital(hospital.id)
            hospital.reservar_cama(emergencia.requiere_uci)
            self._hospitales.guardar(hospital)
        return DestinoHospital(hospital, estrategia.requiere_destino())

    def anunciar(self, emergencia: Emergencia, destino: DestinoHospital) -> None:
        ahora = self._reloj.ahora()
        if destino.hospital is not None:
            self._bus.publicar(
                HospitalAsignado(
                    ocurrido_en=ahora,
                    emergencia_id=emergencia.id,
                    hospital_id=destino.hospital.id,
                    hospital_nombre=destino.hospital.nombre,
                    ambulancia_id=emergencia.ambulancia_id,
                    paciente=emergencia.paciente,
                    gravedad=emergencia.gravedad,
                    requiere_uci=emergencia.requiere_uci,
                )
            )
            return
        if destino.requiere_destino:  # Null Object (NEGRO): no aplica, no es falta de capacidad
            self._bus.publicar(
                SinCapacidadHospitalaria(
                    ocurrido_en=ahora,
                    emergencia_id=emergencia.id,
                    gravedad=emergencia.gravedad,
                    especialidad=emergencia.especialidad_requerida,
                    requiere_uci=emergencia.requiere_uci,
                )
            )
