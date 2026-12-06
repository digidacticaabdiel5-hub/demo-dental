# Clínica Dental Demo — web con base de datos (datos ficticios)

Sitio de un consultorio dental inventado, publicado con **GitHub Pages** y con base de datos en **Supabase** (Postgres).
Cada `git push` a `main` actualiza la web: https://digidacticaabdiel5-hub.github.io/demo-dental/

## Qué guarda la base

```
pacientes 1──N citas N──1 dentistas
                 │
                 N──1 servicios
                 │
                 1──0..1 resenas
```

| Tabla | Para qué sirve |
|---|---|
| `pacientes` | nombre y teléfono (único): si alguien vuelve, se reconoce |
| `dentistas` | el equipo y el "Con quién" al reservar |
| `servicios` | lista, duración y precio; se edita desde el panel |
| `citas` | paciente + dentista + servicio + fecha y hora + estado; `user_id` = la cuenta que la apartó (si tenía sesión) |
| `resenas` | 1–5 estrellas y comentario; solo de citas atendidas |
| `ajustes`, `horario` | horas que se ofrecen y turnos de cada día |
| `perfiles` | nombre y teléfono del paciente con cuenta (`id`, `user_id` = dueño). Sin contraseñas: las cuentas las maneja Supabase Auth |
| `administradores` | qué usuarios de Supabase pueden entrar al panel |
| `intentos` | límite anti-abuso (la IP se guarda como resumen, nunca tal cual) |

Todo está en [`supabase/esquema.sql`](supabase/esquema.sql): tablas, índices, vistas, funciones, un *trigger* y las reglas de seguridad.

## Cómo está protegida
La web usa la **llave pública** de Supabase. Es pública a propósito: lo que protege los datos son las reglas **RLS** (seguridad por fila).
- El público **no puede leer** pacientes, citas ni reseñas sin publicar. Solo llama a funciones que validan todo dentro de la base: `disponibilidad()`, `apartar_cita()`, `sitio_publico()`, `ver_resena()` y `dejar_resena()`.
- Un índice único impide dos citas del mismo dentista a la misma hora, aunque lleguen al mismo tiempo.
- Al marcar una cita "atendida", un *trigger* crea su enlace único de reseña. Sin ese enlace no se puede opinar, y solo se puede una vez.
- El panel exige iniciar sesión **y** estar en la tabla `administradores`. Un usuario cualquiera con sesión ve 0 filas.
- **RLS por usuario (Tarea 6):** en `perfiles` cada quien solo puede **insertar, leer y editar su propio registro** (`user_id = auth.uid()`), y en `citas` y `resenas` solo **lee las suyas**. Probado con dos cuentas: B no ve nada de A y no puede guardar a nombre de A.
- **Cuentas de pacientes:** `mis_citas()` y `cancelar_mi_cita()` solo funcionan con sesión y filtran por `user_id = auth.uid()`: cada paciente ve y cancela **solo las citas que apartó con su cuenta**. Se liga la cita y no el teléfono (que nadie verifica), para que nadie pueda ver citas ajenas escribiendo un número.

## Puesta en marcha (una sola vez)
1. **Crear la base:** en Supabase → **SQL Editor** → pega todo `supabase/esquema.sql` → **Run**.
2. **Conectar la web:** en **Project Settings → API** copia la *Project URL* y la *anon / publishable key* y pégalas en `config.js` (`supabase.url` y `supabase.anonKey`). **Nunca** la `service_role`.
3. **Crear la cuenta del panel:** en **Authentication → Users → Add user**, con tu correo y una contraseña, marcando *Auto Confirm User*. Luego en el SQL Editor:
   ```sql
   insert into administradores (user_id)
   select id from auth.users where email = 'TU_CORREO';
   ```
4. **Cuentas de pacientes:** en **Authentication → Sign In / Providers** deja activado *Allow new users to sign up* (es seguro: el panel depende de la tabla `administradores`, no de tener cuenta). Para la demo, desactiva *Confirm email*: el correo de Supabase sin SMTP propio solo llega a los miembros de tu equipo. En **Authentication → URL Configuration** pon como *Site URL* la dirección de la web y agrega `https://digidacticaabdiel5-hub.github.io/demo-dental/**` en *Redirect URLs*.
5. **Publicar:** `git add .`, `git commit` y `git push`. GitHub Pages se actualiza en uno o dos minutos.

## Páginas
- `index.html`: la web, con reserva que elige dentista y la sección de reseñas al final.
- `admin.html`: el panel. Tiene citas, historial, reseñas (publicar u ocultar), servicios (editar y agregar) y **estadísticas** con el SQL de cada vista.
- `resena.html?t=…`: donde el paciente deja su reseña. El enlace lo manda el panel por WhatsApp.
- `mis-citas.html`: el paciente crea su cuenta o entra y sale con su correo. Ve **su próxima cita** destacada, **sus datos** (nombre, teléfono, correo, cliente desde, cuántas citas lleva) y los puede editar (se guardan en su cuenta de Supabase Auth, `user_metadata`). También ve sus citas próximas y anteriores, cancela (hasta 1 hora antes) y deja su reseña. Si tiene sesión, la reserva de `index.html` llena su nombre y teléfono y liga la cita a su cuenta.

Si `config.js` no tiene los datos de Supabase o la base no responde, la web sigue funcionando como antes: las citas abren WhatsApp.

## Notas
- Lleva `noindex`: Google no debería listarlo.
- Todos los datos son ficticios. No se guardan datos de salud.
- El aviso de privacidad es solo de ejemplo.
