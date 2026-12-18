"""
Arboles de decision
Problema: un banco decide si APRUEBA o RECHAZA un prestamo.

Parte 1: calculo a mano de entropia y ganancia de informacion con una
         tabla pequena (lo mismo que se hace en pizarron).
Parte 2: arbol con sklearn sobre un dataset mas grande, comparando
         profundidades para ver el sobreajuste.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.tree import DecisionTreeClassifier, plot_tree, export_text
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, confusion_matrix

# =========================================================
# PARTE 1: ID3 a mano
# =========================================================
tabla = pd.DataFrame({
    "ingreso":   ["alto", "alto", "medio", "bajo", "bajo", "bajo", "medio",
                  "alto", "alto", "bajo", "alto", "medio", "medio", "bajo"],
    "historial": ["bueno", "malo", "bueno", "bueno", "malo", "malo", "malo",
                  "bueno", "bueno", "bueno", "malo", "bueno", "malo", "malo"],
    "empleo":    ["fijo", "fijo", "fijo", "temporal", "temporal", "fijo", "fijo",
                  "temporal", "fijo", "fijo", "temporal", "temporal", "fijo", "temporal"],
    "aprobado":  ["si", "no", "si", "si", "no", "no", "si",
                  "si", "si", "si", "no", "si", "si", "no"],
})


def entropia(col):
    p = col.value_counts(normalize=True)
    return -np.sum(p * np.log2(p))


def ganancia(df, atributo, objetivo="aprobado"):
    total = entropia(df[objetivo])
    ponderada = 0
    for valor, sub in df.groupby(atributo):
        ponderada += len(sub) / len(df) * entropia(sub[objetivo])
    return total - ponderada


def id3(df, atributos, objetivo="aprobado", nivel=0):
    sangria = "    " * nivel
    clases = df[objetivo].unique()
    if len(clases) == 1:
        print(f"{sangria}-> {clases[0]}")
        return
    if not atributos:
        print(f"{sangria}-> {df[objetivo].mode()[0]} (mayoria)")
        return

    mejor = max(atributos, key=lambda a: ganancia(df, a, objetivo))
    restantes = [a for a in atributos if a != mejor]
    for valor, sub in df.groupby(mejor):
        print(f"{sangria}{mejor} = {valor}")
        id3(sub, restantes, objetivo, nivel + 1)


print("PARTE 1 - calculo manual")
print(f"Entropia del conjunto: {entropia(tabla['aprobado']):.4f}\n")
for atr in ["ingreso", "historial", "empleo"]:
    print(f"  Ganancia({atr:<9}) = {ganancia(tabla, atr):.4f}")

print("\nArbol construido con ID3:")
id3(tabla, ["ingreso", "historial", "empleo"])

# =========================================================
# PARTE 2: sklearn con mas datos
# =========================================================
rng = np.random.default_rng(42)
n = 600
df = pd.DataFrame({
    "ingreso_mensual": rng.normal(9000, 3500, n).clip(2500, 25000).round(),
    "edad": rng.integers(19, 65, n),
    "deuda_actual": rng.normal(15000, 10000, n).clip(0, None).round(),
    "anios_empleo": rng.integers(0, 25, n),
    "historial_bueno": rng.integers(0, 2, n),
})

# regla "real" que el arbol debe descubrir (con algo de ruido)
puntaje = (
    (df.ingreso_mensual > 7000) * 2
    + df.historial_bueno * 2
    + (df.deuda_actual / df.ingreso_mensual < 2.5) * 1.5
    + (df.anios_empleo >= 2) * 1
    + rng.normal(0, 0.8, n)
)
df["aprobado"] = (puntaje > 4).astype(int)

X = df.drop(columns="aprobado")
y = df["aprobado"]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42, stratify=y
)

print("\n\nPARTE 2 - sklearn")
print("profundidad  train   test")
prof = range(1, 16)
acc_train, acc_test = [], []
for d in prof:
    arbol = DecisionTreeClassifier(max_depth=d, criterion="entropy", random_state=0)
    arbol.fit(X_train, y_train)
    acc_train.append(arbol.score(X_train, y_train))
    acc_test.append(arbol.score(X_test, y_test))
    print(f"{d:>10}   {acc_train[-1]:.3f}  {acc_test[-1]:.3f}")

mejor_d = list(prof)[int(np.argmax(acc_test))]
print(f"\nMejor profundidad: {mejor_d}")

modelo = DecisionTreeClassifier(max_depth=mejor_d, criterion="entropy",
                                min_samples_leaf=5, random_state=0)
modelo.fit(X_train, y_train)
pred = modelo.predict(X_test)

print(f"Exactitud: {accuracy_score(y_test, pred):.3f}")
print("Matriz de confusion:")
print(confusion_matrix(y_test, pred))

print("\nImportancia de variables:")
for nom, imp in sorted(zip(X.columns, modelo.feature_importances_),
                       key=lambda t: -t[1]):
    print(f"  {nom:<16} {imp:.3f}")

print("\nReglas del arbol:")
print(export_text(modelo, feature_names=list(X.columns)))

solicitante = pd.DataFrame([{
    "ingreso_mensual": 8500, "edad": 30, "deuda_actual": 12000,
    "anios_empleo": 3, "historial_bueno": 1,
}])
r = modelo.predict(solicitante)[0]
print("Solicitante nuevo ->", "APROBADO" if r else "RECHAZADO")

# ---------------- graficas ----------------
fig, ax = plt.subplots(1, 2, figsize=(16, 6), gridspec_kw={"width_ratios": [1, 2]})

ax[0].plot(list(prof), acc_train, "o-", label="entrenamiento")
ax[0].plot(list(prof), acc_test, "s-", label="prueba")
ax[0].axvline(mejor_d, ls="--", c="gray")
ax[0].set_xlabel("Profundidad maxima")
ax[0].set_ylabel("Exactitud")
ax[0].set_title("Sobreajuste segun profundidad")
ax[0].legend()

plot_tree(modelo, feature_names=X.columns, class_names=["Rechazado", "Aprobado"],
          filled=True, rounded=True, fontsize=7, ax=ax[1], max_depth=3)
ax[1].set_title("Arbol de decision (primeros 3 niveles)")

plt.tight_layout()
plt.show()
