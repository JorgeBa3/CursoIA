"""
Regresion exponencial:  y = a * e^(b x)
Problema: numero de usuarios de una app en sus primeras semanas.

Linealizacion: ln(y) = ln(a) + b*x  ->  recta en (x, ln y)
Tambien se ajusta con curve_fit (minimos cuadrados no lineales) para
mostrar que los dos metodos no dan exactamente lo mismo.
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
from sklearn.metrics import r2_score

np.random.seed(5)

# ---------------- datos ----------------
semanas = np.arange(1, 21)
usuarios = 150 * np.exp(0.18 * semanas) * np.random.lognormal(0, 0.12, len(semanas))

# ---------------- metodo 1: linealizar ----------------
ln_y = np.log(usuarios)
b, ln_a = np.polyfit(semanas, ln_y, 1)
a = np.exp(ln_a)
pred_1 = a * np.exp(b * semanas)


# ---------------- metodo 2: no lineal ----------------
def modelo(x, a, b):
    return a * np.exp(b * x)


(a2, b2), _ = curve_fit(modelo, semanas, usuarios, p0=(a, b))
pred_2 = modelo(semanas, a2, b2)

print("Metodo linealizado : y = {:.2f} * e^({:.4f} x)   R2 = {:.4f}".format(
    a, b, r2_score(usuarios, pred_1)))
print("Metodo curve_fit   : y = {:.2f} * e^({:.4f} x)   R2 = {:.4f}".format(
    a2, b2, r2_score(usuarios, pred_2)))

crecimiento = (np.exp(b) - 1) * 100
duplicacion = np.log(2) / b
print(f"\nCrecimiento semanal aprox.: {crecimiento:.1f}%")
print(f"Los usuarios se duplican cada {duplicacion:.2f} semanas")

semana_meta = np.log(10000 / a) / b
print(f"Se llegaria a 10,000 usuarios en la semana {semana_meta:.1f}")

print("\nProyeccion:")
for s in [22, 24, 26]:
    print(f"  semana {s}: {a * np.exp(b * s):,.0f} usuarios")

# ---------------- graficas ----------------
fig, ax = plt.subplots(1, 2, figsize=(12, 5))
xs = np.linspace(1, 26, 200)

ax[0].scatter(semanas, usuarios, label="datos")
ax[0].plot(xs, a * np.exp(b * xs), "r", lw=2, label="linealizado")
ax[0].plot(xs, modelo(xs, a2, b2), "g--", lw=2, label="curve_fit")
ax[0].axvspan(20, 26, color="gray", alpha=0.15, label="proyeccion")
ax[0].set_xlabel("Semana")
ax[0].set_ylabel("Usuarios")
ax[0].set_title("Crecimiento exponencial")
ax[0].legend()

ax[1].scatter(semanas, ln_y)
ax[1].plot(xs, ln_a + b * xs, "r", lw=2)
ax[1].set_xlabel("Semana")
ax[1].set_ylabel("ln(usuarios)")
ax[1].set_title("En escala logaritmica es una recta")

plt.tight_layout()
plt.show()
