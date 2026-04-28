from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import runs, tasks, test_cases, variants


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="PromptLens",
        description="Prompt engineering evaluation framework",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(tasks.router)
    app.include_router(variants.router)
    app.include_router(test_cases.router)
    app.include_router(runs.router)

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
