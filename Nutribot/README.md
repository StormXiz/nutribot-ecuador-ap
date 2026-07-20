# NutriBot

Bot de Telegram en español para registrar el consumo de alimentos en lenguaje natural,
calcular calorías/macros/micros contra una base de datos real de composición de alimentos
(Supabase) y hacer seguimiento de objetivos nutricionales.

Fuente de datos nutricionales: *Tabla de composición química de los alimentos: basada en
nutrientes de interés para la población ecuatoriana* (USFQ, Bitácora Académica, vol. 11,
diciembre 2021) — 1002 alimentos reales, sin valores inventados por IA.

## Estado del proyecto

- [x] Fase 0 — Andamiaje del proyecto, bot mínimo `/start` `/help`
- [x] Fase 1 — Esquema en Supabase + importación del Excel de alimentos
- [ ] Fase 2 — Registro de alimentos por lenguaje natural (IA + resolución en BD)
- [ ] Fase 3 — Consultas, corrección y resúmenes
- [ ] Fase 4 — Recetas y optimización de cantidades (futuro)

## Estructura del proyecto

```
bot/                 Capa de Telegram: construcción de la Application y handlers
  handlers/           Un módulo por grupo de comandos/intenciones
services/            Lógica de negocio (IA, cálculo nutricional, resolución de alimentos)
db/                  Acceso a datos (repositorios Supabase)
models/              Tipos/estructuras de datos compartidas
scripts/             Scripts de mantenimiento (import_foods.py, etc.)
data/                Fuentes de datos estáticas (Excel de composición de alimentos)
tests/               Tests (pytest)
schema.sql           DDL de Supabase (tablas + RLS)
config.py            Carga y validación de variables de entorno
logging_config.py    Logging estructurado en JSON
main.py              Punto de entrada
```

## Instalación local

Requiere Python 3.12+.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edita .env y pega tu TELEGRAM_BOT_TOKEN real (de BotFather)
python main.py
```

Con `BOT_MODE=polling` (valor por defecto en `.env.example`) el bot se conecta por
long-polling, ideal para desarrollo local: no necesita URL pública ni HTTPS.

## Variables de entorno

Ver [`.env.example`](.env.example) para la lista completa. Resumen:

| Variable | Obligatoria | Descripción |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Sí | Token del bot, de @BotFather |
| `BOT_MODE` | No (default `polling`) | `polling` en local, `webhook` en Railway |
| `WEBHOOK_URL` | Solo si `BOT_MODE=webhook` | URL pública HTTPS del servicio en Railway |
| `PORT` | No (default `8080`) | Puerto del servidor webhook; Railway lo inyecta |
| `OPENAI_API_KEY` | Se usa desde la Fase 2 | Clave de la API de OpenAI |
| `OPENAI_MODEL` | No (default `gpt-5.4-nano`, verificado contra la API) | Modelo usado solo para interpretar texto, nunca para inventar datos nutricionales |
| `SUPABASE_URL` | Se usa desde la Fase 1 | URL del proyecto de Supabase |
| `SUPABASE_KEY` | Se usa desde la Fase 1 | **service_role key** (Settings → API), no la `anon`: el bot es un backend de confianza sin JWT por usuario y necesita bypassear RLS en `users`/`user_goals`/`intake_logs` |
| `DEFAULT_TIMEZONE` | No (default `America/Guayaquil`) | Zona horaria para calcular "el día de hoy" de cada usuario |
| `LOG_LEVEL` | No (default `INFO`) | Nivel de logging |

Nunca se hardcodean secretos: todo sale de variables de entorno.

## Despliegue en Railway

1. Crea un nuevo servicio en Railway apuntando a este repositorio.
2. Configura las variables de entorno de la tabla anterior (usa `BOT_MODE=webhook` y
   pon `WEBHOOK_URL` a la URL pública que Railway asigna al servicio, sin barra final).
3. Comando de arranque: `python main.py` (Railway detecta `requirements.txt` automáticamente).
4. Railway inyecta `PORT`; no hace falta fijarlo a mano.

No requiere cambios de código entre entornos, solo variables de entorno distintas.

## Probar `/start` y `/help`

1. Levanta el bot en local con `python main.py` (modo polling).
2. Abre el chat con tu bot en Telegram y envía `/start`, luego `/help`.
3. Revisa la consola: cada mensaje entrante se registra como log JSON estructurado.

## Base de datos (Fase 1)

`schema.sql` define `users`, `user_goals`, `food_sources`, `foods`, `food_aliases` e
`intake_logs`, con `pg_trgm` (en el schema `extensions`) para búsqueda difusa de alimentos.
RLS está activo en las 6 tablas:

- `users` / `user_goals` / `intake_logs`: sin políticas para `anon`/`authenticated` — solo
  la `service_role` (el backend del bot) puede leer o escribir. No hay JWT por usuario
  porque la identidad viene de Telegram, no de Supabase Auth.
- `foods` / `food_aliases` / `food_sources`: lectura pública (`SELECT` para `anon` y
  `authenticated`), escritura solo con `service_role` — así nadie con la clave anon puede
  corromper el catálogo nutricional.

Para aplicar el esquema a un proyecto Supabase nuevo, ejecuta el contenido de `schema.sql`
en el SQL Editor del proyecto (o pide que se aplique vía MCP si tienes esa integración).

### Importar el catálogo de alimentos

```bash
python scripts/import_foods.py --dry-run   # valida y muestra advertencias sin escribir
python scripts/import_foods.py             # importa de verdad (usa SUPABASE_URL/SUPABASE_KEY)
```

Lee `data/Tabla_composicion_alimentos_Ecuador_2021.xlsx` (hojas "Todos los alimentos" y
"Fuentes"), tolera separador decimal `,` o `.` y espacios sueltos en los números (defectos
reales heredados del PDF fuente), deja `NULL` cuando la fuente no reporta un dato (nunca
`0`), y usa `dup_seq` para no pisar los pares de alimentos que la fuente original repite
con el mismo nombre pero valores distintos (p. ej. dos "Fréjol, negro, grano seco, crudo").
Nunca aborta la carga completa por una fila inválida: la reporta como advertencia y sigue.

Resultado de la última importación real: **1002 alimentos, 9 fuentes, 11 categorías**
(1 alimento sin energía reportada en la fuente original, esperado y documentado).

## Próximo paso (Fase 2)

Registro de alimentos por lenguaje natural: extracción con OpenAI (solo para interpretar
texto, nunca para inventar valores nutricionales), resolución contra `foods`/`food_aliases`
con desambiguación por botones inline, cálculo y confirmación antes de guardar en
`intake_logs`.
