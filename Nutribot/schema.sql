-- NutriBot — esquema de Supabase (Postgres)
--
-- Diferencias deliberadas frente a la plantilla original del prompt: las columnas de
-- micronutrientes de `foods` se ajustaron a los 19 nutrientes que realmente reporta la fuente
-- (Tabla de composición química de los alimentos, USFQ 2021) en vez de incluir columnas
-- especulativas (azúcar, sal, magnesio, vitamina D) que esa fuente no mide. Ver Fósforo, que
-- sí está en la fuente y faltaba en la plantilla original.

create schema if not exists extensions;
create extension if not exists pg_trgm with schema extensions;

-- Usuarios (uno por chat de Telegram)
create table users (
  id            bigint primary key,            -- telegram user id
  username      text,
  first_name    text,
  locale        text default 'es',
  timezone      text default 'America/Guayaquil',  -- ver Fase 3: "el día de hoy" del usuario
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

-- Fuentes bibliográficas citadas por cada alimento (hoja "Fuentes" del Excel)
create table food_sources (
  code          text primary key,   -- '1'..'9'
  name          text not null,
  detail        text
);

-- Catálogo de alimentos, cargado desde la Tabla de Composición de Alimentos del Ecuador 2021.
-- Valores nutricionales SIEMPRE por 100 g / 100 ml de porción comestible para normalizar el cálculo.
-- Las columnas en NULL significan "sin dato reportado en la fuente", nunca "cero".
create table foods (
  id                bigserial primary key,
  name              text not null,
  name_en           text,
  name_en_key       text generated always as (coalesce(name_en, '')) stored,
  name_normalized   text not null,               -- minúsculas, sin tildes, para búsqueda
  category          text not null check (category in (
                      'Cereales, tubérculos y plátanos', 'Frutas', 'Vegetales', 'Leguminosas',
                      'Carnes y embutidos', 'Pescados y mariscos', 'Lácteos',
                      'Grasas y frutos secos', 'Azúcares', 'Snacks', 'Alimentos expresados en 100 ml'
                    )),
  source_code       text references food_sources(code),
  source_page       int,                          -- página del PDF original, trazabilidad
  dup_seq           int not null default 1,        -- desambigua alimentos duplicados en la fuente
                                                     -- (p.ej. dos "Fréjol, negro, grano seco, crudo"
                                                     -- con el mismo nombre/fuente pero valores distintos)
  unit_base         text not null default 'g' check (unit_base in ('g','ml')),
  kcal_100          numeric,                        -- nullable: 1 alimento de la fuente no reporta energía
  protein_100       numeric,
  fat_100           numeric,
  carbs_100         numeric,
  fiber_100         numeric,
  fat_sat_100       numeric,                        -- AGS
  fat_mono_100      numeric,                        -- AGM
  fat_poly_100      numeric,                        -- AGPI
  cholesterol_100   numeric,
  calcium_100       numeric,
  phosphorus_100    numeric,
  iron_100          numeric,
  potassium_100     numeric,
  sodium_100        numeric,
  zinc_100          numeric,
  vit_c_100         numeric,
  vit_a_100         numeric,                        -- µg ERE
  folate_100        numeric,                         -- µg
  vit_b12_100       numeric,                          -- µg
  created_at        timestamptz default now(),
  unique (name_normalized, source_code, name_en_key, dup_seq)
);
create index on foods (name_normalized);
-- Búsqueda difusa por nombre (para resolver ambigüedad):
create index foods_name_trgm on foods using gin (name_normalized gin_trgm_ops);
create index on foods (category);

-- Alias / sinónimos de alimentos (mapea nombres coloquiales a un food_id)
create table food_aliases (
  id                bigserial primary key,
  food_id           bigint references foods(id) on delete cascade,
  alias             text not null,
  alias_normalized  text not null
);
create index on food_aliases (alias_normalized);
create index food_aliases_trgm on food_aliases using gin (alias_normalized gin_trgm_ops);

-- Registros de consumo (log)
create table intake_logs (
  id            bigserial primary key,
  user_id       bigint references users(id) on delete cascade,
  food_id       bigint references foods(id),
  food_name     text not null,                 -- copia por si se borra o cambia el alimento
  meal          text check (meal in ('desayuno','almuerzo','comida','merienda','cena','otros')),
  quantity      numeric not null check (quantity > 0),
  unit          text not null check (unit in ('g','ml')),
  kcal          numeric,                        -- calculado y guardado (snapshot)
  protein_g     numeric,
  carbs_g       numeric,
  fat_g         numeric,
  fiber_g       numeric,
  micros_json   jsonb,                          -- resto de micros calculados (snapshot)
  consumed_at   date not null default current_date,
  created_at    timestamptz default now()
);
create index on intake_logs (user_id, consumed_at);

-- Row Level Security
-- El bot accede a Supabase con la service role key desde el backend (no hay JWT por usuario:
-- la identidad viene de Telegram, no de Supabase Auth), así que la service role siempre
-- bypassea RLS. Estas políticas son defensa en profundidad: si alguna vez se expusiera la
-- clave anon/pública, esas tablas quedan bloqueadas por completo en vez de legibles/editables.
alter table user_goals enable row level security;
alter table intake_logs enable row level security;
alter table users enable row level security;
-- Sin políticas permisivas para anon/authenticated => acceso denegado por defecto a esos roles.

-- Búsqueda de alimentos para la Fase 2 (resolución de texto libre -> food_id):
-- coincidencia exacta primero, luego similitud por trigramas (pg_trgm). food_aliases queda
-- listo en el esquema para curar sinónimos a futuro, pero aún no tiene datos (Fase 2 solo
-- resuelve contra `foods`).
create or replace function search_foods(search_term text, match_limit int default 5)
returns table (
  id                bigint,
  name              text,
  name_en           text,
  category          text,
  unit_base         text,
  kcal_100          numeric,
  protein_100       numeric,
  fat_100           numeric,
  carbs_100         numeric,
  fiber_100         numeric,
  fat_sat_100       numeric,
  fat_mono_100      numeric,
  fat_poly_100      numeric,
  cholesterol_100   numeric,
  calcium_100       numeric,
  phosphorus_100    numeric,
  iron_100          numeric,
  potassium_100     numeric,
  sodium_100        numeric,
  zinc_100          numeric,
  vit_c_100         numeric,
  vit_a_100         numeric,
  folate_100        numeric,
  vit_b12_100       numeric,
  match_score       real
)
language sql stable
set search_path = public, extensions
as $$
  select
    f.id, f.name, f.name_en, f.category, f.unit_base,
    f.kcal_100, f.protein_100, f.fat_100, f.carbs_100, f.fiber_100,
    f.fat_sat_100, f.fat_mono_100, f.fat_poly_100, f.cholesterol_100,
    f.calcium_100, f.phosphorus_100, f.iron_100, f.potassium_100, f.sodium_100,
    f.zinc_100, f.vit_c_100, f.vit_a_100, f.folate_100, f.vit_b12_100,
    case when f.name_normalized = search_term then 1.0
         else similarity(f.name_normalized, search_term) end as match_score
  from foods f
  where f.name_normalized = search_term
     or f.name_normalized % search_term
     or f.name_normalized ilike '%' || search_term || '%'
  order by match_score desc, f.name
  limit match_limit;
$$;

grant execute on function search_foods(text, int) to anon, authenticated, service_role;

-- El catálogo de alimentos (foods/food_aliases/food_sources) no contiene datos personales, pero
-- sin RLS la clave anon también podría ESCRIBIR en él (no solo leer), corrompiendo los cálculos
-- nutricionales de todos los usuarios. Se activa RLS con lectura pública y escritura reservada
-- a la service role (usada por scripts/import_foods.py y por el backend del bot).
alter table foods enable row level security;
alter table food_aliases enable row level security;
alter table food_sources enable row level security;

create policy "foods_public_read" on foods for select to anon, authenticated using (true);
create policy "food_aliases_public_read" on food_aliases for select to anon, authenticated using (true);
create policy "food_sources_public_read" on food_sources for select to anon, authenticated using (true);
