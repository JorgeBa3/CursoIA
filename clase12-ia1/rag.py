"""
RAG sencillo para Farmacias Robotín (Clase 12 - Lab IA1).

RAG = Retrieval-Augmented Generation:
  1. INDEXAR:   partimos los documentos en trozos ("chunks").
  2. RECUPERAR: buscamos los trozos más parecidos a la pregunta.
  3. GENERAR:   le damos esos trozos al LLM como contexto para que responda.

Solo usa la biblioteca estándar de Python para la búsqueda (TF-IDF + coseno).
Si Ollama está corriendo, lo usa para generar la respuesta; si no, muestra
los trozos recuperados (modo de respaldo, sin LLM).

Uso:
  python rag.py "¿Puedo devolver una insulina?"
  python rag.py                      (modo interactivo)
  python rag.py --sin-llm "..."      (solo recuperación)
  python rag.py --k 5 "..."          (recuperar 5 trozos)
"""
import argparse
import csv
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

CARPETA_DOCS = Path(__file__).parent / "documentos"
MODELO = "llama3.1"  # el mismo modelo de la clase 7

STOPWORDS = set("""
a al algo ante con contra de del desde donde el ella en entre es esta este
hay la las le lo los mas me mi muy no o para pero por que se si sin sobre
son su sus te tiene tu un una uno unos y ya como cual cuales cuando puedo
puede pueden hace hacer se debe cuanto cuantos cuanta que quien eso esa ese
""".split())


# ---------------------------------------------------------------- 1. INDEXAR
def normalizar(texto):
    """minúsculas, sin tildes, solo palabras; quita stopwords y plurales simples."""
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    palabras = re.findall(r"[a-z0-9]+", texto)
    salida = []
    for p in palabras:
        if p in STOPWORDS or len(p) < 2:
            continue
        if len(p) > 4 and p.endswith("es"):
            p = p[:-2]
        elif len(p) > 3 and p.endswith("s"):
            p = p[:-1]
        salida.append(p)
    return salida


def cargar_trozos(carpeta):
    """Cada viñeta o fila de tabla de un .md es un trozo; cada fila del CSV también.
    A cada trozo le anteponemos el título del documento para no perder contexto."""
    trozos = []
    for ruta in sorted(carpeta.glob("*.md")):
        lineas = ruta.read_text(encoding="utf-8").splitlines()
        titulo = lineas[0].lstrip("# ").strip()
        intro, encabezado = [], None
        for linea in lineas[1:]:
            linea = linea.strip()
            if not linea or set(linea) <= set("|- "):
                continue
            if linea.startswith("|"):
                celdas = [c.strip() for c in linea.strip("|").split("|")]
                if encabezado is None:          # primera fila = encabezado de la tabla
                    encabezado = celdas
                    continue
                # "Zona 10: Región Metropolitana; Domingo 9:00 a 18:00; ..."
                pares = "; ".join(f"{h} {c}" for h, c in zip(encabezado[1:], celdas[1:]))
                trozos.append({"fuente": ruta.name,
                               "texto": f"{titulo}: {encabezado[0]} {celdas[0]}: {pares}."})
            elif linea.startswith("- "):
                texto = linea[2:].replace("**", "")
                trozos.append({"fuente": ruta.name, "texto": f"{titulo}: {texto}"})
            else:
                intro.append(linea)
        if intro:
            trozos.append({"fuente": ruta.name, "texto": f"{titulo}: {' '.join(intro)}"})

    for ruta in sorted(carpeta.glob("*.csv")):
        with ruta.open(encoding="utf-8") as f:
            for fila in csv.DictReader(f):
                receta = "requiere receta" if fila["requiere_receta"] == "sí" else "no requiere receta"
                texto = (f"Catálogo: {fila['producto']} ({fila['presentacion']}), "
                         f"categoría {fila['categoria']}, laboratorio {fila['laboratorio']}, "
                         f"precio Q{fila['precio_q']}, {receta}.")
                trozos.append({"fuente": ruta.name, "texto": texto})
    return trozos


class Indice:
    """Índice TF-IDF: cada trozo se vuelve un vector de pesos por palabra."""

    def __init__(self, trozos):
        self.trozos = trozos
        tokens = [normalizar(t["texto"]) for t in trozos]
        n = len(trozos)
        df = Counter(p for toks in tokens for p in set(toks))
        self.idf = {p: math.log((n + 1) / (c + 1)) + 1 for p, c in df.items()}
        self.vectores = [self._vector(toks) for toks in tokens]

    def _vector(self, tokens):
        tf = Counter(tokens)
        v = {p: c * self.idf.get(p, 0) for p, c in tf.items()}
        norma = math.sqrt(sum(x * x for x in v.values())) or 1
        return {p: x / norma for p, x in v.items()}

    # ------------------------------------------------------------ 2. RECUPERAR
    def buscar(self, pregunta, k=3):
        q = self._vector(normalizar(pregunta))
        puntajes = [(sum(q[p] * v.get(p, 0) for p in q), i) for i, v in enumerate(self.vectores)]
        puntajes.sort(reverse=True)
        return [(round(s, 3), self.trozos[i]) for s, i in puntajes[:k] if s > 0]


# -------------------------------------------------------------- 3. GENERAR
PROMPT = """Eres el asistente de atención al cliente de Farmacias Robotín.
Responde en español, en 1 a 3 oraciones, usando SOLO la información del CONTEXTO.
Si el contexto no tiene la respuesta, di: "No tengo esa información, consulta en la sucursal."
Nunca recomiendes productos que requieren receta y no des diagnósticos.

CONTEXTO:
{contexto}

PREGUNTA: {pregunta}
RESPUESTA:"""


def generar(pregunta, resultados):
    contexto = "\n".join(f"- [{t['fuente']}] {t['texto']}" for _, t in resultados)
    prompt = PROMPT.format(contexto=contexto, pregunta=pregunta)
    try:
        import ollama
        resp = ollama.chat(model=MODELO, messages=[{"role": "user", "content": prompt}])
        return resp.message.content.strip()
    except Exception as e:  # sin paquete ollama, servidor apagado o modelo sin descargar
        return (f"(Ollama no disponible: {type(e).__name__}. Instala Ollama desde "
                f"https://ollama.com/download, ábrelo y corre: ollama pull {MODELO}. "
                "Mientras tanto, la respuesta son los trozos recuperados.)")


def responder(indice, pregunta, k, usar_llm):
    resultados = indice.buscar(pregunta, k)
    print(f"\nPREGUNTA: {pregunta}")
    print("TROZOS RECUPERADOS:")
    if not resultados:
        print("  (ninguno: la pregunta no comparte palabras con los documentos)")
    for puntaje, t in resultados:
        print(f"  {puntaje:.3f}  [{t['fuente']}] {t['texto']}")
    if usar_llm and resultados:
        print("RESPUESTA DEL LLM:\n ", generar(pregunta, resultados))
    elif usar_llm:
        print("RESPUESTA: No tengo esa información, consulta en la sucursal.")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # tildes en la consola de Windows
    ap = argparse.ArgumentParser(description="RAG sencillo de Farmacias Robotín")
    ap.add_argument("pregunta", nargs="*")
    ap.add_argument("--k", type=int, default=3, help="trozos a recuperar")
    ap.add_argument("--sin-llm", action="store_true", help="solo recuperación, sin Ollama")
    args = ap.parse_args()

    indice = Indice(cargar_trozos(CARPETA_DOCS))
    print(f"Índice listo: {len(indice.trozos)} trozos de {CARPETA_DOCS.name}/")

    if args.pregunta:
        responder(indice, " ".join(args.pregunta), args.k, not args.sin_llm)
        return
    while True:
        try:
            pregunta = input("\nPregunta (Enter para salir): ").strip()
        except EOFError:
            break
        if not pregunta:
            break
        responder(indice, pregunta, args.k, not args.sin_llm)


if __name__ == "__main__":
    main()
