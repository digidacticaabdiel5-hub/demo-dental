"""
Deja listo el proyecto de Supabase en un solo paso, con la Management API:
  1. corre supabase/esquema.sql (se puede correr varias veces);
  2. activa el registro de cuentas nuevas;
  3. apaga "Confirm email" (sin SMTP propio, el correo de Supabase solo llega a tu equipo);
  4. pone la Site URL y agrega la web a Redirect URLs (sin borrar las que ya haya).

Uso:   py supabase/aplicar.py
Token: créalo en https://supabase.com/dashboard/account/tokens (empieza con sbp_).
       El script lo pide sin mostrarlo y NO lo guarda. Bórralo al terminar.
       Nunca lo pongas en el código ni en el repositorio: da acceso a todos tus proyectos.
"""
import getpass
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")   # los mensajes de error también llevan acentos

PROYECTO = "tfvmnqhdfinaviqvvwmx"                      # el "ref" que aparece en la URL del proyecto
WEB = "https://digidacticaabdiel5-hub.github.io/demo-dental/"
API = f"https://api.supabase.com/v1/projects/{PROYECTO}"
SQL = Path(__file__).with_name("esquema.sql")


def pedir(metodo, ruta, token, cuerpo=None):
    """Llama a la Management API y regresa el JSON. Si falla, termina con el error de Supabase."""
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(API + ruta, data=datos, method=metodo, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "demo-dental-setup/1.0",
    })
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            texto = r.read().decode()
            return json.loads(texto) if texto.strip() else None
    except urllib.error.HTTPError as e:
        detalle = e.read().decode(errors="replace")[:800]
        sys.exit(f"\n✘ Supabase respondió {e.code} en {metodo} {ruta}:\n{detalle}")
    except urllib.error.URLError as e:
        sys.exit(f"\n✘ No hubo conexión con Supabase: {e.reason}")


def main():
    token = os.environ.get("SUPABASE_ACCESS_TOKEN") or getpass.getpass(
        "Pega tu token personal de Supabase (no se verá al pegarlo) y presiona Enter: ").strip()
    if not token.startswith("sbp_"):
        sys.exit("Ese no parece un token personal: empiezan con sbp_. No se cambió nada.")

    print("\n1/4 Leyendo la configuración actual de Auth…")
    auth = pedir("GET", "/config/auth", token)
    actuales = [u.strip() for u in (auth.get("uri_allow_list") or "").split(",") if u.strip()]
    redireccion = WEB + "**"
    lista = actuales + ([redireccion] if redireccion not in actuales else [])
    cambios = {
        "disable_signup": False,          # permitir cuentas nuevas de pacientes
        "mailer_autoconfirm": True,       # = "Confirm email" apagado
        "site_url": WEB,
        "uri_allow_list": ",".join(lista),
    }
    nombres = {"disable_signup": "Registro desactivado", "mailer_autoconfirm": "Confirmar correo automático",
               "site_url": "Site URL", "uri_allow_list": "Redirect URLs"}
    print("\nEsto es lo que va a cambiar:")
    for k, nuevo in cambios.items():
        antes = auth.get(k)
        marca = "  (igual)" if antes == nuevo else ""
        print(f"  · {nombres[k]}: {antes!r}  →  {nuevo!r}{marca}")
    print(f"  · Base de datos: correr {SQL.name} ({len(SQL.read_text(encoding='utf-8').splitlines())} líneas)")

    if input("\n¿Aplicar? (s/n): ").strip().lower() not in ("s", "si", "sí"):
        sys.exit("No se cambió nada.")

    print("\n2/4 Corriendo esquema.sql…")
    pedir("POST", "/database/query", token, {"query": SQL.read_text(encoding="utf-8")})
    print("    ✔ listo")

    print("3/4 Configurando Auth…")
    pendientes = {k: v for k, v in cambios.items() if auth.get(k) != v}
    if pendientes:                        # este paso necesita el permiso "Project settings"
        pedir("PATCH", "/config/auth", token, pendientes)
        print("    ✔ listo")
    else:
        print("    ✔ ya estaba bien, no se cambió nada")

    print("4/4 Comprobando…")
    fila = pedir("POST", "/database/query", token, {"query": """
        select (select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
                 where n.nspname = 'public' and p.proname in ('mis_citas', 'cancelar_mi_cita'))::int as funciones,
               exists (select 1 from information_schema.columns
                        where table_schema = 'public' and table_name = 'citas' and column_name = 'user_id') as columna
    """})[0]
    auth = pedir("GET", "/config/auth", token)
    pruebas = [
        ("columna citas.user_id", fila["columna"] is True),
        ("funciones mis_citas y cancelar_mi_cita", fila["funciones"] == 2),
        ("registro de cuentas activado", auth.get("disable_signup") is False),
        ("Confirm email apagado", auth.get("mailer_autoconfirm") is True),
        ("Site URL", auth.get("site_url") == WEB),
        ("Redirect URL de la web", redireccion in (auth.get("uri_allow_list") or "")),
    ]
    for nombre, ok in pruebas:
        print(f"    {'✔' if ok else '✘'} {nombre}")
    if not all(ok for _, ok in pruebas):
        sys.exit("\nAlgo no quedó. Revisa los ✘ de arriba.")
    print("\nTodo listo. Ya puedes borrar el token en https://supabase.com/dashboard/account/tokens")


if __name__ == "__main__":
    main()
