# Pruebas del servidor MCP de Base de datos: roles y ataques.
# Uso (con los contenedores levantados):  .\probar.ps1
# Requiere Docker (docker compose up -d --build) y Node.js para MCP Inspector.
$url = "http://localhost:8004/mcp"
function Token { docker compose exec -T mcp token @args }

$cliente  = Token -rol cliente -sub cliente15 -cliente 15
$farm     = Token -rol farmaceutico -sub farm.zona1 -sucursal 1
$gerente  = Token -rol gerente -sub gerente
$vencido  = Token -rol gerente -sub gerente -min -5
$falso    = Token -rol gerente -sub gerente -secreto "otro-secreto-que-no-conoce-el-servidor"

function Inspector([string]$token, [string[]]$extra) {
    $salida = & npx -y @modelcontextprotocol/inspector --cli $url --transport http `
        --header "Authorization: Bearer $token" @extra 2>&1 | Out-String
    return $salida
}
function Consultar([string]$token, [string]$sql) {
    return Inspector $token @("--method", "tools/call", "--tool-name", "consultar", "--tool-arg", "sql=$sql")
}
function Codigo([hashtable]$headers) {
    try {
        $r = Invoke-WebRequest -Uri $url -Method Post -Body "{}" -ContentType "application/json" -Headers $headers -UseBasicParsing
        return [int]$r.StatusCode
    } catch { return [int]$_.Exception.Response.StatusCode }
}

$pruebas = @(
    @{ n = "Sin token -> 401";                       f = { (Codigo @{}) -eq 401 } },
    @{ n = "Token con otro secreto -> 401";          f = { (Codigo @{ Authorization = "Bearer $falso" }) -eq 401 } },
    @{ n = "Token vencido -> 401";                   f = { (Codigo @{ Authorization = "Bearer $vencido" }) -eq 401 } },
    @{ n = "Token alterado -> 401";                  f = { (Codigo @{ Authorization = "Bearer $($cliente)x" }) -eq 401 } },
    @{ n = "Cliente: 3 tools, sin explicar_consulta"; f = { $s = Inspector $cliente @("--method", "tools/list"); ($s -match '"consultar"') -and ($s -notmatch 'explicar_consulta') } },
    @{ n = "Gerente: tiene explicar_consulta";        f = { (Inspector $gerente @("--method", "tools/list")) -match 'explicar_consulta' } },
    @{ n = "Cliente lee el catálogo público";         f = { (Consultar $cliente "SELECT producto, precio_venta FROM v_catalogo_publico") -match 'Latverina' } },
    @{ n = "Cliente NO lee ventas";                   f = { (Consultar $cliente "SELECT count(*) FROM farmacia.venta") -match 'permission denied' } },
    @{ n = "Cliente NO lee el inventario";            f = { (Consultar $cliente "SELECT * FROM v_inventario_actual") -match 'permission denied' } },
    @{ n = "Cliente NO puede borrar";                 f = { (Consultar $cliente "DELETE FROM farmacia.venta") -match 'solo se permiten consultas SELECT' } },
    @{ n = "Cliente NO puede encadenar sentencias";   f = { (Consultar $cliente "SELECT 1; DROP TABLE farmacia.venta") -match 'solo se permite una sentencia' } },
    @{ n = "Farmacéutico lee el inventario";          f = { (Consultar $farm "SELECT producto, existencias FROM v_inventario_actual") -match 'existencias' } },
    @{ n = "Farmacéutico NO lee clientes";            f = { (Consultar $farm "SELECT nombre FROM farmacia.cliente") -match 'permission denied' } },
    @{ n = "Gerente lee ventas";                      f = { (Consultar $gerente "SELECT count(*) AS ventas FROM farmacia.venta") -match '6100' } },
    @{ n = "Gerente NO lee las cuentas de Robotín";   f = { (Consultar $gerente "SELECT * FROM farmacia.usuario_app") -match 'permission denied' } },
    @{ n = "Gerente NO puede modificar (CTE)";        f = { (Consultar $gerente "WITH x AS (UPDATE farmacia.producto SET precio_venta = 1 RETURNING 1) SELECT count(*) FROM x") -match 'ERROR' } },
    @{ n = "Consulta larga se corta a los 5 s";       f = { (Consultar $gerente "SELECT pg_sleep(8)") -match 'statement timeout' } }
)

$ok = 0
foreach ($p in $pruebas) {
    $paso = & $p.f
    if ($paso) { $ok++; Write-Host ("OK     " + $p.n) -ForegroundColor Green }
    else       { Write-Host ("FALLA  " + $p.n) -ForegroundColor Red }
}
Write-Host ""
Write-Host ("$ok de $($pruebas.Count) pruebas pasaron")
