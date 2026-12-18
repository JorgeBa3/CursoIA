"""
Agrupamiento con K-Means
Problema: una tienda quiere segmentar a sus clientes segun
  - gasto mensual promedio (Q)
  - numero de visitas al mes
No hay etiquetas: el algoritmo debe encontrar los grupos solo.

Contenido:
  - K-Means implementado a mano (con inicializacion k-means++)
  - Metodo del codo y coeficiente de silueta para elegir k
  - Comparacion con sklearn
"""

import numpy as np
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score

np.random.seed(21)

# ---------------- datos ----------------
# 4 tipos de cliente "reales" que el modelo no conoce
ocasional = np.c_[np.random.normal(250, 60, 60), np.random.normal(2, 0.8, 60)]
frecuente = np.c_[np.random.normal(400, 80, 60), np.random.normal(10, 1.5, 60)]
premium = np.c_[np.random.normal(1500, 200, 40), np.random.normal(6, 1.5, 40)]
vip = np.c_[np.random.normal(1800, 250, 30), np.random.normal(14, 2, 30)]

datos = np.vstack([ocasional, frecuente, premium, vip])
datos[:, 1] = np.clip(datos[:, 1], 1, None)

# gasto y visitas estan en escalas muy distintas, por eso se estandariza
escalador = StandardScaler()
X = escalador.fit_transform(datos)


# ---------------- implementacion propia ----------------
class KMeansPropio:
    def __init__(self, k, max_iter=300, tol=1e-6, semilla=0):
        self.k = k
        self.max_iter = max_iter
        self.tol = tol
        self.rng = np.random.default_rng(semilla)

    def _iniciar_kmeans_pp(self, X):
        # el primer centro es aleatorio, los demas se eligen con
        # probabilidad proporcional a la distancia^2 al centro mas cercano
        centros = [X[self.rng.integers(len(X))]]
        for _ in range(1, self.k):
            d2 = np.min(((X[:, None] - np.array(centros)) ** 2).sum(axis=2), axis=1)
            prob = d2 / d2.sum()
            centros.append(X[self.rng.choice(len(X), p=prob)])
        return np.array(centros)

    def fit(self, X):
        self.centros = self._iniciar_kmeans_pp(X)
        for i in range(self.max_iter):
            # paso E: asignar cada punto al centro mas cercano
            dist = np.linalg.norm(X[:, None] - self.centros, axis=2)
            self.etiquetas = dist.argmin(axis=1)

            # paso M: mover cada centro al promedio de su grupo
            nuevos = np.array([
                X[self.etiquetas == j].mean(axis=0) if np.any(self.etiquetas == j)
                else self.centros[j]
                for j in range(self.k)
            ])

            if np.linalg.norm(nuevos - self.centros) < self.tol:
                break
            self.centros = nuevos

        self.iteraciones = i + 1
        self.inercia = sum(
            ((X[self.etiquetas == j] - self.centros[j]) ** 2).sum()
            for j in range(self.k)
        )
        return self


# ---------------- elegir k ----------------
ks = range(2, 10)
inercias, siluetas = [], []
for k in ks:
    km = KMeansPropio(k, semilla=1).fit(X)
    inercias.append(km.inercia)
    siluetas.append(silhouette_score(X, km.etiquetas))

mejor_k = list(ks)[int(np.argmax(siluetas))]
print("k   inercia   silueta")
for k, ine, s in zip(ks, inercias, siluetas):
    print(f"{k:<3} {ine:>8.2f}   {s:.3f}")
print(f"\nMejor k segun silueta: {mejor_k}")

# ---------------- modelo final ----------------
final = KMeansPropio(2, semilla=1).fit(X)
sk = KMeans(n_clusters=mejor_k, n_init=10, random_state=1).fit(X)

print(f"\nPropio : inercia={final.inercia:.2f}  iteraciones={final.iteraciones}")
print(f"sklearn: inercia={sk.inertia_:.2f}  iteraciones={sk.n_iter_}")

centros_reales = escalador.inverse_transform(final.centros)
print("\nPerfil de cada grupo (escala original):")
for j, (g, v) in enumerate(centros_reales):
    cant = np.sum(final.etiquetas == j)
    print(f"  Grupo {j}: {cant:>3} clientes | gasto ~Q{g:,.0f} | {v:.1f} visitas/mes")

nuevo = escalador.transform([[1200, 12]])
grupo = np.linalg.norm(final.centros - nuevo, axis=1).argmin()
print(f"\nCliente nuevo (Q1,200 y 12 visitas) -> grupo {grupo}")

# ---------------- graficas ----------------
fig, ax = plt.subplots(1, 3, figsize=(17, 5))

ax[0].plot(list(ks), inercias, "o-")
ax[0].set_title("Metodo del codo")
ax[0].set_xlabel("k")
ax[0].set_ylabel("Inercia")

ax[1].plot(list(ks), siluetas, "o-", c="purple")
ax[1].axvline(mejor_k, ls="--", c="gray")
ax[1].set_title("Coeficiente de silueta")
ax[1].set_xlabel("k")

ax[2].scatter(datos[:, 0], datos[:, 1], c=final.etiquetas, cmap="tab10",
              alpha=0.7, edgecolor="k")
ax[2].scatter(centros_reales[:, 0], centros_reales[:, 1], c="red",
              marker="X", s=250, edgecolor="k", label="centroides")
ax[2].set_xlabel("Gasto mensual (Q)")
ax[2].set_ylabel("Visitas al mes")
ax[2].set_title(f"Segmentacion de clientes (k={mejor_k})")
ax[2].legend()

plt.tight_layout()
plt.show()
