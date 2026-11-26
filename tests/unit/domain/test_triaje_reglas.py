import pytest

from bootstrap import construir_cadena_triaje
from domain.errores import DatosInvalidosError, TriajeNoSoportadoError
from domain.triaje.reglas import ReglaNoDeambula, ReglaTriaje
from domain.value_objects import Gravedad, NivelConsciencia, SignosVitales


def signos(**cambios) -> SignosVitales:
    base = dict(
        respira=True,
        frecuencia_cardiaca=80,
        saturacion_o2=98,
        nivel_consciencia=NivelConsciencia.ALERTA,
    )
    base.update(cambios)
    return SignosVitales(**base)


@pytest.fixture
def cadena() -> ReglaTriaje:
    return construir_cadena_triaje()


# (signos, gravedad esperada, regla que debe responder)
CASOS = [
    (signos(respira=False, frecuencia_cardiaca=0), Gravedad.NEGRO, "ReglaSinSignosVitales"),
    (signos(nivel_consciencia=NivelConsciencia.DOLOR), Gravedad.ROJO, "ReglaInconsciencia"),
    (signos(nivel_consciencia=NivelConsciencia.NO_RESPONDE), Gravedad.ROJO, "ReglaInconsciencia"),
    (signos(saturacion_o2=85), Gravedad.ROJO, "ReglaSaturacionCritica"),
    (signos(frecuencia_cardiaca=35), Gravedad.ROJO, "ReglaFrecuenciaCardiacaCritica"),
    (signos(frecuencia_cardiaca=150), Gravedad.ROJO, "ReglaFrecuenciaCardiacaCritica"),
    (signos(sangrado_activo=True), Gravedad.AMARILLO, "ReglaSangradoActivo"),
    (signos(frecuencia_cardiaca=45), Gravedad.AMARILLO, "ReglaFrecuenciaCardiacaAlterada"),
    (signos(frecuencia_cardiaca=130), Gravedad.AMARILLO, "ReglaFrecuenciaCardiacaAlterada"),
    (signos(puede_caminar=False), Gravedad.AMARILLO, "ReglaNoDeambula"),
    (signos(nivel_consciencia=NivelConsciencia.VERBAL), Gravedad.VERDE, "ReglaPorDefecto"),
    (signos(), Gravedad.VERDE, "ReglaPorDefecto"),
]


@pytest.mark.parametrize("vitales,gravedad,regla", CASOS)
def test_cada_regla_clasifica(cadena, vitales, gravedad, regla):
    resultado = cadena.evaluar(vitales)
    assert resultado.gravedad is gravedad
    assert resultado.regla_aplicada == regla
    assert resultado.motivo


@pytest.mark.parametrize(
    "vitales,gravedad",
    [
        (signos(saturacion_o2=89), Gravedad.ROJO),
        (signos(saturacion_o2=90), Gravedad.VERDE),
        (signos(frecuencia_cardiaca=140), Gravedad.AMARILLO),
        (signos(frecuencia_cardiaca=141), Gravedad.ROJO),
        (signos(frecuencia_cardiaca=120), Gravedad.AMARILLO),
        (signos(frecuencia_cardiaca=119), Gravedad.VERDE),
        (signos(frecuencia_cardiaca=40), Gravedad.AMARILLO),
        (signos(frecuencia_cardiaca=39), Gravedad.ROJO),
        (signos(frecuencia_cardiaca=50), Gravedad.AMARILLO),
        (signos(frecuencia_cardiaca=51), Gravedad.VERDE),
    ],
)
def test_casos_frontera(cadena, vitales, gravedad):
    assert cadena.evaluar(vitales).gravedad is gravedad


def test_el_orden_de_la_cadena_importa(cadena):
    inconsciente_con_sangrado = signos(
        nivel_consciencia=NivelConsciencia.NO_RESPONDE, sangrado_activo=True
    )
    resultado = cadena.evaluar(inconsciente_con_sangrado)
    assert resultado.gravedad is Gravedad.ROJO
    assert resultado.regla_aplicada == "ReglaInconsciencia"


def test_sin_respirar_ni_pulso_gana_a_la_inconsciencia(cadena):
    paro = signos(respira=False, frecuencia_cardiaca=0, nivel_consciencia=NivelConsciencia.NO_RESPONDE)
    assert cadena.evaluar(paro).gravedad is Gravedad.NEGRO


def test_cadena_sin_regla_final_lanza_error():
    with pytest.raises(TriajeNoSoportadoError):
        ReglaNoDeambula().evaluar(signos())  # no clasifica y no hay siguiente


@pytest.mark.parametrize("fc,spo2", [(-1, 90), (301, 90), (80, -1), (80, 101)])
def test_signos_vitales_validan_rangos(fc, spo2):
    with pytest.raises(DatosInvalidosError):
        signos(frecuencia_cardiaca=fc, saturacion_o2=spo2)
