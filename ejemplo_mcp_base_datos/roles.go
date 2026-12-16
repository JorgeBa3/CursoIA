package main

import (
	"bufio"
	"context"
	"fmt"
	"os"
	"strings"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

// Los tres roles de Robotín y el usuario de PostgreSQL de cada uno (creados por roles.sql).
var roles = []string{"cliente", "farmaceutico", "gerente"}

var usuarioBD = map[string]string{
	"cliente":      "robotin_cliente",
	"farmaceutico": "robotin_farmaceutico",
	"gerente":      "robotin_gerente",
}

// abrirPools abre un pool de conexiones por rol. Cada pool entra con el usuario
// de PostgreSQL de su rol, así que una consulta del cliente nunca puede leer
// más de lo que roles.sql le permite a robotin_cliente.
func abrirPools(ctx context.Context) (map[string]*pgxpool.Pool, error) {
	pools := map[string]*pgxpool.Pool{}
	for _, rol := range roles {
		clave := requerida("BD_CLAVE_" + strings.ToUpper(rol)) // BD_CLAVE_CLIENTE, ...
		cfg, err := pgxpool.ParseConfig(fmt.Sprintf("host=%s port=%s dbname=%s user=%s password=%s",
			valor("BD_HOST", "localhost"), valor("BD_PUERTO", "5432"), valor("BD_NOMBRE", "farmacia"),
			usuarioBD[rol], clave))
		if err != nil {
			return nil, err
		}
		cfg.MaxConns = 4
		cfg.ConnConfig.RuntimeParams["application_name"] = "robotin-bd-" + rol
		pool, err := pgxpool.NewWithConfig(ctx, cfg)
		if err != nil {
			return nil, err
		}
		c, cancel := context.WithTimeout(ctx, 5*time.Second)
		err = pool.Ping(c)
		cancel()
		if err != nil {
			return nil, fmt.Errorf("usuario %s: %w", usuarioBD[rol], err)
		}
		pools[rol] = pool
	}
	return pools, nil
}

func cerrarPools(pools map[string]*pgxpool.Pool) {
	for _, p := range pools {
		p.Close()
	}
}

// cargarEnv lee líneas NOMBRE=valor de un archivo, si existe. No reemplaza
// variables que ya estén definidas en la terminal.
func cargarEnv(archivo string) {
	f, err := os.Open(archivo)
	if err != nil {
		return
	}
	defer f.Close()
	s := bufio.NewScanner(f)
	for s.Scan() {
		linea := strings.TrimSpace(s.Text())
		if linea == "" || strings.HasPrefix(linea, "#") {
			continue
		}
		if k, v, ok := strings.Cut(linea, "="); ok && os.Getenv(strings.TrimSpace(k)) == "" {
			os.Setenv(strings.TrimSpace(k), strings.TrimSpace(v))
		}
	}
}
