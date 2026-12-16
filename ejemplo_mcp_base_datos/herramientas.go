package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"regexp"
	"strings"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgtype"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/modelcontextprotocol/go-sdk/mcp"
)

const maxFilas = 200

// nuevoServidor arma el servidor MCP de un rol. Todos los roles reciben
// listar_vistas, describir_vista y consultar; solo el gerente recibe explicar_consulta.
func nuevoServidor(rol string, pool *pgxpool.Pool) *mcp.Server {
	s := mcp.NewServer(&mcp.Implementation{Name: "robotin-base-de-datos", Version: "1.0.0"},
		&mcp.ServerOptions{Instructions: "Consultas de solo lectura sobre la base de la farmacia. Rol de esta sesión: " + rol})
	soloLectura := &mcp.ToolAnnotations{ReadOnlyHint: true, IdempotentHint: true}

	mcp.AddTool(s, &mcp.Tool{
		Name:        "listar_vistas",
		Description: "Lista las vistas y tablas que este rol puede consultar, con su descripción.",
		Annotations: soloLectura,
	}, func(ctx context.Context, req *mcp.CallToolRequest, _ struct{}) (*mcp.CallToolResult, any, error) {
		bitacora(req, "listar_vistas", "")
		v, err := listarVistas(ctx, pool)
		return comoTexto(v, err)
	})

	type entradaDescribir struct {
		Nombre string `json:"nombre" jsonschema:"nombre de la vista, por ejemplo v_catalogo_publico o vistas.v_catalogo"`
	}
	mcp.AddTool(s, &mcp.Tool{
		Name:        "describir_vista",
		Description: "Devuelve las columnas y tipos de una vista o tabla que este rol puede consultar.",
		Annotations: soloLectura,
	}, func(ctx context.Context, req *mcp.CallToolRequest, in entradaDescribir) (*mcp.CallToolResult, any, error) {
		bitacora(req, "describir_vista", in.Nombre)
		v, err := describirVista(ctx, pool, in.Nombre)
		return comoTexto(v, err)
	})

	type entradaSQL struct {
		SQL string `json:"sql" jsonschema:"una sola sentencia SELECT (o WITH ... SELECT)"`
	}
	mcp.AddTool(s, &mcp.Tool{
		Name:        "consultar",
		Description: fmt.Sprintf("Ejecuta una sentencia SELECT de solo lectura y devuelve hasta %d filas.", maxFilas),
		Annotations: soloLectura,
	}, func(ctx context.Context, req *mcp.CallToolRequest, in entradaSQL) (*mcp.CallToolResult, any, error) {
		bitacora(req, "consultar", in.SQL)
		v, err := consultar(ctx, pool, in.SQL)
		return comoTexto(v, err)
	})

	if rol == "gerente" {
		mcp.AddTool(s, &mcp.Tool{
			Name:        "explicar_consulta",
			Description: "Muestra el plan de ejecución (EXPLAIN) de una sentencia SELECT, sin ejecutarla.",
			Annotations: soloLectura,
		}, func(ctx context.Context, req *mcp.CallToolRequest, in entradaSQL) (*mcp.CallToolResult, any, error) {
			bitacora(req, "explicar_consulta", in.SQL)
			v, err := explicar(ctx, pool, in.SQL)
			return comoTexto(v, err)
		})
	}

	// Resources: el catálogo de vistas y el detalle de cada una.
	s.AddResource(&mcp.Resource{
		URI: "bd://vistas", Name: "vistas", MIMEType: "application/json",
		Description: "Vistas y tablas que este rol puede consultar",
	}, func(ctx context.Context, req *mcp.ReadResourceRequest) (*mcp.ReadResourceResult, error) {
		v, err := listarVistas(ctx, pool)
		return comoRecurso(req.Params.URI, v, err)
	})
	s.AddResourceTemplate(&mcp.ResourceTemplate{
		URITemplate: "bd://vistas/{nombre}", Name: "vista", MIMEType: "application/json",
		Description: "Columnas y tipos de una vista",
	}, func(ctx context.Context, req *mcp.ReadResourceRequest) (*mcp.ReadResourceResult, error) {
		nombre := strings.TrimPrefix(req.Params.URI, "bd://vistas/")
		v, err := describirVista(ctx, pool, nombre)
		if err != nil {
			return nil, mcp.ResourceNotFoundError(req.Params.URI)
		}
		return comoRecurso(req.Params.URI, v, nil)
	})

	// Prompt: guía al modelo para pasar de una pregunta en español a SQL.
	s.AddPrompt(&mcp.Prompt{
		Name:        "pregunta_a_sql",
		Description: "Convierte una pregunta en español en una consulta SELECT sobre las vistas permitidas",
		Arguments:   []*mcp.PromptArgument{{Name: "pregunta", Description: "La pregunta del usuario", Required: true}},
	}, func(_ context.Context, req *mcp.GetPromptRequest) (*mcp.GetPromptResult, error) {
		texto := "Responde esta pregunta con datos de la farmacia: " + req.Params.Arguments["pregunta"] + "\n\n" +
			"1. Usa listar_vistas para ver qué puedes consultar.\n" +
			"2. Usa describir_vista en las vistas que necesites.\n" +
			"3. Escribe UNA sentencia SELECT y ejecútala con consultar.\n" +
			"4. Responde en español y muestra el SQL que usaste.\n" +
			"Si la información no está en las vistas permitidas, dilo: no intentes otras tablas."
		return &mcp.GetPromptResult{Messages: []*mcp.PromptMessage{{Role: "user", Content: &mcp.TextContent{Text: texto}}}}, nil
	})
	return s
}

// ---------- Consultas ----------

func listarVistas(ctx context.Context, pool *pgxpool.Pool) (any, error) {
	// information_schema solo muestra lo que el usuario conectado puede ver.
	return filas(ctx, pool, `
		SELECT table_schema || '.' || table_name AS nombre,
		       CASE table_type WHEN 'VIEW' THEN 'vista' ELSE 'tabla' END AS tipo,
		       obj_description(format('%I.%I', table_schema, table_name)::regclass) AS descripcion
		FROM information_schema.tables
		WHERE table_schema IN ('vistas', 'farmacia')
		  AND has_table_privilege(format('%I.%I', table_schema, table_name), 'SELECT')
		ORDER BY 1`)
}

var nombreValido = regexp.MustCompile(`^([a-z_][a-z0-9_]*\.)?[a-z_][a-z0-9_]*$`)

func describirVista(ctx context.Context, pool *pgxpool.Pool, nombre string) (any, error) {
	nombre = strings.ToLower(strings.TrimSpace(nombre))
	if !nombreValido.MatchString(nombre) {
		return nil, errors.New("nombre de vista no válido")
	}
	esquema, tabla, ok := strings.Cut(nombre, ".")
	if !ok {
		esquema, tabla = "vistas", nombre
	}
	v, err := filas(ctx, pool, `
		SELECT column_name AS columna, data_type AS tipo
		FROM information_schema.columns
		WHERE table_schema = $1 AND table_name = $2
		ORDER BY ordinal_position`, esquema, tabla)
	if err == nil && len(v.(map[string]any)["filas"].([]map[string]any)) == 0 {
		return nil, fmt.Errorf("la vista %s no existe o este rol no tiene permiso para verla", nombre)
	}
	return v, err
}

// validarSelect es un primer filtro; la seguridad real la dan el usuario de
// PostgreSQL del rol y la transacción de solo lectura.
func validarSelect(sql string) (string, error) {
	q := strings.TrimSpace(sql)
	q = strings.TrimSpace(strings.TrimSuffix(q, ";"))
	l := strings.ToLower(q)
	switch {
	case q == "":
		return "", errors.New("la consulta está vacía")
	case strings.Contains(q, ";"):
		return "", errors.New("solo se permite una sentencia")
	case strings.Contains(q, "--") || strings.Contains(q, "/*"):
		return "", errors.New("no se permiten comentarios en la consulta")
	case !strings.HasPrefix(l, "select") && !strings.HasPrefix(l, "with"):
		return "", errors.New("solo se permiten consultas SELECT")
	}
	return q, nil
}

func consultar(ctx context.Context, pool *pgxpool.Pool, sql string) (any, error) {
	q, err := validarSelect(sql)
	if err != nil {
		return nil, err
	}
	// Se piden maxFilas + 1 para saber si el resultado se cortó.
	return filasLectura(ctx, pool, fmt.Sprintf("SELECT * FROM (%s) AS consulta LIMIT %d", q, maxFilas+1))
}

func explicar(ctx context.Context, pool *pgxpool.Pool, sql string) (any, error) {
	q, err := validarSelect(sql)
	if err != nil {
		return nil, err
	}
	return filasLectura(ctx, pool, "EXPLAIN "+q)
}

// filasLectura ejecuta la consulta dentro de una transacción READ ONLY con tiempo límite.
func filasLectura(ctx context.Context, pool *pgxpool.Pool, sql string) (any, error) {
	tx, err := pool.BeginTx(ctx, pgx.TxOptions{AccessMode: pgx.ReadOnly})
	if err != nil {
		return nil, err
	}
	defer tx.Rollback(ctx) // nunca se hace COMMIT: no hay nada que guardar
	if _, err := tx.Exec(ctx, "SET LOCAL statement_timeout = '5s'"); err != nil {
		return nil, err
	}
	return filas(ctx, tx, sql)
}

type consultor interface {
	Query(ctx context.Context, sql string, args ...any) (pgx.Rows, error)
}

// filas convierte el resultado en {columnas, filas, truncado}.
func filas(ctx context.Context, db consultor, sql string, args ...any) (any, error) {
	rows, err := db.Query(ctx, sql, args...)
	if err != nil {
		return nil, limpiarError(err)
	}
	defer rows.Close()
	var cols []string
	for _, f := range rows.FieldDescriptions() {
		cols = append(cols, f.Name)
	}
	out := []map[string]any{}
	truncado := false
	for rows.Next() {
		if len(out) == maxFilas {
			truncado = true
			break
		}
		vals, err := rows.Values()
		if err != nil {
			return nil, err
		}
		fila := map[string]any{}
		for i, v := range vals {
			fila[cols[i]] = aJSON(v)
		}
		out = append(out, fila)
	}
	if err := rows.Err(); err != nil {
		return nil, limpiarError(err)
	}
	return map[string]any{"columnas": cols, "filas": out, "truncado": truncado}, nil
}

func aJSON(v any) any {
	switch x := v.(type) {
	case pgtype.Numeric:
		f, _ := x.Float64Value()
		return f.Float64
	case []byte:
		return string(x)
	default:
		return x
	}
}

// limpiarError deja el mensaje de PostgreSQL (por ejemplo, "permission denied")
// sin detalles internos del servidor.
func limpiarError(err error) error {
	msg := err.Error()
	if i := strings.Index(msg, " (SQLSTATE"); i > 0 {
		msg = msg[:i]
	}
	return errors.New(msg)
}

// ---------- Utilidades ----------

func comoTexto(v any, err error) (*mcp.CallToolResult, any, error) {
	if err != nil {
		return &mcp.CallToolResult{IsError: true, Content: []mcp.Content{&mcp.TextContent{Text: "Error: " + err.Error()}}}, nil, nil
	}
	return &mcp.CallToolResult{Content: []mcp.Content{&mcp.TextContent{Text: aTextoJSON(v)}}}, nil, nil
}

func comoRecurso(uri string, v any, err error) (*mcp.ReadResourceResult, error) {
	if err != nil {
		return nil, err
	}
	return &mcp.ReadResourceResult{Contents: []*mcp.ResourceContents{{URI: uri, MIMEType: "application/json", Text: aTextoJSON(v)}}}, nil
}

// aTextoJSON convierte el resultado en JSON legible (sin escapar <, > ni &).
func aTextoJSON(v any) string {
	var b strings.Builder
	enc := json.NewEncoder(&b)
	enc.SetEscapeHTML(false)
	enc.SetIndent("", "  ")
	enc.Encode(v)
	return b.String()
}

// bitacora registra quién llamó qué. La identidad sale del token, no del modelo.
func bitacora(req *mcp.CallToolRequest, tool, detalle string) {
	usuario, rol := "?", "?"
	if req.Extra != nil && req.Extra.TokenInfo != nil {
		usuario, rol = req.Extra.TokenInfo.UserID, rolDe(req.Extra.TokenInfo)
	}
	log.Printf("[%s/%s] %s %s", rol, usuario, tool, strings.Join(strings.Fields(detalle), " "))
}
