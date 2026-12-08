# pyswip
# pip install pyswip   (requiere SWI-Prolog instalado: https://www.swi-prolog.org/download/stable)
from pyswip import Prolog

# Crear un motor Prolog
prolog = Prolog()

# Hechos: padre(Progenitor, Hijo)
prolog.assertz("padre(enrique, luis)")
prolog.assertz("padre(maria, luis)")
prolog.assertz("padre(enrique, ricardo)")
prolog.assertz("padre(maria, ricardo)")

# Regla: una regla con ":-" y comas va ENTRE 
# PARÉNTESIS.
# Sin ellos, Python manda 
# assertz(hermano(X,Y) :- a, b) y Prolog lo lee como
# assertz con 2 argumentos (assertz/2), 
# que no existe -> error.
# X \= Y evita que alguien sea
# "hermano de sí mismo".
prolog.assertz("(hermano(X, Y) :- padre(Z, X), padre(Z, Y), X \\= Y)")

# Consulta de sí/no: devuelve una lista de soluciones; si no está vacía, es verdadero
resultado = list(prolog.query("hermano(luis, ricardo)"))
print("¿luis y ricardo son hermanos?", bool(resultado))

# Consulta con variable: ¿de quién es hermano luis?
for sol in prolog.query("hermano(luis, Y)"):
    print("luis es hermano de", sol["Y"])

# Alternativa: cargar las reglas del archivo .pl en vez de escribirlas aquí
prolog.consult("familia.pl")
print(list(prolog.query("abuelo(X, ana)")))
print(list(prolog.query("ancestro(X, luisa)")))
