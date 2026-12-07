# CursoIA

Ejemplos del curso de Inteligencia Artificial: lógica con Prolog y Prolog desde Python.

| Archivo | Qué es |
|---|---|
| `animales.pl` | Hechos `masgrande/2` y la regla `muchomasgrande/2`. |
| `familia.pl` | Árbol familiar con las reglas `hermano/2`, `abuelo/2` y `primos/2`. |
| `familia.py` | Las mismas reglas desde Python con [pyswip](https://github.com/yuce/pyswip). |

## Requisitos

- [SWI-Prolog](https://www.swi-prolog.org/download/stable) (agregado al PATH al instalar).
- Python 3 y `pip install pyswip`.

## Uso

```bash
# Prolog
swipl familia.pl
?- hermano(luis, ricardo).
?- abuelo(X, ana).

# Python
python familia.py
```

En Python, una regla con `:-` y comas va entre paréntesis:
`prolog.assertz("(hermano(X, Y) :- padre(Z, X), padre(Z, Y), X \\= Y)")`.
