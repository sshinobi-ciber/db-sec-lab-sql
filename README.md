# Hardening de bases de datos relacionales (PostgreSQL y MySQL) con Python

Actividad 2 de Seguridad en Bases de Datos (UNIR). Laboratorio con PostgreSQL 15 y MySQL 8 en Docker y una pequeña aplicación en Python que trabaja contra las dos bases de datos.

Primero se monta un entorno inseguro a propósito, después se ataca (inyección SQL y acceso directo sin credenciales) y, por último, se aplican las defensas hasta comprobar que los mismos ataques dejan de funcionar: consultas parametrizadas, usuarios con mínimo privilegio, cierre de puertos, auditoría con pgaudit y logs de MySQL, TLS, cifrado en reposo con pgcrypto y backups con restauración.

> ⚠️ **Solo para laboratorio.** El entorno de la Fase 0 es vulnerable a propósito. Las contraseñas que aparecen en los ficheros son de prueba y no se usan en ningún otro sitio. Los números de tarjeta son tarjetas de prueba públicas.

El informe completo, con todas las capturas, está en `Ochoa_Castro_Angel_SegBD_Lab02.pdf` (entregado aparte).

## Estructura

```
.
├─ docker-compose.vulnerable.yml   # Fase 0: entorno inseguro (trust, root sin contraseña, puertos abiertos)
├─ docker-compose.yml              # Estado final fortificado (Fases 3 a 5)
├─ init_postgres.sql               # Tabla usuarios, usuario appuser con permisos mínimos y extensión pgaudit
├─ init_mysql.sql                  # Tablas productos y clientes, usuario app solo sobre tienda.productos
├─ init_hba.sh                     # Obliga a usar TLS en las conexiones de red (hostssl)
├─ f5_pgcrypto.sql                 # Fase 5: cifra la columna email con pgcrypto y borra la columna en claro
├─ postgres/
│  └─ Dockerfile                   # postgres:15 + pgaudit
├─ mysql/
│  └─ logging.cnf                  # general log, slow log y log de errores detallado
├─ app/
│  ├─ vulnerable.py                # Consultas con f-strings y conexión como superusuario
│  ├─ seguro.py                    # Consultas parametrizadas, validación, TLS y email cifrado
│  ├─ requirements.txt
│  └─ Dockerfile                   # python:3.11-slim
├─ certs/                          # Aquí se genera el certificado (no se sube al repo)
└─ backups/                        # Aquí se guardan los backups (no se suben al repo)
```

## Requisitos

- Docker y Docker Compose v2.
- Cliente de PostgreSQL (`psql`) y de MySQL. En Debian/Parrot no existe `mysql-client`, así que se usa `mariadb-client`, que funciona igual contra MySQL 8 (con `--skip-ssl`).
- Python 3 con `venv` para lanzar la app vulnerable desde el host.
- `openssl` y `nmap`.

```bash
sudo apt update
sudo apt install -y mariadb-client postgresql-client python3-venv python3-pip openssl gnupg nmap tcpdump jq
```

## Fase 0: entorno vulnerable

Levantamos el entorno inseguro, que publica los puertos 5432 y 3306 en el host:

```bash
docker compose -f docker-compose.vulnerable.yml up -d --build
docker compose -f docker-compose.vulnerable.yml ps
```

Comprobamos que los datos de prueba están cargados, sin pedir contraseña:

```bash
docker compose -f docker-compose.vulnerable.yml exec postgres psql -U postgres -c "SELECT * FROM usuarios;"
docker compose -f docker-compose.vulnerable.yml exec mysql mysql -uroot tienda -e "SELECT * FROM productos; SELECT * FROM clientes;"
```

La app vulnerable se lanza desde el host:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r app/requirements.txt
python app/vulnerable.py
```

El menú permite dar de alta, listar, buscar, modificar y borrar usuarios (PostgreSQL) y listar y buscar productos (MySQL), así que el CRUD se puede probar desde ahí.

## Fase 1: reconocimiento

```bash
nmap -sV -p 5432,3306 127.0.0.1
docker compose -f docker-compose.vulnerable.yml exec postgres tail -n 3 /var/lib/postgresql/data/pg_hba.conf
docker compose -f docker-compose.vulnerable.yml exec mysql mysql -uroot -e "SELECT user, host, authentication_string = '' AS sin_password FROM mysql.user;"
docker compose -f docker-compose.vulnerable.yml exec postgres psql -U postgres -c "\du"
docker compose -f docker-compose.vulnerable.yml exec mysql mysql -uroot -e "SHOW GRANTS FOR 'root'@'%';"
```

## Fase 2: ataques (solo contra este laboratorio)

Desde `python app/vulnerable.py`:

| Ataque | Opción del menú | Payload |
|---|---|---|
| SQLi en SELECT | Buscar usuario | `' OR '1'='1` |
| SQLi con UNION (contraseñas) | Buscar usuario | `' UNION SELECT id, nombre, password FROM usuarios --` |
| SQLi en INSERT (escalada a admin) | Alta de usuario, campo contraseña | `x', 'admin') --` |
| SQLi con UNION en MySQL (tarjetas) | Buscar producto | `' UNION SELECT id, nombre, tarjeta FROM clientes -- ` (con espacio final) |

Acceso directo desde el host, sin credenciales:

```bash
psql -h 127.0.0.1 -U postgres -c "SELECT * FROM usuarios;"
mysql -h 127.0.0.1 -u root --skip-ssl tienda -e "SELECT * FROM clientes;"
```

Al terminar, se borra el entorno vulnerable con sus volúmenes:

```bash
docker compose -f docker-compose.vulnerable.yml down -v
```

## Fases 3 y 4: entorno fortificado con TLS y auditoría

Antes de levantarlo hay que generar el certificado autofirmado. El CN y el SAN son `postgres`, que es el nombre con el que la app se conecta, para poder usar `sslmode=verify-full`. La clave privada tiene que ser del usuario de PostgreSQL dentro del contenedor (UID 999) y tener permisos 600:

```bash
mkdir -p certs backups
openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout certs/server.key -out certs/server.crt \
  -subj "/CN=postgres" -addext "subjectAltName=DNS:postgres,DNS:localhost"
sudo chown 999:999 certs/server.key
sudo chmod 600 certs/server.key
chmod 755 init_hba.sh
chmod 644 mysql/logging.cnf
```

Levantamos el entorno fortificado (sin puertos publicados, con contraseñas, pgaudit, logs de MySQL y TLS obligatorio):

```bash
docker compose up -d --build
docker compose logs postgres | grep -E "pgaudit|ready to accept"
```

Comprobaciones:

```bash
# Puertos cerrados
nmap -sV -p 5432,3306 127.0.0.1

# RBAC: appuser no puede borrar tablas, crear roles ni leer ficheros del servidor
docker compose exec postgres psql -U appuser -d postgres -c "SELECT id, nombre FROM usuarios;" -c "DROP TABLE usuarios;"

# El usuario app de MySQL solo ve tienda.productos
docker compose exec mysql mysql -uapp -p'Fuerte#2025' tienda -e "SELECT * FROM productos; SELECT * FROM clientes;"

# Configuración de auditoría y TLS
docker compose exec postgres psql -U postgres -c "SHOW ssl;" -c "SHOW shared_preload_libraries;" -c "SHOW pgaudit.log;"
docker compose exec mysql mysql -uroot -p'MyR00t#2025!' -e "SHOW VARIABLES WHERE Variable_name IN ('general_log','slow_query_log');"
```

## Fase 5: cifrado en reposo con pgcrypto

Ciframos la columna `email` con `pgp_sym_encrypt`, guardamos el resultado en `email_enc` y borramos la columna en claro (con `VACUUM FULL` para que no queden restos en disco):

```bash
docker compose exec -T postgres psql -U postgres -d postgres < f5_pgcrypto.sql
```

La clave de cifrado solo la tiene la aplicación, en la variable `PG_ENC_KEY` del servicio `app`. No está ni en el código ni en el contenedor de la base de datos.

Lanzamos la app segura dentro de la red de Docker. Conecta como `appuser` y `app`, usa TLS con `verify-full` y descifra los emails al listarlos:

```bash
docker compose run --rm app python seguro.py
```

Para ver la negociación TLS, con la app abierta en otra terminal:

```bash
docker compose exec postgres psql -U postgres -c "SELECT a.usename, a.client_addr, s.ssl, s.version, s.cipher, s.bits FROM pg_stat_ssl s JOIN pg_stat_activity a USING (pid) WHERE a.usename = 'appuser';"
```

## Fase 6: backups y restauración

```bash
# Huella de los datos antes del backup
docker compose exec postgres psql -U postgres -c "SELECT count(*) AS filas, md5(string_agg(id || nombre || encode(email_enc, 'hex') || password || rol, ',' ORDER BY id)) AS huella FROM usuarios;"

# Backup de PostgreSQL y su hash
docker compose exec -T postgres pg_dump -U postgres -F c postgres > backups/backup_pg.dump
sha256sum backups/backup_pg.dump | tee backups/backup_pg.dump.sha256

# Desastre y restauración
docker compose exec postgres psql -U postgres -c "DROP TABLE usuarios;"
sha256sum -c backups/backup_pg.dump.sha256
docker compose exec -T postgres pg_restore -U postgres -d postgres --clean --if-exists < backups/backup_pg.dump

# Backup y restauración de MySQL
docker compose exec -T mysql mysqldump -uroot -p'MyR00t#2025!' --single-transaction tienda > backups/backup_mysql.sql
sha256sum backups/backup_mysql.sql | tee backups/backup_mysql.sql.sha256
docker compose exec mysql mysql -uroot -p'MyR00t#2025!' tienda -e "DROP TABLE productos, clientes;"
docker compose exec -T mysql mysql -uroot -p'MyR00t#2025!' tienda < backups/backup_mysql.sql
```

Al repetir la huella después de restaurar, el número de filas y el hash coinciden con los de antes.

## Fase 7: verificación final

- `python app/vulnerable.py` desde el host ya no conecta, porque no hay puertos publicados.
- En `seguro.py`, los payloads de los buscadores se rechazan en la validación de entrada.
- En el alta, la contraseña `x', 'admin') --` se guarda como texto literal y el usuario queda como `cliente`.
- `psql` y `mysql` desde el host no pueden conectar.
- Los intentos quedan registrados:

```bash
docker compose logs postgres | grep -E "AUDIT|FATAL" | tail -n 20
docker compose exec mysql tail -n 20 /var/lib/mysql/general.log
```

## Resultado

| Ataque o punto débil | Antes | Después |
|---|---|---|
| SQLi en SELECT | Devuelve todos los usuarios | Rechazado; la consulta va parametrizada |
| SQLi con UNION en PostgreSQL | Saca las contraseñas | Rechazado |
| SQLi en INSERT | El atacante queda como admin | Queda como cliente; el payload se guarda como texto |
| SQLi con UNION en MySQL | Saca las tarjetas | Rechazado, y `app` no tiene permisos sobre `clientes` |
| Acceso directo desde el host | Sin contraseña | Puertos cerrados |
| Tráfico app y PostgreSQL | En claro | TLS 1.3 con `verify-full` |
| Email de los usuarios | En claro | Cifrado con pgcrypto |
| Registro de actividad | Ninguno | pgaudit, `log_connections` y general log de MySQL |

## Limpieza

```bash
docker compose down -v
```

## Nota sobre los logs

Con pgaudit activo, el INSERT que cifra el email aparece en el log con el email, la clave y la contraseña en claro: pgcrypto cifra dentro del servidor y psycopg2 envía la consulta ya montada. En un entorno real habría que cifrar en la propia aplicación, usar un driver que envíe los parámetros aparte (psycopg 3) o restringir el acceso a los logs. Está explicado en el informe, en la Fase 5.
