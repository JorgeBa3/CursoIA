// Servidor MCP de Base de datos de Robotín (ejemplo de referencia).
//
// Flujo de cada solicitud:
//  1. Robotín llama a POST /mcp con "Authorization: Bearer <token>".
//  2. verificarToken valida la firma HS256 y la expiración, y saca el rol y el usuario.
//  3. servidorPara entrega el servidor MCP de ese rol: cada rol ve solo sus tools.
//  4. Cada tool usa el pool de conexiones del usuario de PostgreSQL de ese rol,
//     así que PostgreSQL es quien decide qué puede leer (GRANT y vistas).
package main

import (
	"context"
	"log"
	"net/http"
	"os"
	"time"

	"github.com/modelcontextprotocol/go-sdk/auth"
	"github.com/modelcontextprotocol/go-sdk/mcp"
)

func main() {
	cargarEnv(".env") // variables de entorno desde .env, si existe

	secreto := []byte(requerida("JWT_SECRETO"))
	ctx := context.Background()

	// Un pool de conexiones por rol, cada uno con su propio usuario de PostgreSQL.
	pools, err := abrirPools(ctx)
	if err != nil {
		log.Fatalf("no se pudo conectar a PostgreSQL: %v", err)
	}
	defer cerrarPools(pools)

	// Un servidor MCP por rol, creado una sola vez al arrancar.
	servidores := map[string]*mcp.Server{}
	for _, rol := range roles {
		servidores[rol] = nuevoServidor(rol, pools[rol])
	}

	// El token ya fue validado por el middleware; aquí solo se elige el servidor del rol.
	servidorPara := func(r *http.Request) *mcp.Server {
		info := auth.TokenInfoFromContext(r.Context())
		if info == nil {
			return nil
		}
		return servidores[rolDe(info)]
	}

	handler := mcp.NewStreamableHTTPHandler(servidorPara, &mcp.StreamableHTTPOptions{
		JSONResponse:          true,                            // respuestas JSON simples (más fáciles de probar)
		CrossOriginProtection: http.NewCrossOriginProtection(), // rechaza llamadas desde páginas web de otro origen
	})

	// Sin token válido: 401 antes de llegar al servidor MCP.
	protegido := auth.RequireBearerToken(verificarToken(secreto), nil)(handler)

	mux := http.NewServeMux()
	mux.Handle("/mcp", registrar(protegido))

	puerto := valor("PUERTO", "8004")
	srv := &http.Server{Addr: ":" + puerto, Handler: mux, ReadHeaderTimeout: 10 * time.Second}
	log.Printf("Servidor MCP de Base de datos en http://localhost:%s/mcp", puerto)
	log.Fatal(srv.ListenAndServe())
}

// registrar escribe en la bitácora cada solicitud con su resultado.
func registrar(h http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		rw := &respuesta{ResponseWriter: w, codigo: 200}
		inicio := time.Now()
		h.ServeHTTP(rw, r)
		log.Printf("%s %s -> %d (%s)", r.Method, r.URL.Path, rw.codigo, time.Since(inicio).Round(time.Millisecond))
	})
}

type respuesta struct {
	http.ResponseWriter
	codigo int
}

func (r *respuesta) WriteHeader(c int) { r.codigo = c; r.ResponseWriter.WriteHeader(c) }

func requerida(nombre string) string {
	v := os.Getenv(nombre)
	if v == "" {
		log.Fatalf("falta la variable de entorno %s (revise el archivo .env)", nombre)
	}
	return v
}

func valor(nombre, porDefecto string) string {
	if v := os.Getenv(nombre); v != "" {
		return v
	}
	return porDefecto
}
