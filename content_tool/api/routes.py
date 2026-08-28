"""FastAPI 路由"""

from __future__ import annotations

from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from content_tool.db import db
from content_tool.generator.manager import GenerationManager
from content_tool.keywords.queue import KeywordQueue
from content_tool.llm import LLMClient
from content_tool.models import ContentType
from content_tool.pipeline import Pipeline
from content_tool.publisher.publisher import Publisher
from content_tool.research.profile_builder import ResearchEngine

app = FastAPI(title="文章·故事·小说生成工具", version="1.0.0")


class ResearchRequest(BaseModel):
    keyword: str
    use_llm: bool = True


class MineRequest(BaseModel):
    seeds: list[str]
    expand: bool = True
    channels: Optional[list[str]] = None


class GenerateRequest(BaseModel):
    profile_id: str
    content_type: Optional[str] = None
    chapter: int = 1


class PipelineRequest(BaseModel):
    seeds: list[str] = []
    count: int = 10
    content_type: Optional[str] = None
    skip_publish: bool = False
    dry_run: bool = False


class PublishRequest(BaseModel):
    content_id: str


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/research/run")
def research_run(req: ResearchRequest):
    engine = ResearchEngine(LLMClient() if req.use_llm else None)
    profile = engine.run(req.keyword, use_llm=req.use_llm)
    return profile.model_dump()


@app.get("/api/universe/{profile_id}")
def universe_get(profile_id: str):
    universe = db.get_universe(profile_id)
    if not universe:
        raise HTTPException(404, "故事宇宙不存在")
    return universe.model_dump()


@app.get("/api/research/{profile_id}")
def research_get(profile_id: str):
    profile = db.get_profile(profile_id)
    if not profile:
        raise HTTPException(404, "画像不存在")
    return profile.model_dump()


@app.post("/api/keywords/mine")
def keywords_mine(req: MineRequest):
    tasks = KeywordQueue().mine(req.seeds, expand=req.expand, channels=req.channels)
    return [t.model_dump() for t in tasks]


@app.get("/api/keywords/queue")
def keywords_queue(status: str = "pending", limit: int = 50):
    tasks = db.list_keyword_tasks(status=status, limit=limit)
    return [t.model_dump() for t in tasks]


@app.post("/api/keywords/expand")
def keywords_expand(keyword: str):
    return KeywordQueue().expand_only(keyword)


@app.post("/api/generate")
def generate(req: GenerateRequest):
    profile = db.get_profile(req.profile_id)
    if not profile:
        raise HTTPException(400, "无 ContentProfile，无法生成")
    ctype = ContentType(req.content_type) if req.content_type else None
    content = GenerationManager(LLMClient()).generate(profile, content_type=ctype, chapter=req.chapter)
    return content.model_dump()


@app.post("/api/publish")
def publish(req: PublishRequest):
    content = db.get_content(req.content_id)
    if not content:
        raise HTTPException(404, "内容不存在")
    url = Publisher().publish(content)
    return {"url": url, "content_id": content.id}


@app.post("/api/pipeline/run")
def pipeline_run(req: PipelineRequest):
    ctype = ContentType(req.content_type) if req.content_type else None
    result = Pipeline(use_llm=not req.dry_run).run(
        seeds=req.seeds or None,
        count=req.count,
        content_type=ctype,
        skip_publish=req.skip_publish,
        dry_run=req.dry_run,
    )
    return result.__dict__


@app.get("/api/analytics/dashboard")
def dashboard():
    return db.dashboard_stats()
