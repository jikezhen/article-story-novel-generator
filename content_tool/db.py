"""SQLite 数据库"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator, Optional

from content_tool.config import settings
from content_tool.models import (
    Content,
    ContentProfile,
    GenerationLog,
    KeywordStatus,
    KeywordTask,
)


def _json_dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


def _json_loads(raw: str | None, default: Any = None) -> Any:
    if not raw:
        return default if default is not None else {}
    return json.loads(raw)


class Database:
    def __init__(self, path: Path | None = None):
        self.path = path or settings.db_path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS keyword_tasks (
                    id TEXT PRIMARY KEY,
                    keyword TEXT NOT NULL,
                    keyword_type TEXT,
                    monthly_volume INTEGER DEFAULT 0,
                    competition REAL DEFAULT 0,
                    kqs_score REAL DEFAULT 0,
                    source_channel TEXT,
                    parent_keyword TEXT,
                    intent TEXT,
                    content_type TEXT,
                    priority INTEGER DEFAULT 50,
                    status TEXT DEFAULT 'pending',
                    profile_id TEXT,
                    content_id TEXT,
                    url TEXT,
                    gsc_impressions INTEGER DEFAULT 0,
                    gsc_clicks INTEGER DEFAULT 0,
                    retry_count INTEGER DEFAULT 0,
                    error_message TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    UNIQUE(keyword)
                );
                CREATE TABLE IF NOT EXISTS content_profiles (
                    id TEXT PRIMARY KEY,
                    source_keyword TEXT NOT NULL,
                    created_at TEXT,
                    research_mode TEXT,
                    confidence_score REAL,
                    data TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS contents (
                    id TEXT PRIMARY KEY,
                    profile_id TEXT NOT NULL,
                    keyword TEXT,
                    content_type TEXT,
                    title TEXT,
                    meta_description TEXT,
                    body TEXT,
                    share_kit TEXT,
                    critic_scores TEXT,
                    critic_total REAL,
                    status TEXT,
                    url TEXT,
                    created_at TEXT
                );
                CREATE TABLE IF NOT EXISTS generation_logs (
                    id TEXT PRIMARY KEY,
                    task_id TEXT,
                    content_id TEXT,
                    step TEXT,
                    model TEXT,
                    tokens INTEGER,
                    duration_ms INTEGER,
                    success INTEGER,
                    message TEXT,
                    created_at TEXT
                );
                CREATE TABLE IF NOT EXISTS story_universes (
                    id TEXT PRIMARY KEY,
                    profile_id TEXT NOT NULL UNIQUE,
                    source_keyword TEXT,
                    created_at TEXT,
                    data TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS work_bundles (
                    id TEXT PRIMARY KEY,
                    profile_id TEXT NOT NULL,
                    keyword TEXT,
                    work_type TEXT,
                    scope TEXT,
                    title TEXT,
                    total_chapters INTEGER,
                    total_words INTEGER DEFAULT 0,
                    chapter_ids TEXT,
                    output_path TEXT,
                    status TEXT,
                    created_at TEXT
                );
                """
            )
        self._migrate()

    def _migrate(self) -> None:
        with self.connect() as conn:
            for col, typedef in [("chapter_number", "INTEGER"), ("work_id", "TEXT")]:
                try:
                    conn.execute(f"ALTER TABLE contents ADD COLUMN {col} {typedef}")
                except sqlite3.OperationalError:
                    pass

    # --- Keyword tasks ---

    def save_keyword_task(self, task: KeywordTask) -> KeywordTask:
        task.updated_at = datetime.utcnow()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO keyword_tasks (
                    id, keyword, keyword_type, monthly_volume, competition,
                    kqs_score, source_channel, parent_keyword, intent, content_type,
                    priority, status, profile_id, content_id, url,
                    gsc_impressions, gsc_clicks, retry_count, error_message,
                    created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(keyword) DO UPDATE SET
                    monthly_volume=excluded.monthly_volume,
                    kqs_score=excluded.kqs_score,
                    priority=excluded.priority,
                    status=excluded.status,
                    profile_id=excluded.profile_id,
                    content_id=excluded.content_id,
                    url=excluded.url,
                    retry_count=excluded.retry_count,
                    error_message=excluded.error_message,
                    updated_at=excluded.updated_at
                """,
                (
                    task.id, task.keyword, task.keyword_type, task.monthly_volume,
                    task.competition, task.kqs_score, task.source_channel,
                    task.parent_keyword, task.intent, task.content_type.value,
                    task.priority, task.status.value, task.profile_id,
                    task.content_id, task.url, task.gsc_impressions,
                    task.gsc_clicks, task.retry_count, task.error_message,
                    task.created_at.isoformat(), task.updated_at.isoformat(),
                ),
            )
        return task

    def get_keyword_task(self, task_id: str) -> Optional[KeywordTask]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM keyword_tasks WHERE id=?", (task_id,)
            ).fetchone()
        return self._row_to_task(row) if row else None

    def get_keyword_by_text(self, keyword: str) -> Optional[KeywordTask]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM keyword_tasks WHERE keyword=?", (keyword,)
            ).fetchone()
        return self._row_to_task(row) if row else None

    def list_keyword_tasks(
        self, status: str | None = None, limit: int = 100
    ) -> list[KeywordTask]:
        with self.connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM keyword_tasks WHERE status=? ORDER BY priority DESC, kqs_score DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM keyword_tasks ORDER BY priority DESC, kqs_score DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [self._row_to_task(r) for r in rows]

    def _row_to_task(self, row: sqlite3.Row) -> KeywordTask:
        from content_tool.models import ContentType

        return KeywordTask(
            id=row["id"],
            keyword=row["keyword"],
            keyword_type=row["keyword_type"],
            monthly_volume=row["monthly_volume"],
            competition=row["competition"],
            kqs_score=row["kqs_score"],
            source_channel=row["source_channel"],
            parent_keyword=row["parent_keyword"] or "",
            intent=row["intent"],
            content_type=ContentType(row["content_type"]),
            priority=row["priority"],
            status=KeywordStatus(row["status"]),
            profile_id=row["profile_id"],
            content_id=row["content_id"],
            url=row["url"],
            gsc_impressions=row["gsc_impressions"],
            gsc_clicks=row["gsc_clicks"],
            retry_count=row["retry_count"] or 0,
            error_message=row["error_message"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    # --- Profiles ---

    def save_profile(self, profile: ContentProfile) -> ContentProfile:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO content_profiles
                (id, source_keyword, created_at, research_mode, confidence_score, data)
                VALUES (?,?,?,?,?,?)
                """,
                (
                    profile.id,
                    profile.source_keyword,
                    profile.created_at.isoformat(),
                    profile.research_mode,
                    profile.confidence_score,
                    _json_dumps(profile.model_dump()),
                ),
            )
        return profile

    def get_profile(self, profile_id: str) -> Optional[ContentProfile]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT data FROM content_profiles WHERE id=?", (profile_id,)
            ).fetchone()
        if not row:
            return None
        data = _json_loads(row["data"])
        return ContentProfile(**data)

    def get_profile_by_keyword(self, keyword: str) -> Optional[ContentProfile]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT data FROM content_profiles WHERE source_keyword=? ORDER BY created_at DESC LIMIT 1",
                (keyword,),
            ).fetchone()
        if not row:
            return None
        return ContentProfile(**_json_loads(row["data"]))

    # --- Contents ---

    def save_content(self, content: Content) -> Content:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO contents
                (id, profile_id, keyword, content_type, title, meta_description,
                 body, share_kit, critic_scores, critic_total, status, url,
                 chapter_number, work_id, created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    content.id,
                    content.profile_id,
                    content.keyword,
                    content.content_type.value,
                    content.title,
                    content.meta_description,
                    content.body,
                    _json_dumps(content.share_kit.model_dump()),
                    _json_dumps(content.critic_scores),
                    content.critic_total,
                    content.status,
                    content.url,
                    content.chapter_number,
                    content.work_id,
                    content.created_at.isoformat(),
                ),
            )
        return content

    def get_content(self, content_id: str) -> Optional[Content]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM contents WHERE id=?", (content_id,)
            ).fetchone()
        if not row:
            return None
        from content_tool.models import ContentType, ShareKit

        return Content(
            id=row["id"],
            profile_id=row["profile_id"],
            keyword=row["keyword"],
            content_type=ContentType(row["content_type"]),
            title=row["title"],
            meta_description=row["meta_description"] or "",
            body=row["body"] or "",
            share_kit=ShareKit(**_json_loads(row["share_kit"], {})),
            critic_scores=_json_loads(row["critic_scores"], {}),
            critic_total=row["critic_total"] or 0.0,
            status=row["status"],
            url=row["url"],
            chapter_number=row["chapter_number"] if "chapter_number" in row.keys() else None,
            work_id=row["work_id"] if "work_id" in row.keys() else None,
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def list_contents(self, limit: int = 50) -> list[Content]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id FROM contents ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [c for r in rows if (c := self.get_content(r["id"]))]

    # --- Story Universe ---

    def save_universe(self, universe) -> None:
        from content_tool.generator.universe_models import StoryUniverse

        data = universe.model_dump() if hasattr(universe, "model_dump") else universe
        u = StoryUniverse(**data) if isinstance(data, dict) else universe
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO story_universes
                (id, profile_id, source_keyword, created_at, data)
                VALUES (?,?,?,?,?)
                """,
                (
                    u.id, u.profile_id, u.source_keyword,
                    u.created_at.isoformat(), _json_dumps(u.model_dump()),
                ),
            )

    def get_universe(self, profile_id: str):
        from content_tool.generator.universe_models import StoryUniverse

        with self.connect() as conn:
            row = conn.execute(
                "SELECT data FROM story_universes WHERE profile_id=?", (profile_id,)
            ).fetchone()
        if not row:
            return None
        return StoryUniverse(**_json_loads(row["data"]))

    # --- Work bundles ---

    def save_work(self, work) -> None:
        from content_tool.models import WorkBundle
        w = work if isinstance(work, WorkBundle) else WorkBundle(**work)
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO work_bundles
                (id, profile_id, keyword, work_type, scope, title, total_chapters,
                 total_words, chapter_ids, output_path, status, created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    w.id, w.profile_id, w.keyword, w.work_type, w.scope, w.title,
                    w.total_chapters, w.total_words, _json_dumps(w.chapter_ids),
                    w.output_path, w.status, w.created_at.isoformat(),
                ),
            )

    def get_work(self, work_id: str):
        from content_tool.models import WorkBundle
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM work_bundles WHERE id=?", (work_id,)).fetchone()
        if not row:
            return None
        return WorkBundle(
            id=row["id"],
            profile_id=row["profile_id"],
            keyword=row["keyword"],
            work_type=row["work_type"],
            scope=row["scope"],
            title=row["title"],
            total_chapters=row["total_chapters"],
            total_words=row["total_words"] or 0,
            chapter_ids=_json_loads(row["chapter_ids"], []),
            output_path=row["output_path"],
            status=row["status"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    # --- Logs ---

    def save_log(self, log: GenerationLog) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO generation_logs
                (id, task_id, content_id, step, model, tokens, duration_ms, success, message, created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    log.id, log.task_id, log.content_id, log.step, log.model,
                    log.tokens, log.duration_ms, int(log.success), log.message,
                    log.created_at.isoformat(),
                ),
            )

    def dashboard_stats(self) -> dict[str, Any]:
        with self.connect() as conn:
            tasks = conn.execute(
                "SELECT status, COUNT(*) as c FROM keyword_tasks GROUP BY status"
            ).fetchall()
            contents = conn.execute("SELECT COUNT(*) as c FROM contents").fetchone()
            profiles = conn.execute("SELECT COUNT(*) as c FROM content_profiles").fetchone()
            published = conn.execute(
                "SELECT COUNT(*) as c FROM contents WHERE status='published'"
            ).fetchone()
        return {
            "tasks_by_status": {r["status"]: r["c"] for r in tasks},
            "total_contents": contents["c"] if contents else 0,
            "total_profiles": profiles["c"] if profiles else 0,
            "published_contents": published["c"] if published else 0,
        }


db = Database()
