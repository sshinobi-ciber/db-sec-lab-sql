CREATE TABLE usuarios (
  id       SERIAL PRIMARY KEY,
  nombre   VARCHAR(50)  NOT NULL,
  email    VARCHAR(100) NOT NULL,
  password VARCHAR(100) NOT NULL,
  rol      VARCHAR(20)  NOT NULL DEFAULT 'cliente'
);

INSERT INTO usuarios (nombre, email, password, rol) VALUES
  ('alice', 'alice@tienda.local', 'alice123', 'admin'),
  ('bob',   'bob@tienda.local',   'bob123',   'cliente'),
  ('carol', 'carol@tienda.local', 'carol123', 'cliente');

CREATE ROLE appuser LOGIN PASSWORD 'Fuerte#2025';
GRANT CONNECT ON DATABASE postgres TO appuser;
GRANT USAGE ON SCHEMA public TO appuser;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO appuser;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO appuser;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO appuser;
-- ✅ F4: extensión de auditoría
CREATE EXTENSION IF NOT EXISTS pgaudit;
