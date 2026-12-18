"""FastAPI app. Everything is mounted under /api so the web container can serve
the SPA at / and reverse-proxy /api to this service without a path rewrite."""
import os

from fastapi import APIRouter, FastAPI
from .csrf import install_csrf_guard
from .errors import install_error_handlers
from .routers import backups, catalog, games, prefs, profiles, tester
from .settings import settings

API_PREFIX = "/api"

# scripts/version.sh is the single source of the version. deploy.sh, the release
# workflow and the desktop build all stamp it into QS_APP_VERSION; the package
# manifests deliberately do not carry it.
API_VERSION = os.getenv("QS_APP_VERSION", "dev")

app = FastAPI(title="QuadStick Profile Studio API", version=API_VERSION,
              openapi_url=f"{API_PREFIX}/openapi.json", docs_url=f"{API_PREFIX}/docs",
              redoc_url=None,
              description="Wraps core/qsprofile: catalog, profiles, import/export, validation, "
                          "console conversion and printable reference cards.")

# There is no login (single-user), so nothing stops a page on the LAN from posting
# at the API. Refuse cross-origin state changes before anything else sees them.
install_csrf_guard(app, API_PREFIX)
# Errors carry a code and params beside their English `detail`, for the page's languages.
install_error_handlers(app)

api = APIRouter(prefix=API_PREFIX)
api.include_router(catalog.router)
api.include_router(profiles.router)
api.include_router(prefs.router)
api.include_router(tester.router)
api.include_router(backups.router)
api.include_router(games.router)


@api.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}


@api.get("/version", tags=["meta"])
def version():
    """What is actually running. deploy.sh stamps the image with the commit it
    built, so this is the answer to \"did my deploy land?\"."""
    # the readable deploy number (1.0, 1.1 ...) computed by scripts/version.sh
    return {"app_version": os.getenv("QS_APP_VERSION", "dev"),
            "commit": os.getenv("QS_GIT_SHA", "unknown"),
            "built": os.getenv("QS_BUILD_TIME", "unknown")}


app.include_router(api)


@app.get("/health", tags=["meta"], include_in_schema=False)
def health_root():
    """Kept unprefixed for the Docker health check and the NAS reverse proxy."""
    return {"status": "ok"}


# Desktop build only: serve web/dist from this process. Must come last so /api/* and
# /health above keep winning over the SPA catch-all.
if settings.static_dir:
    from .spa import mount_spa
    mount_spa(app, settings.static_dir)
