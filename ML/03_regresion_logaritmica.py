
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

np.random.seed(11)

# ---------------- datos ----------------
n = 60
anios = np.random.uniform(0.5, 25, n)
salario = 4000 + 3200 * np.log(anios) + np.random.normal(0, 900, n)

# ---------------- ajuste ----------------
u = np.log(anios)

# minimos cuadrados a mano
b = np.sum((u - u.mean()) * (salario - salario.mean())) / np.sum((u - u.mean()) ** 2)
a = salario.mean() - b * u.mean()

pred_log = a + b * np.log(anios)

# para comparar: una recta normal sobre x sin transformar
lin = LinearRegression().fit(anios.reshape(-1, 1), salario)
pred_lin = lin.predict(anios.reshape(-1, 1))

print(f"Modelo: salario = {a:.2f} + {b:.2f} * ln(anios)")
print(f"R2 logaritmico: {r2_score(salario, pred_log):.4f}")
print(f"R2 lineal     : {r2_score(salario, pred_lin):.4f}")

# interpretacion de b: al duplicar la experiencia el salario sube b*ln(2)
print(f"\nCada vez que se DUPLICA la experiencia, el salario sube ~Q{b * np.log(2):.2f}")

for x in [1, 2, 5, 10, 20]:
    print(f"  {x:>2} anios -> Q{a + b * np.log(x):,.2f}")

# ---------------- graficas ----------------
fig, ax = plt.subplots(1, 2, figsize=(12, 5))

xs = np.linspace(0.5, 25, 200)
ax[0].scatter(anios, salario, alpha=0.7, label="datos")
ax[0].plot(xs, a + b * np.log(xs), "r", lw=2, label="logaritmica")
ax[0].plot(xs, lin.predict(xs.reshape(-1, 1)), "g--", label="lineal")
ax[0].set_xlabel("Anios de experiencia")
ax[0].set_ylabel("Salario (Q)")
ax[0].set_title("Escala original")
ax[0].legend()

ax[1].scatter(u, salario, alpha=0.7)
ax[1].plot(np.log(xs), a + b * np.log(xs), "r", lw=2)
ax[1].set_xlabel("ln(anios)")
ax[1].set_ylabel("Salario (Q)")
ax[1].set_title("Despues de transformar x: se vuelve lineal")

plt.tight_layout()
plt.show()
