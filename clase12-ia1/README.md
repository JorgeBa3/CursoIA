# Clase 12 — RAG sencillo para Farmacias Robotín

Este RAG responde preguntas de clientes usando los documentos de soporte del Proyecto 2
(carpeta `documentos/`: horarios, devoluciones, recetas, pagos, lealtad, entregas y catálogo).

**Cómo funciona `rag.py` (unas 180 líneas, todo en un archivo):**

1. **Indexar:** cada viñeta de los `.md`, cada fila de la tabla de horarios y cada producto del
   `catalogo.csv` se vuelve un "trozo" (57 en total).
2. **Recuperar:** se convierte cada trozo y la pregunta en un vector TF-IDF y se eligen los `k`
   trozos con mayor similitud coseno. Esta parte solo usa la biblioteca estándar de Python.
3. **Generar:** los trozos van como CONTEXTO en un prompt a Ollama (`llama3.1`, el mismo de la clase 7).
   Si Ollama no está disponible, el programa igual muestra los trozos recuperados.

## Antes de empezar: instalar Ollama (solo para el paso 2)

El paso 1 (solo recuperación) funciona **sin Ollama**. Para el RAG completo (paso 2), cada
estudiante debe instalar Ollama **antes de la clase** o al inicio, porque el modelo pesa ~4.7 GB:

1. Descargar el instalador para Windows desde <https://ollama.com/download> y ejecutarlo
   (`OllamaSetup.exe`). Queda corriendo en segundo plano (ícono en la bandeja del sistema).
2. Abrir una PowerShell **nueva** y comprobar: `ollama --version`
3. Descargar el modelo: `ollama pull llama3.1` 
4. Probarlo: `ollama run llama3.1 "hola"`.

Si ya lo instalaron en la clase 7, solo verifiquen que `ollama list` muestre `llama3.1`.

## Correrlo en Windows (PowerShell)

```powershell
cd clase12-ia1
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # si da error de permisos: Set-ExecutionPolicy -Scope Process Bypass
pip install -r requirements.txt

# 1) Solo recuperación (no necesita Ollama)
python rag.py --sin-llm "¿Puedo devolver una insulina?"

# 2) RAG completo: requiere Ollama instalado (ver sección anterior) y el modelo descargado
ollama list                      # debe aparecer llama3.1; si no: ollama pull llama3.1
python rag.py "¿A qué hora abre la sucursal de Zona 10 el domingo?"

# 3) Modo interactivo (Enter vacío para salir)
python rag.py
```

Opciones: `--k 5` recupera 5 trozos; `--sin-llm` salta la generación.
Si la máquina es lenta, cambia `MODELO = "llama3.2"` (3B) en `rag.py`.

## Preguntas de prueba

| Pregunta | Trozo que debe salir primero |
|---|---|
| ¿Puedo devolver una insulina? | Devoluciones: no se aceptan productos refrigerados |
| ¿A qué hora abre la sucursal de Zona 10 el domingo? | Zona 10, domingo 9:00 a 18:00 |
| ¿Cuánto cuesta el envío a domicilio? | Q20, gratis en compras mayores de Q300 |
| ¿La amoxicilina necesita receta? | Catálogo: Amoxicilina, requiere receta |
| ¿Aceptan dólares? | No se aceptan monedas extranjeras |
| ¿Cuántos puntos gano por compra? | Cada Q10 acumula 1 punto |

## Actividad para la clase (para discutir los límites)

1. Pregunta **"¿Dónde me puedo vacunar?"**: no recupera nada, porque *vacunar* y *vacunación*
   son palabras distintas para TF-IDF. ¿Cómo lo arreglarían? (sinónimos, stemming, o embeddings
   con `ollama.embed(model="nomic-embed-text", input=[...])`).
2. Pregunta **"¿Venden boletos de avión?"**: recupera trozos de recetas solo porque comparten
   la palabra *venden*. Con Ollama, verifiquen que el modelo responda "No tengo esa información"
   gracias a la regla del prompt.
3. Cambien `--k` a 1 y a 8. ¿Qué pasa con la respuesta del LLM?
4. Agreguen un documento nuevo en `documentos/` (por ejemplo, `07_garantias.md`) y pregunten por él.
5. Para el Proyecto 2: este `buscar()` puede ser una **herramienta MCP** (`buscar_politica`) que el
   chat de Robotín llame antes de responder.
