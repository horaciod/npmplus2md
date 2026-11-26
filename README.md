# npmplus2md

Herramienta en Python para documentar en formato Markdown (`.md`) todos los sitios, URLs, redirecciones y configuraciones especiales almacenadas en la base de datos SQLite de **NPMplus** (Nginx Proxy Manager Plus).

## Características

- **Sin dependencias externas**: usa únicamente la librería estándar de Python 3 (`sqlite3`, `json`, `argparse`, `pathlib`).
- **Inventario completo** de registros no eliminados (`is_deleted = 0`), incluyendo activos y deshabilitados:
  - Tabla resumen de **Proxy Hosts** (URLs, destino, estado, certificado SSL y vencimiento, flags).
  - Tabla de **Redirection Hosts** (dominio origen, destino, código HTTP, `preserve_path`).
  - Detalle de sitios con **configuraciones especiales**:
    - Bloques `advanced_config` y `npmplus_location_config` en Nginx.
    - `locations` personalizadas (path, destino, estado y flags propios).
    - Flags de NPMplus (`npmplus_auth_request` / Anubis, `CrowdSec AppSec`, `HTTP/3`, `Disable URI Sanitisation`, `Trust X-Forwarded-Proto`, `WebSocket`, etc.).
    - Access Lists asociadas (nombre y usuarios autorizados).
- **Seguro por diseño (sin exportación de claves)**: el script **no consulta ni exporta** contraseñas, hashes, tokens ni secretos (`access_list_auth.password`, `auth.secret`, `certificate.meta`, `user`, `setting`).

## Requisitos

- Python 3.10 o superior.
- Una copia de la base de datos SQLite de NPMplus (por ejemplo `db_backup.sqlite`).

## Cómo exportar la base de datos desde NPMplus

Para evitar inconsistencias o bloqueos si NPMplus está corriendo con SQLite en modo WAL, se recomienda generar un backup consistente usando `.backup` de SQLite antes de copiar el archivo:

### Opción 1: Script rápido desde el host Docker

```bash
#!/usr/bin/env bash
set -euo pipefail

CONTAINER_NAME="${1:-npmplus}"
DB_IN_CONTAINER="/data/database.sqlite"
OUT_FILE="${2:-./db_backup.sqlite}"

# Crea un snapshot consistente dentro del contenedor usando sqlite3 .backup
docker exec "$CONTAINER_NAME" sh -c "sqlite3 '$DB_IN_CONTAINER' \".backup '/tmp/db_backup.sqlite'\""
docker cp "$CONTAINER_NAME:/tmp/db_backup.sqlite" "$OUT_FILE"
docker exec "$CONTAINER_NAME" rm -f /tmp/db_backup.sqlite

echo "Backup exportado correctamente en: $OUT_FILE"
```

> **Nota**: si tu contenedor no incluye el binario `sqlite3` o montás `/opt/npmplus/data` como volumen en el host, podés ejecutar `sqlite3` directamente en el host sobre el archivo montado:
> ```bash
> sqlite3 /ruta/al/volumen/data/database.sqlite ".backup './db_backup.sqlite'"
> ```

### Opción 2: Copia directa (solo con el contenedor detenido)

```bash
docker stop npmplus
cp /ruta/al/volumen/data/database.sqlite ./db_backup.sqlite
docker start npmplus
```

## Uso

```bash
python3 export_npmplus_sites.py --db ./db_backup.sqlite --output ./npmplus_sites.md
```

Si se omiten los argumentos, usa por defecto `./db_backup.sqlite` y `./npmplus_sites.md`:

```bash
python3 export_npmplus_sites.py
```

## Estructura del repositorio

- `export_npmplus_sites.py`: script principal de exportación a Markdown.
- `schema.sql`: estructura completa (DDL, sin datos) de las tablas de la base de datos SQLite de NPMplus para referencia y registro.
- `.gitignore`: excluye archivos `*.sqlite`, `*.db` y `npmplus_sites.md` para evitar subir accidentalmente datos reales al repositorio.
- `LICENSE`: licencia del proyecto.
