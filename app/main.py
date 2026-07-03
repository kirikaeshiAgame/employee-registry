from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, engine
from app.routers import employees


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="Реестр сотрудников", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(employees.router)


@app.get("/")
def root():
    return RedirectResponse(url="/employees")


@app.get("/media/{filename}")
def serve_media(filename: str):
    # settings.upload_dir is read on every request (not baked into a StaticFiles
    # mount at import time) so tests/deploys can point it at a different directory.
    file_path = Path(settings.upload_dir) / Path(filename).name
    if not file_path.is_file():
        raise HTTPException(status_code=404)
    return FileResponse(file_path)
