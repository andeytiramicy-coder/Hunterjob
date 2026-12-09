import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from ai_advisor import analyze_job, generate_hr_reply
from config import HH_RESUME_PASTE
from database import get_all_jobs, mark_done
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, Response
from scraper import main_loop as parser_loop
import uvicorn

BASE_DIR = Path(__file__).parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(parser_loop())
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
async def index():
    return (BASE_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/mini.js")
async def mini_js():
    return Response(
        (BASE_DIR / "mini.js").read_text(encoding="utf-8"),
        media_type="application/javascript",
    )


@app.get("/api/jobs")
async def api_jobs():
    jobs = [j for j in get_all_jobs() if not j["is_read"]]
    return {"jobs": jobs, "resume": HH_RESUME_PASTE}


@app.post("/api/done/{job_id}")
async def api_done(job_id: str):
    mark_done(job_id)
    return {"ok": True}


@app.post("/api/analyze")
async def api_analyze(payload: dict):
    return await asyncio.to_thread(
        analyze_job,
        payload.get("title", ""),
        payload.get("link", ""),
        payload.get("desc", ""),
    )


@app.post("/api/hr_reply")
async def api_hr_reply(payload: dict):
    return await asyncio.to_thread(
        generate_hr_reply,
        payload.get("question", ""),
    )


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
