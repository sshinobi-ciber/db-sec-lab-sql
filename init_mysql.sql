USE tienda;

CREATE TABLE productos (
  id     INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(50) NOT NULL,
  precio DECIMAL(8,2) NOT NULL,
  stock  INT NOT NULL
);

CREATE TABLE clientes (
  id      INT AUTO_INCREMENT PRIMARY KEY,
  nombre  VARCHAR(50)  NOT NULL,
  email   VARCHAR(100) NOT NULL,
  tarjeta VARCHAR(19)  NOT NULL
);

INSERT INTO productos (nombre, precio, stock) VALUES
  ('Teclado', 29.99, 50),
  ('Raton',   15.50, 80),
  ('Monitor', 179.00, 12),
  ('Webcam',  45.00, 20);

INSERT INTO clientes (nombre, email, tarjeta) VALUES
  ('alice', 'alice@tienda.local', '4111-1111-1111-1111'),
  ('bob',   'bob@tienda.local',   '5555-5555-5555-4444');

CREATE USER 'app'@'%' IDENTIFIED BY 'Fuerte#2025';
GRANT SELECT, INSERT, UPDATE, DELETE ON tienda.productos TO 'app'@'%';
