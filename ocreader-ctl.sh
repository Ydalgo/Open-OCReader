#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

CMD="${1:-help}"
PROFILE_FLAG=""
if [[ "${2:-}" == "--https" ]]; then
  PROFILE_FLAG="--profile https"
fi

case "$CMD" in
  start)
    docker compose $PROFILE_FLAG up -d
    echo "Servidor iniciado. Web Móvil/PWA: http://localhost:${OPEN_OCREADER_PORT:-8000}/app"
    ;;
  stop)
    docker compose --profile https --profile tls down
    ;;
  restart)
    docker compose $PROFILE_FLAG restart
    ;;
  status)
    docker compose ps
    ;;
  logs)
    docker compose logs -f --tail=100
    ;;
  update)
    echo "[Open OCReader] Actualizando imagen y reiniciando sin perder datos/modelos/ ni datos/config/..."
    docker compose $PROFILE_FLAG pull || docker compose $PROFILE_FLAG build
    docker compose $PROFILE_FLAG up -d
    ;;
  key)
    if [[ -f "datos/config/server.env" ]]; then
      cat datos/config/server.env
    else
      echo "Aún no se ha generado datos/config/server.env (arranca el servidor primero)."
    fi
    ;;
  *)
    echo "Uso: ./ocreader-ctl.sh {start|stop|restart|status|logs|update|key} [--https]"
    exit 1
    ;;
esac
