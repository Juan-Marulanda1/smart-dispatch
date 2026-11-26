from datetime import datetime

from domain.puertos.salida import RelojPort


class RelojSistemaAdapter(RelojPort):
    """Único lugar donde vive datetime.now()."""

    def ahora(self) -> datetime:
        return datetime.now()
