package main

import (
	"context"
	"fmt"
	"net/http"
	"slices"
	"time"

	"github.com/golang-jwt/jwt/v5"
	"github.com/modelcontextprotocol/go-sdk/auth"
)

// Reclamos que Robotín pone en el token de cada sesión.
//
//	{ "sub": "cliente15", "rol": "cliente", "cliente_id": 15, "exp": ... }
//	{ "sub": "farm.zona1", "rol": "farmaceutico", "sucursal_id": 1, "exp": ... }
//	{ "sub": "servicio:medicina", "rol": "farmaceutico", "exp": ... }   (token de servicio)
type Reclamos struct {
	Rol        string `json:"rol"`
	ClienteID  int    `json:"cliente_id,omitempty"`
	SucursalID int    `json:"sucursal_id,omitempty"`
	jwt.RegisteredClaims
}

// verificarToken valida la firma y la expiración del token y devuelve la identidad.
// El rol sale del token firmado, nunca de un argumento que escribe el modelo.
func verificarToken(secreto []byte) auth.TokenVerifier {
	return func(_ context.Context, token string, _ *http.Request) (*auth.TokenInfo, error) {
		var r Reclamos
		_, err := jwt.ParseWithClaims(token, &r, func(t *jwt.Token) (any, error) { return secreto, nil },
			jwt.WithValidMethods([]string{"HS256"}), // no acepta "none" ni otros algoritmos
			jwt.WithExpirationRequired(),
			jwt.WithLeeway(30*time.Second))
		if err != nil {
			return nil, fmt.Errorf("%w: %v", auth.ErrInvalidToken, err)
		}
		if !slices.Contains(roles, r.Rol) {
			return nil, fmt.Errorf("%w: rol desconocido %q", auth.ErrInvalidToken, r.Rol)
		}
		return &auth.TokenInfo{
			UserID:     r.Subject, // el SDK lo usa para que nadie use la sesión de otro usuario
			Expiration: r.ExpiresAt.Time,
			Extra:      map[string]any{"rol": r.Rol, "cliente_id": r.ClienteID, "sucursal_id": r.SucursalID},
		}, nil
	}
}

func rolDe(info *auth.TokenInfo) string {
	rol, _ := info.Extra["rol"].(string)
	return rol
}
