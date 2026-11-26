from fastapi import Request

from bootstrap import Sistema


def obtener_sistema(request: Request) -> Sistema:
    """Dependencia: las rutas reciben el sistema armado en el composition root."""
    return request.app.state.sistema
