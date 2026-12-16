# Servidor MCP de la base de datos de la farmacia

Vamos a levantar una base de datos PostgreSQL con los datos de la farmacia y un servidor MCP que la consulta.
Todo corre en Docker: **no hace falta instalar PostgreSQL ni Go**.

**Necesita:** Docker Desktop abierto y Node.js (para el Inspector).
Abra una terminal de PowerShell **en esta carpeta** (en VS Code: clic derecho en la carpeta → *Open in Integrated Terminal*).

---

## 1. Levantar la base y el servidor

```powershell
docker compose up -d --build
```

La primera vez tarda 1 o 2 minutos (descarga imágenes y carga los datos).
Revise que todo esté arriba:

```powershell
docker compose ps
```

✅ Debe ver `bd` con **(healthy)** y `mcp` con **Up**.
Si `mcp` no aparece, espere 10 segundos y repita `docker compose ps`.

## 2. Sacar un token

El servidor pide un token que dice qué rol es usted. Hay tres roles: `cliente`, `farmaceutico` y `gerente`.

```powershell
docker compose exec mcp token -rol gerente -sub gerente -min 240
```

✅ Sale un texto largo que empieza con `eyJ...`. **Cópielo**, es su token (dura 240 minutos).

Otros roles para probar:

```powershell
docker compose exec mcp token -rol cliente -sub cliente15 -cliente 15 -min 240
```

```powershell
docker compose exec mcp token -rol farmaceutico -sub farm.zona1 -sucursal 1 -min 240
```

## 3. Conectarse con MCP Inspector

```powershell
npx @modelcontextprotocol/inspector
```

Se abre el navegador con el Inspector (si no se abre, copie el enlace `http://127.0.0.1:6274?...` que sale en la terminal). Deje esa terminal abierta.

1. Arriba a la derecha: **Add Servers → + Add manually**.
2. **Server ID:** `farmacia` · **Transport:** `streamable-http` · **URL:** `http://localhost:8004/mcp` → **Add**.
3. En la tarjeta `farmacia`, clic en **Settings** → **Custom Headers** → **+ Add Header**:
   - Key: `Authorization`
   - Value: `Bearer ` + su token (la palabra Bearer, un espacio y el `eyJ...`)
4. Cierre Settings con la **X** y encienda el interruptor de la tarjeta `farmacia`.

✅ Debe decir **Connected**.

## 4. Probar

Arriba, pestaña **Tools**. Con el rol `gerente` ve 4 tools: `consultar`, `describir_vista`, `explicar_consulta` y `listar_vistas`.

Clic en `consultar`, escriba en **sql** y clic en **Execute Tool**:

```sql
SELECT count(*) AS ventas FROM farmacia.venta
```

✅ Debe responder `6100`.

Ahora cambie de rol: en **Servers**, apague el interruptor de `farmacia`, entre a **Settings → Custom Headers** y cambie el Value por `Bearer ` + el token de `cliente`. Vuelva a encenderlo y pruebe la misma consulta.
✅ Debe responder **permission denied**: el cliente no puede ver las ventas. Pero sí puede:

```sql
SELECT producto, precio_venta FROM v_catalogo_publico LIMIT 5
```

## 5. (Opcional) Pruebas automáticas

```powershell
.\probar.ps1
```

✅ Al final debe decir `17 de 17 pruebas pasaron`.

---

## Si algo falla

- **"cannot connect to the Docker daemon"** → abra Docker Desktop y espere a que diga *Running*.
- **"port is already allocated" (8004)** → otro programa usa ese puerto; ciérrelo y repita el paso 1.
- **401 en el Inspector** → el token está mal copiado o venció; saque otro (paso 2).
- **Empezar de cero** (borra la base y la vuelve a cargar):

```powershell
docker compose down -v
```

```powershell
docker compose up -d --build
```

- **Apagar todo al terminar:** `docker compose down`

## Qué hay en la carpeta

- `bd/` → los SQL que se cargan solos al crear la base: esquema, datos de ejemplo y roles.
- `main.go` → arranca el servidor; cada rol tiene su propio servidor MCP.
- `token.go` → revisa que el token sea válido y saca el rol.
- `roles.go` → cada rol entra a PostgreSQL con su propio usuario, así la base decide qué puede ver.
- `herramientas.go` → las tools (solo `SELECT`, máximo 5 s y 200 filas).
- La base también queda abierta en `localhost:5433` (usuario `postgres`, clave `postgres`) por si quiere verla con pgAdmin.
