import os
import re
import psycopg2
import pymysql

PG_HOST = os.getenv("PG_HOST", "postgres")
MY_HOST = os.getenv("MY_HOST", "mysql")
ENC_KEY = os.environ["PG_ENC_KEY"]   # ✅ Clave de pgcrypto desde el entorno

# ✅ Usuarios de aplicación con permisos mínimos; credenciales desde variables de entorno
pg = psycopg2.connect(host=PG_HOST, dbname="postgres",
                      user=os.getenv("PG_APP_USER", "appuser"),
                      password=os.environ["PG_APP_PASS"],
                      sslmode=os.getenv("PG_SSLMODE", "verify-full"),        # TLS obligatorio
                      sslrootcert=os.getenv("PG_SSLROOTCERT", "/certs/server.crt"))

pg.autocommit = True
my = pymysql.connect(host=MY_HOST,
                     user=os.getenv("MY_APP_USER", "app"),
                     password=os.environ["MY_APP_PASS"],
                     database="tienda", autocommit=True)

# ✅ Validación de entrada (lista blanca)
NOMBRE_RE = re.compile(r"^[A-Za-z0-9_.-]{1,50}$")
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
PRODUCTO_RE = re.compile(r"^[\w ]{0,50}$")


def valido(valor, patron, campo):
    if not patron.fullmatch(valor):
        print(f"    RECHAZADO: '{campo}' no tiene un formato válido")
        return False
    return True

def leer_id(texto):
    uid = input(texto)
    if not uid.isdigit():
        print("    RECHAZADO: el ID debe ser un número")
        return None
    return int(uid)


def ejecutar(conn, sql, params=()):
    visibles = tuple("***" if p == ENC_KEY else p for p in params)
    print(f"[SQL] {sql}   params={visibles}")
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)                    # ✅ Parametrizado
            if cur.description:
                for fila in cur.fetchall():
                    print("   ", fila)
            else:
                print(f"    OK ({cur.rowcount} filas afectadas)")
    except Exception as e:
        print(f"    ERROR: operación no permitida ({type(e).__name__})")

def listar_usuarios():
    ejecutar(pg, "SELECT id, nombre, pgp_sym_decrypt(email_enc, %s) AS email, rol "
                 "FROM usuarios ORDER BY id", (ENC_KEY,))

def buscar_usuario():
    nombre = input("Nombre a buscar: ")
    if valido(nombre, NOMBRE_RE, "nombre"):
        ejecutar(pg, "SELECT id, nombre, pgp_sym_decrypt(email_enc, %s) "
                     "FROM usuarios WHERE nombre = %s", (ENC_KEY, nombre))

def alta_usuario():
    nombre = input("Nombre: ")
    email = input("Email: ")
    password = input("Password: ")
    if valido(nombre, NOMBRE_RE, "nombre") and valido(email, EMAIL_RE, "email"):
        ejecutar(pg, "INSERT INTO usuarios (nombre, email_enc, password, rol) "
                     "VALUES (%s, pgp_sym_encrypt(%s, %s), %s, 'cliente')",
                 (nombre, email, ENC_KEY, password))

def cambiar_email():
    uid = leer_id("ID del usuario: ")
    email = input("Nuevo email: ")
    if uid is not None and valido(email, EMAIL_RE, "email"):
        ejecutar(pg, "UPDATE usuarios SET email_enc = pgp_sym_encrypt(%s, %s) WHERE id = %s",
                 (email, ENC_KEY, uid))
                 
def borrar_usuario():
    uid = leer_id("ID del usuario a borrar: ")
    if uid is not None:
        ejecutar(pg, "DELETE FROM usuarios WHERE id = %s", (uid,))

def listar_productos():
    ejecutar(my, "SELECT id, nombre, precio, stock FROM productos")

def buscar_producto():
    q = input("Producto a buscar: ")
    if valido(q, PRODUCTO_RE, "producto"):
        ejecutar(my, "SELECT id, nombre, precio FROM productos WHERE nombre LIKE %s", (f"%{q}%",))


MENU = {
    "1": ("Listar usuarios (PostgreSQL)", listar_usuarios),
    "2": ("Buscar usuario por nombre (PostgreSQL)", buscar_usuario),
    "3": ("Alta de usuario (PostgreSQL)", alta_usuario),
    "4": ("Cambiar email de usuario (PostgreSQL)", cambiar_email),
    "5": ("Borrar usuario (PostgreSQL)", borrar_usuario),
    "6": ("Listar productos (MySQL)", listar_productos),
    "7": ("Buscar producto (MySQL)", buscar_producto),
}

while True:
    print("\n=== Tienda (SEGURA) ===")
    for k, (texto, _) in MENU.items():
        print(f" {k}. {texto}")
    print(" 0. Salir")
    op = input("> ").strip()
    if op == "0":
        break
    if op in MENU:
        MENU[op][1]()
