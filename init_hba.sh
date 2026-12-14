#!/bin/bash
# solo se aceptan conexiones de red cifradas con TLS
set -e
sed -i -E 's/^host(\s+all\s+all\s+all\s+scram-sha-256)/hostssl\1/' "$PGDATA/pg_hba.conf"
