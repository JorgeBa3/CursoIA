import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report

np.random.seed(3)

# ---------------- datos ----------------
n = 200
horas = np.random.uniform(0, 20, n)
asistencia = np.random.uniform(40, 100, n)

# regla "real" (oculta) con algo de ruido
z = -12 + 0.45 * horas + 0.10 * asistencia + np.random.normal(0, 1.2, n)
aprueba = (z > 0).astype(int)

X = np.c_[horas, asistencia]
y = aprueba

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=3, stratify=y
)

escalador = StandardScaler()
X_train_s = escalador.fit_transform(X_train)
X_test_s = escalador.transform(X_test)


# ---------------- implementacion propia ----------------
def sigmoide(z):
    return 1 / (1 + np.exp(-z))


def entropia_cruzada(y, p):
    eps = 1e-12
    p = np.clip(p, eps, 1 - eps)
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


class RegresionLogistica:
    def __init__(self, alpha=0.1, epocas=2000):
        self.alpha = alpha
        self.epocas = epocas

    def fit(self, X, y):
        m, n = X.shape
        self.w = np.zeros(n)
        self.b = 0.0
        self.costos = []
        for _ in range(self.epocas):
            p = sigmoide(X @ self.w + self.b)
            dw = X.T @ (p - y) / m
            db = np.mean(p - y)
            self.w -= self.alpha * dw
            self.b -= self.alpha * db
            self.costos.append(entropia_cruzada(y, p))
        return self

    def predict_proba(self, X):
        return sigmoide(X @ self.w + self.b)

    def predict(self, X, umbral=0.5):
        return (self.predict_proba(X) >= umbral).astype(int)


propio = RegresionLogistica().fit(X_train_s, y_train)
sk = LogisticRegression().fit(X_train_s, y_train)

pred_propio = propio.predict(X_test_s)
pred_sk = sk.predict(X_test_s)

print("Pesos (escala estandarizada)")
print(f"  Propio : w={propio.w.round(3)}  b={propio.b:.3f}")
print(f"  sklearn: w={sk.coef_[0].round(3)}  b={sk.intercept_[0]:.3f}")

print(f"\nExactitud propio : {accuracy_score(y_test, pred_propio):.3f}")
print(f"Exactitud sklearn: {accuracy_score(y_test, pred_sk):.3f}")

print("\nMatriz de confusion (modelo propio)")
print(confusion_matrix(y_test, pred_propio))
print(classification_report(y_test, pred_propio,
                            target_names=["Reprueba", "Aprueba"]))

# probabilidad para un caso concreto
alumno = escalador.transform([[8, 75]])
print(f"Alumno con 8 h y 75% asistencia -> P(aprobar) = "
      f"{propio.predict_proba(alumno)[0]:.2%}")

# ---------------- graficas ----------------
fig, ax = plt.subplots(1, 3, figsize=(16, 5))

# curva sigmoide
zz = np.linspace(-8, 8, 200)
ax[0].plot(zz, sigmoide(zz))
ax[0].axhline(0.5, ls="--", c="gray")
ax[0].set_title("Funcion sigmoide")
ax[0].set_xlabel("z")
ax[0].set_ylabel("sigma(z)")

# frontera de decision en escala original
xx, yy = np.meshgrid(np.linspace(0, 20, 300), np.linspace(40, 100, 300))
malla = escalador.transform(np.c_[xx.ravel(), yy.ravel()])
zp = propio.predict_proba(malla).reshape(xx.shape)
cont = ax[1].contourf(xx, yy, zp, levels=20, cmap="RdYlGn", alpha=0.6)
ax[1].contour(xx, yy, zp, levels=[0.5], colors="k", linewidths=2)
ax[1].scatter(X[y == 0, 0], X[y == 0, 1], c="red", edgecolor="k", label="Reprueba")
ax[1].scatter(X[y == 1, 0], X[y == 1, 1], c="green", edgecolor="k", label="Aprueba")
ax[1].set_xlabel("Horas de estudio")
ax[1].set_ylabel("Asistencia (%)")
ax[1].set_title("Frontera de decision (P = 0.5)")
ax[1].legend()
fig.colorbar(cont, ax=ax[1], label="P(aprobar)")

ax[2].plot(propio.costos)
ax[2].set_title("Entropia cruzada por epoca")
ax[2].set_xlabel("Epoca")
ax[2].set_ylabel("Costo")

plt.tight_layout()
plt.show()
