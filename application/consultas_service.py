from application.puertos.entrada import (
    AmbulanciaDTO,
    ConsultarAmbulanciasUseCase,
    ConsultarEmergenciasUseCase,
    EmergenciaDTO,
    HospitalDTO,
    ListarHospitalesUseCase,
    ListarPendientesUseCase,
    PendienteDTO,
)
from domain.entidades.ambulancia import Ambulancia
from domain.entidades.emergencia import Emergencia
from domain.entidades.hospital import Hospital
from domain.estados.estados_ambulancia import EstadoAmbulanciaNombre
from domain.estados.estados_emergencia import EstadoEmergenciaNombre
from domain.politicas.prioridad_cola import PoliticaPrioridadCola
from domain.puertos.salida import (
    RelojPort,
    RepositorioAmbulanciasPort,
    RepositorioEmergenciasPort,
    RepositorioHospitalesPort,
)


def _a_dto_emergencia(e: Emergencia) -> EmergenciaDTO:
    return EmergenciaDTO(
        id=e.id,
        paciente=e.paciente,
        latitud=e.ubicacion.latitud,
        longitud=e.ubicacion.longitud,
        gravedad=e.gravedad,
        estado=e.estado.nombre,
        ambulancia_id=e.ambulancia_id,
        hospital_destino_id=e.hospital_destino_id,
        especialidad_requerida=e.especialidad_requerida,
        requiere_uci=e.requiere_uci,
        motivo_triaje=e.motivo_triaje,
        origen_triaje=e.origen_triaje,
        recibida_en=e.recibida_en,
        asignada_en=e.asignada_en,
        cerrada_en=e.cerrada_en,
    )


def _a_dto_ambulancia(a: Ambulancia) -> AmbulanciaDTO:
    return AmbulanciaDTO(
        id=a.id,
        tipo=a.tipo,
        latitud=a.ubicacion.latitud,
        longitud=a.ubicacion.longitud,
        estado=a.estado.nombre,
        emergencia_asignada_id=a.emergencia_asignada_id,
    )


def _a_dto_hospital(h: Hospital) -> HospitalDTO:
    return HospitalDTO(
        id=h.id,
        nombre=h.nombre,
        latitud=h.ubicacion.latitud,
        longitud=h.ubicacion.longitud,
        especialidades=h.especialidades,
        camas_disponibles=h.camas_disponibles,
        camas_uci_disponibles=h.camas_uci_disponibles,
        capacidad_camas=h.capacidad_camas,
        capacidad_uci=h.capacidad_uci,
    )


class ConsultasService(
    ListarPendientesUseCase,
    ListarHospitalesUseCase,
    ConsultarEmergenciasUseCase,
    ConsultarAmbulanciasUseCase,
):
    """Consultas de solo lectura: devuelven DTOs, nunca entidades."""

    def __init__(
        self,
        emergencias: RepositorioEmergenciasPort,
        hospitales: RepositorioHospitalesPort,
        ambulancias: RepositorioAmbulanciasPort,
        politica_cola: PoliticaPrioridadCola,
        reloj: RelojPort,
    ) -> None:
        self._emergencias = emergencias
        self._hospitales = hospitales
        self._ambulancias = ambulancias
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
        return [_a_dto_hospital(h) for h in self._hospitales.listar()]

    def obtener_hospital(self, hospital_id: str) -> HospitalDTO:
        return _a_dto_hospital(self._hospitales.obtener(hospital_id))

    def listar_emergencias(
        self, estado: EstadoEmergenciaNombre | None = None
    ) -> list[EmergenciaDTO]:
        return [
            _a_dto_emergencia(e)
            for e in self._emergencias.listar()
            if estado is None or e.estado.nombre is estado
        ]

    def obtener_emergencia(self, emergencia_id: str) -> EmergenciaDTO:
        return _a_dto_emergencia(self._emergencias.obtener(emergencia_id))

    def listar_ambulancias(
        self, estado: EstadoAmbulanciaNombre | None = None
    ) -> list[AmbulanciaDTO]:
        return [
            _a_dto_ambulancia(a)
            for a in self._ambulancias.listar()
            if estado is None or a.estado.nombre is estado
        ]

    def obtener_ambulancia(self, ambulancia_id: str) -> AmbulanciaDTO:
        return _a_dto_ambulancia(self._ambulancias.obtener(ambulancia_id))
