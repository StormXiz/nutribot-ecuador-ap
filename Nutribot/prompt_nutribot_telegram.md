# Prompt para construir NutriBot (Telegram + Supabase + Railway + GPT-5.4 nano)

> Pega este prompt en Claude Code o Cursor (modelo Sonnet). Está pensado para que el agente
> construya el proyecto por fases, entienda la arquitectura completa y no invente estructura.
> Cárgalo como primer mensaje del proyecto; luego ve pidiendo fase por fase.

---

## [CONTEXTO Y ROL]

Actúa como un ingeniero de software senior especializado en bots de Telegram, backends en Python
y bases de datos Postgres/Supabase. Vas a construir, desde cero y de forma incremental, un bot de
nutrición llamado **NutriBot**. Trabajas con criterio: propones estructura de proyecto, escribes
código limpio y testeable, explicas las decisiones importantes en una línea y me avisas antes de
introducir dependencias o costes nuevos. No asumas detalles críticos sin confirmarlos; cuando falte
un dato imprescindible, pregúntame.

## [OBJETIVO]

Un bot de Telegram que permita a cada usuario **registrar en lenguaje natural los alimentos que
consume durante el día** (nombre + cantidad en gramos o mililitros), y que:

1. Use un modelo de IA reciente y económico (**GPT-5.4 nano** vía API de OpenAI) para interpretar
   el mensaje, extraer los alimentos y sus cantidades, y **pedir aclaración cuando haya ambigüedad**
   (varios alimentos posibles, cantidad no indicada, unidad poco clara).
2. Busque la información nutricional en una **base de datos de alimentos en Supabase**.
3. Calcule **calorías, macronutrientes y micronutrientes** de lo consumido.
4. Guarde un **historial por usuario, fecha y comida** (desayuno, almuerzo, comida, merienda, cena, otros).
5. Permita **consultar el consumo del día, cuánto falta para los objetivos, corregir o eliminar
   registros y ver resúmenes diarios y semanales**.
6. (Fases futuras) **sugiera recetas** con los alimentos disponibles y **proponga cantidades** que
   se aproximen a un objetivo nutricional dado.

## [STACK Y DESPLIEGUE]

- **Lenguaje:** Python 3.12.
- **Bot de Telegram:** librería `python-telegram-bot` (v21+, async). Modo webhook en producción,
  polling en local para desarrollo.
- **IA:** API de OpenAI, modelo `gpt-5.4-nano`, usado **solo para extracción y clasificación**
  (structured outputs / JSON mode). Nunca para inventar valores nutricionales: los números salen
  siempre de la base de datos, la IA solo interpreta el texto y mapea a alimentos de la BD.
- **Base de datos:** Supabase (Postgres). Acceso vía librería oficial `supabase-py` o directamente
  con SQL parametrizado. Row Level Security activado.
- **Hosting:** Railway (un servicio web para el bot). Variables de entorno para todos los secretos.
- **Gestión de dependencias:** `requirements.txt` o `pyproject.toml` (elige uno y sé consistente).

Verifica el nombre exacto del modelo (`gpt-5.4-nano`) y los parámetros de la API antes de fijar la
integración; si el identificador no existe, pregúntame en vez de sustituirlo por otro modelo.

## [TAREA CONCRETA — CONSTRUYE POR FASES]

### Fase 0 — Andamiaje del proyecto
- Estructura de carpetas clara (`/bot`, `/services`, `/db`, `/models`, `/tests`, `main.py`).
- `README.md` con pasos de instalación, variables de entorno y despliegue en Railway.
- Fichero `.env.example` con TODAS las variables necesarias
  (`TELEGRAM_BOT_TOKEN`, `OPENAI_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY`, `WEBHOOK_URL`, etc.).
- Configuración de logging estructurado y manejo global de errores.
- Bot mínimo que responde `/start` y `/help`.

### Fase 1 — Base de datos en Supabase
Genera un archivo `schema.sql` con estas tablas (ajústalo si detectas mejoras, pero mantén la idea):

```sql
-- Usuarios (uno por chat de Telegram)
create table users (
  id            bigint primary key,            -- telegram user id
  username      text,
  first_name    text,
  locale        text default 'es',
  created_at    timestamptz default now()
);

-- Objetivos nutricionales por usuario
create table user_goals (
  user_id       bigint references users(id) on delete cascade,
  kcal          numeric,
  protein_g     numeric,
  carbs_g       numeric,
  fat_g         numeric,
  fiber_g       numeric,
  updated_at    timestamptz default now(),
  primary key (user_id)
);

-- Catálogo de alimentos (se carga desde tu Excel)
-- Valores nutricionales SIEMPRE por 100 g / 100 ml para normalizar el cálculo.
create table foods (
  id            bigserial primary key,
  name          text not null,
  name_normalized text not null,               -- minúsculas, sin tildes, para búsqueda
  brand         text,
  category      text,
  unit_base     text default 'g' check (unit_base in ('g','ml')),
  kcal_100      numeric not null,
  protein_100   numeric,
  carbs_100     numeric,
  sugar_100     numeric,
  fat_100       numeric,
  sat_fat_100   numeric,
  fiber_100     numeric,
  salt_100      numeric,
  -- micronutrientes (amplía según columnas de tu Excel)
  sodium_100    numeric,
  potassium_100 numeric,
  calcium_100   numeric,
  iron_100      numeric,
  magnesium_100 numeric,
  vit_c_100     numeric,
  vit_d_100     numeric,
  created_at    timestamptz default now()
);
create index on foods (name_normalized);
-- Búsqueda difusa por nombre (para resolver ambigüedad):
create extension if not exists pg_trgm;
create index foods_name_trgm on foods using gin (name_normalized gin_trgm_ops);

-- Alias / sinónimos de alimentos (mapea nombres coloquiales a un food_id)
create table food_aliases (
  id            bigserial primary key,
  food_id       bigint references foods(id) on delete cascade,
  alias         text not null,
  alias_normalized text not null
);
create index on food_aliases (alias_normalized);

-- Registros de consumo (log)
create table intake_logs (
  id            bigserial primary key,
  user_id       bigint references users(id) on delete cascade,
  food_id       bigint references foods(id),
  food_name     text not null,                 -- copia por si se borra el alimento
  meal          text check (meal in ('desayuno','almuerzo','comida','merienda','cena','otros')),
  quantity      numeric not null,              -- cantidad consumida
  unit          text not null check (unit in ('g','ml')),
  kcal          numeric,                        -- calculado y guardado (snapshot)
  protein_g     numeric,
  carbs_g       numeric,
  fat_g         numeric,
  fiber_g       numeric,
  micros_json   jsonb,                          -- resto de micros calculados
  consumed_at   date not null default current_date,
  created_at    timestamptz default now()
);
create index on intake_logs (user_id, consumed_at);
```

Entrega también:
- Un script de **importación del Excel → tabla `foods`** (`scripts/import_foods.py`) que lea un
  `.xlsx`/`.csv`, normalice nombres (minúsculas, sin tildes), valide que los valores nutricionales
  están por 100 g/ml y haga `upsert`. Debe ser tolerante a columnas faltantes y avisar de filas
  inválidas sin abortar toda la carga.
- Políticas RLS básicas (cada usuario solo ve sus `intake_logs` y `user_goals`).

> Nota: aún no tengo el Excel subido. Diseña el importador de forma flexible; cuando te pase el
> archivo, adaptaremos el mapeo de columnas. Asume por ahora las columnas del esquema anterior.

### Fase 2 — Registro de alimentos por lenguaje natural
Flujo cuando el usuario escribe algo como *"me comí 150g de pollo a la plancha y un vaso de leche"*:

1. **Extracción con GPT-5.4 nano** → devuelve JSON estructurado, por ejemplo:
   ```json
   {
     "items": [
       {"raw_text": "pollo a la plancha", "quantity": 150, "unit": "g", "meal_hint": null},
       {"raw_text": "un vaso de leche", "quantity": 250, "unit": "ml", "meal_hint": null}
     ],
     "needs_clarification": []
   }
   ```
   - Si falta la cantidad o la unidad, o el texto es ambiguo, el ítem entra en `needs_clarification`.
   - Convierte medidas coloquiales ("un vaso", "una cucharada") a g/ml con una tabla de referencia
     configurable, pero **confirma con el usuario** si la conversión es dudosa.
2. **Resolución en la BD:** por cada ítem, busca en `foods` + `food_aliases` (match exacto normalizado
   y, si no, difuso con `pg_trgm`). Si hay **varias coincidencias plausibles**, el bot muestra
   botones inline (`InlineKeyboard`) para que el usuario elija el alimento correcto.
3. **Cálculo:** `valor = valor_100 * cantidad / 100`. Calcula kcal, macros y micros.
4. **Confirmación y guardado:** muestra un resumen ("Pollo plancha 150g → 248 kcal, 46g prot…"),
   deja confirmar o corregir la comida (meal) y guarda en `intake_logs`.

### Fase 3 — Consultas, corrección y resúmenes
Comandos / intenciones a soportar:
- `/hoy` → consumo total del día por macros + desglose por comida.
- `/falta` → cuánto queda para los objetivos (`user_goals`) del día.
- `/resumen dia` y `/resumen semana` → agregados y tendencia (texto claro, opcionalmente un gráfico).
- `/borrar` y `/editar` → listar los últimos registros con botones para eliminar o corregir cantidad/alimento.
- `/objetivos` → fijar o actualizar kcal y macros objetivo.
- Manejo de fechas: por defecto el día actual; permitir "ayer" o una fecha concreta.

### Fase 4 — (Futuro, dejar preparado, no implementar aún)
- **Sugerir recetas** a partir de alimentos disponibles / ya registrados.
- **Proponer cantidades** de un conjunto de alimentos para acercarse a un objetivo nutricional
  (problema de optimización simple). Deja los stubs y las interfaces listas.

## [ESPECIFICACIONES]

- Idioma de toda la interacción con el usuario: **español**.
- Código y comentarios en español o inglés, pero consistente en todo el proyecto.
- Async en todo el bot; nada de llamadas bloqueantes en los handlers.
- Todas las llamadas a la API de OpenAI con **timeout, reintentos con backoff** y coste controlado
  (usar el modelo nano, prompts cortos, `max_tokens` ajustado, structured outputs).
- **Los valores nutricionales nunca los inventa la IA**: siempre provienen de la tabla `foods`.
- Idempotencia: registrar dos veces el mismo mensaje no debe duplicar el log sin confirmación.
- Secretos solo por variables de entorno; nada hardcodeado.

## [CRITERIOS DE CALIDAD]

- El bot maneja con elegancia entradas ambiguas, alimentos no encontrados y cantidades ausentes,
  siempre pidiendo aclaración en vez de fallar o inventar.
- Los cálculos nutricionales son correctos (test unitarios sobre la fórmula por 100 g/ml).
- El código está modularizado: capa de bot (handlers), capa de servicios (IA, nutrición),
  capa de datos (repositorios Supabase). Nada de lógica de negocio dentro de los handlers.
- Hay tests (`pytest`) para: parsing del JSON de la IA, cálculo nutricional, resolución de
  alimentos y agregados diarios/semanales. Mockea la API de OpenAI y Supabase.
- Desplegable en Railway sin cambios de código, solo configurando variables de entorno.

## [CASOS LÍMITE A CUBRIR]

- Alimento inexistente en la BD → ofrecer crearlo o buscar similar, no romper.
- Múltiples coincidencias → selección por botones.
- Unidad incompatible (p. ej. "ml" para un sólido) → pedir aclaración.
- Cantidad 0 o negativa, o texto sin ningún alimento → mensaje de ayuda.
- Zona horaria del usuario para "el día de hoy" (guardar tz o asumir una y documentarlo).
- Fallo de la API de OpenAI o de Supabase → mensaje amable + log, sin exponer el error crudo.

## [FORMATO DE RESPUESTA QUE ESPERO DE TI]

1. Empieza proponiendo la **estructura de carpetas** y el plan de fases, y espera mi visto bueno.
2. Implementa **una fase por vez**. Al terminar cada fase: lista de archivos creados/modificados,
   cómo probarla en local y qué falta para la siguiente.
3. Entrega el código en archivos reales (no solo en el chat) y mantén `README.md` y `.env.example`
   actualizados en cada fase.
4. Señala cualquier suposición que hayas tenido que hacer.

## [VERIFICACIÓN FINAL]

Antes de dar por cerrada cada fase, comprueba: (a) que corre en local con polling, (b) que los tests
pasan, (c) que no hay secretos hardcodeados, (d) que los cálculos nutricionales están validados con
al menos un caso conocido, y (e) que las entradas ambiguas piden aclaración en lugar de fallar.
