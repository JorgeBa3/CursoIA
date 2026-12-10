from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("Clima")

# Datos simulados: en la vida real vendrían de una API del clima
CLIMA = {
    "guatemala": {"temp": 22, "lluvia": 70, "pronostico": [22, 23, 21, 20, 22, 23, 21, 23, 21, 20, 22, 23, 21, 23, 21, 20, 22, 23, 21, 23, 21, 20, 22, 23, 21, 23, 21, 20, 22, 23, 21, 23, 21, 20, 22, 23, 21, 23, 21, 20, 22, 23, 21, 23, 21, 20, 22, 23, 21, 23, 21, 20, 22, 23, 21, 23, 21, 20, 22, 23, 21, 23, 21, 20, 22, 23, 21, 23, 21, 20, 22, 23, 21,]},
    "lima": {"temp": 19, "lluvia": 5, "pronostico": [19, 20, 20]},
    "madrid": {"temp": 12, "lluvia": 30, "pronostico": [12, 10, 9]},
}


def datos(ciudad: str) -> dict:
    if ciudad.lower() not in CLIMA:
        raise ToolError(f"No tengo datos de {ciudad}")
    return CLIMA[ciudad.lower()]


# ---------- Tools: acciones que el modelo decide usar ----------

@mcp.tool()
def temperatura(ciudad: str) -> int:
    """Temperatura actual de una ciudad, en grados Celsius."""
    return datos(ciudad)["temp"]


@mcp.tool()
def probabilidad_lluvia(ciudad: str) -> int:
    """Probabilidad de lluvia hoy en una ciudad, en porcentaje."""
    return datos(ciudad)["lluvia"]


@mcp.tool()
def pronostico(ciudad: str, dias: int = 3) -> list[int]:
    """Temperaturas de los próximos días (máximo 3)."""
    return datos(ciudad)["pronostico"][:dias]


@mcp.tool()
def a_fahrenheit(celsius: float) -> float:
    """Convierte grados Celsius a Fahrenheit."""
    return round(celsius * 9 / 5 + 32, 1)


# ---------- Resources: datos de solo lectura ----------

@mcp.resource("clima://ciudades")
def ciudades() -> str:
    """Ciudades disponibles."""
    return ", ".join(CLIMA)


@mcp.resource("clima://{ciudad}")
def ficha(ciudad: str) -> str:
    """Resumen del clima de una ciudad."""
    c = datos(ciudad)
    return f"{ciudad}: {c['temp']} °C, {c['lluvia']} % de lluvia"


# ---------- Prompts: plantillas que elige el usuario ----------

@mcp.prompt()
def que_ropa(ciudad: str) -> str:
    """Consejo de ropa para hoy."""
    return f"Revisa el clima de {ciudad} y dime qué ropa me pongo hoy."


@mcp.prompt()
def planear_salida(ciudad: str, actividad: str) -> str:
    """Decide qué día conviene hacer una actividad al aire libre."""
    return (f"Quiero {actividad} en {ciudad} en los próximos 3 días. "
            "Usa el pronóstico y la probabilidad de lluvia para decirme qué día conviene.")


if __name__ == "__main__":
    mcp.run()  # stdio
