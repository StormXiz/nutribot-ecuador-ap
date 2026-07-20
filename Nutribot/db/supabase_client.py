"""Cliente Supabase compartido por los repositorios y scripts."""

import base64
import json
import logging

from supabase import Client, create_client

from config import Config

logger = logging.getLogger(__name__)


def _warn_if_anon_key(jwt: str) -> None:
    """Avisa si SUPABASE_KEY parece ser la clave anon en vez de service_role.

    El bot es un backend de confianza (la identidad del usuario viene de Telegram,
    no de Supabase Auth), así que necesita la service_role key para poder leer/escribir
    `users`, `user_goals` e `intake_logs`, que tienen RLS activado sin políticas
    permisivas para anon/authenticated (ver schema.sql). Con la clave anon esas tablas
    quedarán completamente bloqueadas.
    """
    try:
        payload_b64 = jwt.split(".")[1]
        payload_b64 += "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_b64))
    except Exception:
        return

    if payload.get("role") == "anon":
        logger.warning(
            "SUPABASE_KEY parece ser la clave 'anon'. users/user_goals/intake_logs tienen "
            "RLS activado sin políticas para anon, así que quedarán bloqueadas. Usa la "
            "service_role key (Supabase → Settings → API) en su lugar."
        )


def get_client(config: Config) -> Client:
    if not config.supabase_url or not config.supabase_key:
        raise RuntimeError("SUPABASE_URL y SUPABASE_KEY son obligatorios para esta operación")

    _warn_if_anon_key(config.supabase_key)
    return create_client(config.supabase_url, config.supabase_key)
