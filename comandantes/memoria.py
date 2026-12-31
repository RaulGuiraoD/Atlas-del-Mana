"""Lo que la web recuerda en cada servidor. La caché principal está en la base de datos y es de las cuentas."""

from django.core.cache import caches
from rest_framework.throttling import AnonRateThrottle

cache = caches["memoria"]


class Limite(AnonRateThrottle):
    """Peticiones por minuto de cada visitante."""

    cache = cache
