"""
Regresion lineal simple
Problema: predecir la nota final de un estudiante a partir de las horas
que estudio por semana.

Se resuelve de tres formas:
  1. Ecuacion normal (solucion cerrada)
  2. Descenso de gradiente (implementado a mano)
  3. scikit-learn (para comparar)
"""

import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score, mean_squared_error
from sklearn.model_selection import train_test_split

np.random.seed(7)

# ---------------- datos ----------------
n = 80
horas = np.random.uniform(1, 20, n)
nota = 35 + 3.0 * horas + np.random.normal(0, 6, n)
nota = np.clip(nota, 0, 100)

X_train, X_test, y_train, y_test = train_test_split(
    horas, nota, test_size=0.25, random_state=7
)


# ------------- 1. ecuacion normal -------------
# theta = (X^T X)^-1 X^T y
def ecuacion_normal(x, y):
    X = np.c_[np.ones(len(x)), x]
    return np.linalg.inv(X.T @ X) @ X.T @ y


theta_ne = ecuacion_normal(X_train, y_train)


# ------------- 2. descenso de gradiente -------------
def descenso_gradiente(x, y, alpha=0.01, epocas=3000):
    # se normaliza x para que converja mas rapido
    mu, sigma = x.mean(), x.std()
    xn = (x - mu) / sigma
    m = len(y)
    b0, b1 = 0.0, 0.0
    historial = []

    for _ in range(epocas):
        pred = b0 + b1 * xn
        error = pred - y
        costo = (error ** 2).mean() / 2
        historial.append(costo)

        b0 -= alpha * error.sum() / m
        b1 -= alpha * (error * xn).sum() / m

    # regresar los coeficientes a la escala original
    pendiente = b1 / sigma
    intercepto = b0 - b1 * mu / sigma
    return np.array([intercepto, pendiente]), historial


theta_gd, costos = descenso_gradiente(X_train, y_train)

# ------------- 3. sklearn -------------
modelo = LinearRegression()
modelo.fit(X_train.reshape(-1, 1), y_train)
theta_sk = np.array([modelo.intercept_, modelo.coef_[0]])

# ------------- resultados -------------
print("Coeficientes  (intercepto, pendiente)")
print(f"  Ecuacion normal : {theta_ne.round(4)}")
print(f"  Desc. gradiente : {theta_gd.round(4)}")
print(f"  scikit-learn    : {theta_sk.round(4)}")

y_pred = theta_ne[0] + theta_ne[1] * X_test
print(f"\nR2 en prueba  : {r2_score(y_test, y_pred):.4f}")
print(f"RMSE en prueba: {np.sqrt(mean_squared_error(y_test, y_pred)):.4f}")

h = 12
print(f"\nSi un alumno estudia {h} h/semana, nota esperada: "
      f"{theta_ne[0] + theta_ne[1] * h:.1f}")

# ------------- graficas -------------
fig, ax = plt.subplots(1, 2, figsize=(12, 5))

ax[0].scatter(X_train, y_train, label="entrenamiento", alpha=0.7)
ax[0].scatter(X_test, y_test, label="prueba", alpha=0.7, marker="s")
xs = np.linspace(0, 21, 100)
ax[0].plot(xs, theta_ne[0] + theta_ne[1] * xs, "r", lw=2,
           label=f"y = {theta_ne[0]:.2f} + {theta_ne[1]:.2f}x")
ax[0].set_xlabel("Horas de estudio por semana")
ax[0].set_ylabel("Nota final")
ax[0].set_title("Regresion lineal")
ax[0].legend()

ax[1].plot(costos)
ax[1].set_xlabel("Epoca")
ax[1].set_ylabel("Costo J")
ax[1].set_title("Convergencia del descenso de gradiente")
ax[1].set_yscale("log")

plt.tight_layout()
plt.show()
