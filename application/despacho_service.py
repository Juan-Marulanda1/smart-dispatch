from application.bus_eventos import BusEventos
from application.puertos.entrada import (
    CancelarEmergenciaUseCase,
    RegistrarEmergenciaComando,
    RegistrarEmergenciaUseCase,
    ResultadoDespacho,
)
from application.registros import RegistroEstrategiasDespacho
from domain.entidades.emergencia import Emergencia
from domain.eventos import AmbulanciaDespachada, EmergenciaCancelada, SinUnidadesDisponibles
from domain.puertos.salida import (
    RelojPort,
    RepositorioAmbulanciasPort,
    RepositorioEmergenciasPort,
)
from domain.value_objects import Ubicacion


class DespachoService(RegistrarEmergenciaUseCase, CancelarEmergenciaUseCase):
    """Orquesta el registro y despacho de una emergencia sin conocer infraestructura."""

    def __init__(
        self,
        ambulancias: RepositorioAmbulanciasPort,
        emergencias: RepositorioEmergenciasPort,
        estrategias: RegistroEstrategiasDespacho,
        bus: BusEventos,
        reloj: RelojPort,
    ) -> None:
        self._ambulancias = ambulancias
        self._emergencias = emergencias
        self._estrategias = estrategias
        self._bus = bus
        self._reloj = reloj

    def ejecutar(self, comando: RegistrarEmergenciaComando) -> ResultadoDespacho:
        estrategia = self._estrategias.obtener(comando.gravedad)
        ubicacion = Ubicacion(comando.latitud, comando.longitud)
        ahora = self._reloj.ahora()
        emergencia = Emergencia(
            id=self._emergencias.siguiente_id(),
            paciente=comando.paciente,
            ubicacion=ubicacion,
            gravedad=comando.gravedad,
            recibida_en=ahora,
        )

        unidad = estrategia.seleccionar_unidad(
            emergencia, self._ambulancias.listar_disponibles()
        )
        if unidad is None:
            # Ya no se lanza excepción ni se pierde la emergencia (D7);
            # la cola de prioridad llega en la Fase 3.
            self._emergencias.guardar(emergencia)
            self._bus.publicar(
                SinUnidadesDisponibles(
                    ocurrido_en=ahora,
                    emergencia_id=emergencia.id,
                    paciente=emergencia.paciente,
                    gravedad=emergencia.gravedad,
                )
            )
            return ResultadoDespacho(emergencia.id, emergencia.estado.nombre.value, None)

        unidad.despachar(emergencia.id)
        emergencia.asignar(unidad.id, ahora)
        self._ambulancias.guardar(unidad)
        self._emergencias.guardar(emergencia)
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
        return ResultadoDespacho(emergencia.id, emergencia.estado.nombre.value, unidad.id)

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
