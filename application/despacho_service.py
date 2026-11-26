from dataclasses import dataclass

from application.asignador_hospital import AsignadorHospital, DestinoHospital
from application.bus_eventos import BusEventos
from application.puertos.entrada import (
    CancelarEmergenciaUseCase,
    ProcesarColaUseCase,
    RegistrarEmergenciaComando,
    RegistrarEmergenciaUseCase,
    ResultadoDespacho,
)
from application.registros import RegistroEstrategiasDespacho
from application.triaje_service import TriajeService
from domain.entidades.ambulancia import Ambulancia
from domain.entidades.emergencia import Emergencia
from domain.estrategias.despacho import EstrategiaDespacho
from domain.eventos import (
    AmbulanciaDespachada,
    EmergenciaAsignadaDesdeCola,
    EmergenciaCancelada,
    EmergenciaEnEspera,
    TriajeRealizado,
)
from domain.politicas.prioridad_cola import PoliticaPrioridadCola
from domain.puertos.salida import (
    RelojPort,
    RepositorioAmbulanciasPort,
    RepositorioEmergenciasPort,
    UnidadDeTrabajoPort,
)
from domain.value_objects import Ubicacion


@dataclass(frozen=True)
class Asignacion:
    unidad: Ambulancia
    destino: DestinoHospital


class DespachoService(
    RegistrarEmergenciaUseCase, CancelarEmergenciaUseCase, ProcesarColaUseCase
):
    """Orquesta registro, despacho, hospital de destino, cola y cancelación."""

    def __init__(
        self,
        ambulancias: RepositorioAmbulanciasPort,
        emergencias: RepositorioEmergenciasPort,
        estrategias: RegistroEstrategiasDespacho,
        asignador_hospital: AsignadorHospital,
        unidad_de_trabajo: UnidadDeTrabajoPort,
        triaje: TriajeService,
        politica_cola: PoliticaPrioridadCola,
        bus: BusEventos,
        reloj: RelojPort,
    ) -> None:
        self._ambulancias = ambulancias
        self._emergencias = emergencias
        self._estrategias = estrategias
        self._hospital = asignador_hospital
        self._uow = unidad_de_trabajo
        self._triaje = triaje
        self._politica = politica_cola
        self._bus = bus
        self._reloj = reloj

    def ejecutar(self, comando: RegistrarEmergenciaComando) -> ResultadoDespacho:
        clasificacion = self._triaje.clasificar(comando.gravedad, comando.signos_vitales)
        gravedad = clasificacion.resultado.gravedad
        estrategia = self._estrategias.obtener(gravedad)
        ubicacion = Ubicacion(comando.latitud, comando.longitud)
        ahora = self._reloj.ahora()
        emergencia = Emergencia(
            id=self._emergencias.siguiente_id(),
            paciente=comando.paciente,
            ubicacion=ubicacion,
            gravedad=gravedad,
            recibida_en=ahora,
            signos_vitales=comando.signos_vitales,
            motivo_triaje=clasificacion.resultado.motivo,
            origen_triaje=clasificacion.origen,
            especialidad_requerida=comando.especialidad,
            requiere_uci=gravedad.requiere_uci,
        )
        self._bus.publicar(
            TriajeRealizado(
                ocurrido_en=ahora,
                emergencia_id=emergencia.id,
                gravedad=gravedad,
                regla_aplicada=clasificacion.resultado.regla_aplicada,
                motivo=clasificacion.resultado.motivo,
                origen=clasificacion.origen,
            )
        )

        asignacion = self._asignar(emergencia, estrategia)
        if asignacion is None:
            # Sin unidades: la emergencia no se pierde, queda EN_ESPERA (D7).
            emergencia.poner_en_espera()
            self._emergencias.guardar(emergencia)
            self._bus.publicar(
                EmergenciaEnEspera(
                    ocurrido_en=ahora,
                    emergencia_id=emergencia.id,
                    paciente=emergencia.paciente,
                    gravedad=emergencia.gravedad,
                    posicion_en_cola=self._posicion_en_cola(emergencia),
                )
            )
            return ResultadoDespacho(emergencia.id, emergencia.estado.nombre.value, None)

        unidad = asignacion.unidad
        self._bus.publicar(
            AmbulanciaDespachada(
                ocurrido_en=ahora,
                emergencia_id=emergencia.id,
                ambulancia_id=unidad.id,
                paciente=emergencia.paciente,
                gravedad=emergencia.gravedad,
                tipo_ambulancia=unidad.tipo,
            )
        )
        self._hospital.anunciar(emergencia, asignacion.destino)
        return ResultadoDespacho(emergencia.id, emergencia.estado.nombre.value, unidad.id)

    def procesar_cola(self) -> list[ResultadoDespacho]:
        """Recorre las pendientes en orden de prioridad. Una que no se puede atender
        (p. ej. exige un tipo de unidad que no hay) no bloquea a las siguientes."""
        resultados: list[ResultadoDespacho] = []
        for emergencia in self._politica.ordenar(self._emergencias.listar_en_espera()):
            estrategia = self._estrategias.obtener(emergencia.gravedad)
            asignacion = self._asignar(emergencia, estrategia)
            if asignacion is None:
                continue
            unidad = asignacion.unidad
            self._bus.publicar(
                EmergenciaAsignadaDesdeCola(
                    ocurrido_en=self._reloj.ahora(),
                    emergencia_id=emergencia.id,
                    ambulancia_id=unidad.id,
                    paciente=emergencia.paciente,
                    gravedad=emergencia.gravedad,
                    tipo_ambulancia=unidad.tipo,
                )
            )
            self._hospital.anunciar(emergencia, asignacion.destino)
            resultados.append(
                ResultadoDespacho(emergencia.id, emergencia.estado.nombre.value, unidad.id)
            )
        return resultados

    def cancelar_emergencia(self, emergencia_id: str) -> None:
        emergencia = self._emergencias.obtener(emergencia_id)
        emergencia.cancelar()
        self._emergencias.guardar(emergencia)
        self._bus.publicar(
            EmergenciaCancelada(
                ocurrido_en=self._reloj.ahora(),
                emergencia_id=emergencia.id,
                paciente=emergencia.paciente,
            )
        )

    def _asignar(
        self, emergencia: Emergencia, estrategia: EstrategiaDespacho
    ) -> Asignacion | None:
        """Elige unidad y, si hay, asigna, reserva hospital y persiste los tres agregados.

        La atención prehospitalaria no espera: sin cama la unidad se despacha igual.
        """
        unidad = estrategia.seleccionar_unidad(
            emergencia, self._ambulancias.listar_disponibles()
        )
        if unidad is None:
            return None
        with self._uow:  # los tres agregados se guardan juntos o no se guarda ninguno
            unidad.despachar(emergencia.id)
            emergencia.asignar(unidad.id, self._reloj.ahora())
            destino = self._hospital.reservar(emergencia)
            self._ambulancias.guardar(unidad)
            self._emergencias.guardar(emergencia)
        return Asignacion(unidad, destino)

    def _posicion_en_cola(self, emergencia: Emergencia) -> int:
        ordenadas = self._politica.ordenar(self._emergencias.listar_en_espera())
        return [e.id for e in ordenadas].index(emergencia.id) + 1
