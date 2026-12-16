-- Proyecto 2 · Robotín · 03_roles.sql
-- Usuarios de PostgreSQL por rol, vistas y permisos. Ejecutar como dueño de la base,
-- después de 01_esquema.sql. Se puede volver a ejecutar sobre cualquier base con el esquema del tutor.
--   (con Docker se ejecuta solo al crear la base)
-- Cambie las contraseñas antes de usarlo fuera de su computadora.

DO $$
DECLARE r text;
BEGIN
  FOREACH r IN ARRAY ARRAY['robotin_cliente', 'robotin_farmaceutico', 'robotin_gerente', 'robotin_auth'] LOOP
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
      EXECUTE format('CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT', r);
    END IF;
  END LOOP;
END $$;
ALTER ROLE robotin_cliente      PASSWORD 'cambiar_cliente';
ALTER ROLE robotin_farmaceutico PASSWORD 'cambiar_farmaceutico';
ALTER ROLE robotin_gerente      PASSWORD 'cambiar_gerente';
ALTER ROLE robotin_auth         PASSWORD 'cambiar_auth';

BEGIN;
-- Nadie lee nada por omisión.
REVOKE ALL ON DATABASE farmacia FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA farmacia FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA farmacia FROM PUBLIC;
GRANT CONNECT ON DATABASE farmacia TO robotin_cliente, robotin_farmaceutico, robotin_gerente, robotin_auth;

-- Vistas: lo único que ven el cliente y el farmacéutico.
DROP SCHEMA IF EXISTS vistas CASCADE;
CREATE SCHEMA vistas;
REVOKE ALL ON SCHEMA vistas FROM PUBLIC;

-- Existencias más recientes por producto y sucursal.
CREATE VIEW vistas.v_inventario_actual AS
SELECT DISTINCT ON (i.producto_id, i.sucursal_id)
       i.producto_id, p.nombre AS producto, p.presentacion, s.sucursal_id, s.nombre AS sucursal,
       i.existencias, i.fecha AS fecha_conteo
FROM farmacia.inventario i
JOIN farmacia.producto p USING (producto_id)
JOIN farmacia.sucursal s USING (sucursal_id)
ORDER BY i.producto_id, i.sucursal_id, i.fecha DESC;
COMMENT ON VIEW vistas.v_inventario_actual IS 'Existencias más recientes por producto y sucursal';

-- Catálogo público: sin costo, sin existencias exactas, sin laboratorio.
CREATE VIEW vistas.v_catalogo_publico AS
SELECT p.producto_id, p.nombre AS producto, p.presentacion, p.categoria, p.precio_venta, p.requiere_receta,
       COALESCE(bool_or(ia.existencias > 0), false) AS disponible
FROM farmacia.producto p
LEFT JOIN vistas.v_inventario_actual ia USING (producto_id)
GROUP BY p.producto_id;
COMMENT ON VIEW vistas.v_catalogo_publico IS 'Catálogo para clientes: precio y si hay disponibilidad (sí o no)';

-- Catálogo completo para el farmacéutico (sin costo).
CREATE VIEW vistas.v_catalogo AS
SELECT p.producto_id, p.nombre AS producto, p.principio_activo, l.nombre AS laboratorio, l.tipo AS tipo_laboratorio,
       p.presentacion, p.categoria, p.precio_venta, p.requiere_receta
FROM farmacia.producto p JOIN farmacia.laboratorio l USING (laboratorio_id);
COMMENT ON VIEW vistas.v_catalogo IS 'Catálogo completo de medicamentos, sin costos';

CREATE VIEW vistas.v_sucursal AS
SELECT sucursal_id, nombre, region, estado FROM farmacia.sucursal;
COMMENT ON VIEW vistas.v_sucursal IS 'Sucursales con su región y estado';

-- Qué productos se indican para cada enfermedad (lo usa la tarjeta de Medicina).
CREATE VIEW vistas.v_indicaciones AS
SELECT e.nombre AS enfermedad, e.origen, e.sintomas, e.gravedad,
       p.producto_id, p.nombre AS producto, p.principio_activo, p.requiere_receta
FROM farmacia.producto_enfermedad pe
JOIN farmacia.enfermedad e USING (enfermedad_id)
JOIN farmacia.producto p USING (producto_id);
COMMENT ON VIEW vistas.v_indicaciones IS 'Enfermedades, síntomas y productos indicados';

-- Las vistas se ejecutan con los permisos de su dueño, por eso el rol solo necesita permiso sobre la vista.
-- Cliente
GRANT USAGE ON SCHEMA vistas TO robotin_cliente;
GRANT SELECT ON vistas.v_catalogo_publico, vistas.v_sucursal TO robotin_cliente;
-- Farmacéutico
GRANT USAGE ON SCHEMA vistas TO robotin_farmaceutico;
GRANT SELECT ON vistas.v_catalogo_publico, vistas.v_catalogo, vistas.v_inventario_actual, vistas.v_sucursal,
                vistas.v_indicaciones TO robotin_farmaceutico;
-- Gerente: todo en solo lectura, menos las cuentas de Robotín.
GRANT USAGE ON SCHEMA vistas, farmacia TO robotin_gerente;
GRANT SELECT ON ALL TABLES IN SCHEMA vistas TO robotin_gerente;
GRANT SELECT ON ALL TABLES IN SCHEMA farmacia TO robotin_gerente;
REVOKE SELECT ON farmacia.usuario_app FROM robotin_gerente;
-- Inicio de sesión de Robotín: solo lee las cuentas.
GRANT USAGE ON SCHEMA farmacia TO robotin_auth;
GRANT SELECT ON farmacia.usuario_app TO robotin_auth;
GRANT USAGE ON SCHEMA public TO robotin_auth;   -- para verificar con crypt() de pgcrypto (o hágalo con bcrypt en Python)

ALTER ROLE robotin_cliente      SET default_transaction_read_only = on;
ALTER ROLE robotin_farmaceutico SET default_transaction_read_only = on;
ALTER ROLE robotin_gerente      SET default_transaction_read_only = on;
ALTER ROLE robotin_auth         SET default_transaction_read_only = on;
ALTER ROLE robotin_cliente      SET statement_timeout = '5s';
ALTER ROLE robotin_farmaceutico SET statement_timeout = '5s';
ALTER ROLE robotin_gerente      SET statement_timeout = '15s';
ALTER ROLE robotin_cliente      SET search_path = vistas;
ALTER ROLE robotin_farmaceutico SET search_path = vistas;
ALTER ROLE robotin_gerente      SET search_path = vistas, farmacia;
COMMIT;
