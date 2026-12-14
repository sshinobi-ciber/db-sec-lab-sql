-- Fase 5: cifrado en reposo de la columna email con pgcrypto.
-- Se ejecuta como administrador sobre el entorno fortificado:
--   docker compose exec -T postgres psql -U postgres -d postgres < f5_pgcrypto.sql
-- La clave debe coincidir con PG_ENC_KEY del servicio app en docker-compose.yml.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Columna nueva con el email cifrado (OpenPGP simétrico)
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS email_enc BYTEA;
UPDATE usuarios SET email_enc = pgp_sym_encrypt(email, 'Pass#Demo2025');

-- Comprobación: con la clave correcta se recupera el email original
SELECT id, nombre, pgp_sym_decrypt(email_enc, 'Pass#Demo2025') AS email FROM usuarios ORDER BY id;

-- Se elimina la columna en claro y se reescribe la tabla para que no queden restos en disco
ALTER TABLE usuarios ALTER COLUMN email_enc SET NOT NULL;
ALTER TABLE usuarios DROP COLUMN email;
VACUUM FULL usuarios;

\d usuarios
SELECT id, nombre, left(encode(email_enc, 'hex'), 40) || '...' AS email_enc, rol FROM usuarios ORDER BY id;
