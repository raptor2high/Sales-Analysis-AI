"""FastAPI entry point for the sales API and dashboard."""

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR.parent / 'sales-ai'
PUBLIC_DIR = FRONTEND_DIR / 'public'
load_dotenv(BASE_DIR / '.env')

from src.logger import logger
from src.routes import router


def dashboard_file(filename: str = '') -> FileResponse:
    if filename and not Path(filename).anchor:
        asset = (PUBLIC_DIR / filename).resolve()
        if asset.is_relative_to(PUBLIC_DIR.resolve()) and asset.is_file():
            return FileResponse(asset)
    return FileResponse(FRONTEND_DIR / 'index.html')


def create_app() -> FastAPI:
    app = FastAPI(
        title='Sales Analysis AI',
        debug=os.getenv('APP_ENV', os.getenv('NODE_ENV', 'production')).lower() != 'production',
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        redirect_slashes=False,
    )
    app.include_router(router)

    hosts = ['localhost', '127.0.0.1', '[::1]']
    configured_hosts = (
        os.getenv('ALLOWED_HOSTS', os.getenv('DJANGO_ALLOWED_HOSTS', '')),
        os.getenv('RENDER_EXTERNAL_HOSTNAME', ''),
    )
    for host in ','.join(configured_hosts).split(','):
        host = host.strip().lower()
        if host.startswith('.'):
            hosts.extend((host[1:], '*' + host))
        elif host:
            hosts.append(host)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts, www_redirect=False)
    app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])

    @app.api_route('/', methods=['GET', 'HEAD'])
    def dashboard():
        return dashboard_file()

    @app.exception_handler(404)
    async def dashboard_fallback(request: Request, exc: HTTPException):
        if request.method in ('GET', 'HEAD'):
            return await run_in_threadpool(dashboard_file, request.scope['path'][1:])
        return JSONResponse({'detail': exc.detail}, status_code=404)

    @app.exception_handler(500)
    async def internal_error(request: Request, exc: Exception):
        logger.error('Unhandled error for %s', request.url.path, exc_info=exc)
        return JSONResponse({'error': 'Internal server error'}, status_code=500)

    return app


app = create_app()
