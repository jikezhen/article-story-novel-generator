"""主流水线编排"""

from __future__ import annotations

from dataclasses import dataclass, field

from content_tool.config import settings
from content_tool.db import db
from content_tool.generator.manager import GenerationManager
from content_tool.keywords.queue import KeywordQueue
from content_tool.llm import LLMClient
from content_tool.models import ContentType, KeywordStatus
from content_tool.publisher.publisher import Publisher
from content_tool.research.profile_builder import ResearchEngine


@dataclass
class PipelineResult:
    tasks_processed: int = 0
    profiles_created: int = 0
    contents_created: int = 0
    published: int = 0
    errors: list[str] = field(default_factory=list)


class Pipeline:
    def __init__(self, use_llm: bool = True):
        self.use_llm = use_llm
        self.llm = LLMClient() if use_llm else None
        self.queue = KeywordQueue()
        self.research = ResearchEngine(self.llm)
        self._generator: GenerationManager | None = None
        self.publisher = Publisher()

    @property
    def generator(self) -> GenerationManager:
        if not self._generator:
            self._generator = GenerationManager(self.llm)
        return self._generator

    def run(
        self,
        seeds: list[str] | None = None,
        count: int = 10,
        content_type: ContentType | None = None,
        skip_publish: bool = False,
        dry_run: bool = False,
        expand: bool = True,
    ) -> PipelineResult:
        result = PipelineResult()

        if seeds:
            self.queue.mine(seeds, expand=expand)

        tasks = db.list_keyword_tasks(status=KeywordStatus.PENDING.value, limit=count)
        if not tasks and seeds:
            tasks = db.list_keyword_tasks(limit=count)

        for task in tasks[:count]:
            try:
                result.tasks_processed += 1
                task.status = KeywordStatus.RESEARCHING
                db.save_keyword_task(task)

                profile = db.get_profile_by_keyword(task.keyword)
                if not profile:
                    profile = self.research.run(task.keyword, use_llm=self.use_llm and not dry_run)
                    result.profiles_created += 1

                task.profile_id = profile.id
                db.save_keyword_task(task)

                if dry_run:
                    task.status = KeywordStatus.PENDING
                    db.save_keyword_task(task)
                    continue

                task.status = KeywordStatus.GENERATING
                db.save_keyword_task(task)

                ctype = content_type or task.content_type
                work_result = self.generator.generate_work(
                    profile,
                    content_type=ctype,
                    offline=not self.use_llm,
                    skip_critic=not self.use_llm,
                )
                result.contents_created += len(work_result.chapters)
                if work_result.chapters:
                    task.content_id = work_result.chapters[0].id

                if not skip_publish and work_result.chapters:
                    task.status = KeywordStatus.SEO
                    db.save_keyword_task(task)
                    url = self.publisher.publish(work_result.chapters[0], task)
                    result.published += 1
                else:
                    task.status = KeywordStatus.GENERATING
                    db.save_keyword_task(task)

            except Exception as e:
                task.retry_count += 1
                task.error_message = str(e)
                if task.retry_count >= 2:
                    task.status = KeywordStatus.FAILED
                else:
                    task.status = KeywordStatus.PENDING
                db.save_keyword_task(task)
                result.errors.append(f"{task.keyword}: {e}")

        return result
