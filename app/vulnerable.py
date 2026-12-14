import os
import psycopg2
import pymysql

PG_HOST = os.getenv("PG_HOST", "localhost")
MY_HOST = os.getenv("MY_HOST", "127.0.0.1")

# ❌ Superusuarios y sin contraseña real
pg = psycopg2.connect(host=PG_HOST, dbname="postgres", user="postgres", password="postgres")
pg.autocommit = True
my = pymysql.connect(host=MY_HOST, user="root", password="", database="tienda", autocommit=True)


def ejecutar(conn, sql):
    print(f"[SQL] {sql}")
    try:
        cur = conn.cursor()
        cur.execute(sql)
        if cur.description:
            for fila in cur.fetchall():
                print("   ", fila)
        else:
            print(f"    OK ({cur.rowcount} filas afectadas)")
    except Exception as e:
        print(f"    ERROR: {e}")


def listar_usuarios():
    ejecutar(pg, "SELECT id, nombre, email, rol FROM usuarios ORDER BY id;")

def buscar_usuario():
    nombre = input("Nombre a buscar: ")
    ejecutar(pg, f"SELECT id, nombre, email FROM usuarios WHERE nombre = '{nombre}';")  # ❌ SQLi

def alta_usuario():
    nombre = input("Nombre: ")
    email = input("Email: ")
    password = input("Password: ")
    ejecutar(pg, f"INSERT INTO usuarios (nombre, email, password, rol) "
                 f"VALUES ('{nombre}', '{email}', '{password}', 'cliente');")          # ❌ SQLi

def cambiar_email():
    uid = input("ID del usuario: ")
    email = input("Nuevo email: ")
    ejecutar(pg, f"UPDATE usuarios SET email = '{email}' WHERE id = {uid};")          # ❌ SQLi

def borrar_usuario():
    uid = input("ID del usuario a borrar: ")
    ejecutar(pg, f"DELETE FROM usuarios WHERE id = {uid};")                           # ❌ SQLi

def listar_productos():
    ejecutar(my, "SELECT id, nombre, precio, stock FROM productos;")

def buscar_producto():
    q = input("Producto a buscar: ")
    ejecutar(my, f"SELECT id, nombre, precio FROM productos WHERE nombre LIKE '%{q}%';")  # ❌ SQLi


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
    print("\n=== Tienda (VULNERABLE) ===")
    for k, (texto, _) in MENU.items():
        print(f" {k}. {texto}")
    print(" 0. Salir")
    op = input("> ").strip()
    if op == "0":
        break
    if op in MENU:
        MENU[op][1]()
