# Compila el servidor MCP y el generador de tokens (no hace falta instalar Go).
FROM golang:1.25-alpine AS compilar
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -o /servidor . && CGO_ENABLED=0 go build -o /token ./cmd/token

FROM alpine:3.22
COPY --from=compilar /servidor /usr/local/bin/servidor
COPY --from=compilar /token /usr/local/bin/token
EXPOSE 8004
CMD ["servidor"]
