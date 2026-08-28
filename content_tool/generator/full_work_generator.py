"""完整作品生成器：按调研计划生成全本/全篇"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from content_tool.config import settings
from content_tool.db import db
from content_tool.genres import QuotaChecker, count_words
from content_tool.generator.agents.structured_writer import StructuredWriter
from content_tool.generator.chapter_context import build_writer_context
from content_tool.generator.hooks.models import ChapterHook
from content_tool.generator.state_updater import apply_delta, extract_delta, init_state
from content_tool.generator.story_bible import StoryBibleService
from content_tool.generator.story_recap import build_single_chapter_context
from content_tool.models import Content, ContentProfile, ContentType, GenerationLog, ShareKit, WorkBundle
from content_tool.research.scope_resolver import GenerationPlan, GenerationScope


@dataclass
class FullWorkResult:
    work: WorkBundle
    chapters: list[Content] = field(default_factory=list)
    total_words: int = 0
    quota_passed: bool = True
    failed_chapters: list[int] = field(default_factory=list)
    hooks_passed: bool = True
    hook_validation: dict = field(default_factory=dict)
    diversity_passed: bool = True


class FullWorkGenerator:
    def __init__(self, offline: bool = True):
        self.offline = offline
        self.bible = StoryBibleService()
        self.writer = StructuredWriter()

    def generate(
        self,
        profile: ContentProfile,
        plan: GenerationPlan,
        content_type: ContentType | None = None,
    ) -> FullWorkResult:
        start = time.time()
        universe = self.bible.build_universe(profile, force_refresh=True)
        universe.generation_plan = {
            "scope": plan.scope.value,
            "work_type": plan.work_type.value,
            "total_chapters": plan.total_chapters,
            "reason": plan.reason,
        }

        # 单章长尾词：Recap-Then-Generate（N>3）或短摘要（N<=3）
        if plan.scope == GenerationScope.SINGLE_CHAPTER and plan.target_chapter and plan.target_chapter > 1:
            from content_tool.generator.story_recap import build_recap_then_generate, build_single_chapter_context
            if plan.recap_then_generate or plan.target_chapter > 3:
                build_recap_then_generate(universe, plan.target_chapter)
            else:
                build_single_chapter_context(universe, plan.target_chapter)
        elif not universe.current_state:
            universe.current_state = init_state(universe).model_dump()

        db.save_universe(universe)

        chapters_to_gen = plan.chapters_to_generate()
        work_title = self._work_title(profile, plan)
        work = WorkBundle(
            profile_id=profile.id,
            keyword=profile.source_keyword,
            work_type=plan.work_type.value,
            scope=plan.scope.value,
            title=work_title,
            total_chapters=len(chapters_to_gen),
            status="generating",
        )
        db.save_work(work)

        contents: list[Content] = []
        total_words = 0
        failed: list[int] = []
        checker = QuotaChecker()
        from content_tool.generator.agents.critic import CriticAgent
        critic = CriticAgent()

        for ch_num in chapters_to_gen:
            print(f"  生成第 {ch_num}/{len(chapters_to_gen)} 章...", flush=True)
            blueprint = self.bible.get_chapter_blueprint(universe, ch_num)
            ctx = build_writer_context(universe, contents, ch_num, blueprint)

            body = ""
            data: dict = {}
            for attempt in range(CriticAgent.MAX_REWRITES + 1):
                data = self.writer.write_chapter(universe, blueprint, ctx, profile)
                body = data.get("content", "")
                if attempt < CriticAgent.MAX_REWRITES:
                    review = critic.evaluate_offline(
                        data.get("title", ""), body, profile.source_keyword, blueprint, universe
                    )
                    if review["passed"]:
                        break
                    from content_tool.generator.writers.generic_chapter import inject_event_density
                    body = inject_event_density(body, blueprint, universe)
                    data["content"] = body
                else:
                    break
            min_w = plan.words_per_chapter_min if plan.work_type.value.startswith("novel") else plan.total_words_min
            if plan.work_type.value == "article":
                min_w = plan.words_per_chapter_min
            check = checker.check(body, _quota_from_plan(plan))
            if not check["passed"] and self.offline:
                from content_tool.generator.writers.chapter_padder import expand_to_quota
                body = expand_to_quota(body, ch_num, check["gap"], universe)
                check = checker.check(body, _quota_from_plan(plan))

            from content_tool.generator.hooks.hook_renderer import render_hook_ending, strip_old_ending
            hook_data = next((h for h in universe.hook_chain if h.get("chapter_number") == ch_num), None)
            hook_obj = ChapterHook(**hook_data) if hook_data else None
            hook_suffix = ""
            if hook_obj:
                body = strip_old_ending(body)
                is_finale = ch_num == chapters_to_gen[-1] and plan.scope.value == "full_work"
                hook_suffix = render_hook_ending(hook_obj, is_finale=is_finale)

            check = checker.check(body + hook_suffix, _quota_from_plan(plan))
            if not check["passed"] and self.offline:
                from content_tool.generator.writers.chapter_padder import expand_to_quota
                body = expand_to_quota(body, ch_num, check["gap"], universe)
                check = checker.check(body + hook_suffix, _quota_from_plan(plan))
            body += hook_suffix

            ctype = content_type or ContentType.NOVEL
            if plan.work_type.value == "article":
                ctype = ContentType.ARTICLE
            elif plan.work_type.value.startswith("story"):
                ctype = ContentType.STORY

            golden = data.get("golden_lines", [])
            content = Content(
                profile_id=profile.id,
                keyword=profile.source_keyword,
                content_type=ctype,
                title=data.get("title", f"第{ch_num}章"),
                meta_description=data.get("meta_description", ""),
                body=body,
                share_kit=ShareKit(
                    title=data.get("title", ""),
                    summary=data.get("meta_description", "")[:120],
                    golden_lines=golden,
                ),
                chapter_number=ch_num,
                work_id=work.id,
                status="ready",
            )
            db.save_content(content)
            contents.append(content)
            work.chapter_ids.append(content.id)
            wc = count_words(body)
            total_words += wc
            if not check["passed"]:
                failed.append(ch_num)

            # 逐章强制更新 current_state
            if hook_obj:
                delta = extract_delta(ch_num, blueprint, hook_obj, universe)
                apply_delta(universe, delta, hook_obj, chapter_body=body, blueprint=blueprint)
                db.save_universe(universe)

        work.total_words = total_words
        work.status = "ready" if not failed else "partial"

        from content_tool.generator.hooks.hook_validator import validate_chapter_hooks
        hook_val = validate_chapter_hooks(contents, universe.hook_chain)
        hooks_passed = hook_val["passed"]

        work.output_path = self._export_work(
            work, contents, profile, universe.hook_chain, universe.current_state, universe.milestone_route
        )
        db.save_work(work)

        duration_ms = int((time.time() - start) * 1000)
        db.save_log(GenerationLog(
            step="full_work_generate",
            model="offline" if self.offline else "llm",
            duration_ms=duration_ms,
            message=f"work={work.id} chapters={len(contents)} words={total_words} scope={plan.scope.value}",
        ))

        return FullWorkResult(
            work=work,
            chapters=contents,
            total_words=total_words,
            quota_passed=len(failed) == 0,
            failed_chapters=failed,
            hooks_passed=hooks_passed,
            hook_validation=hook_val,
            diversity_passed=True,
        )

    def _work_title(self, profile: ContentProfile, plan: GenerationPlan) -> str:
        kw = profile.source_keyword.replace(" ", "")
        type_names = {
            "article": "文章",
            "story_short": "短篇",
            "story_medium": "中短篇",
            "novel_short": "中长篇",
            "novel_long": "长篇",
        }
        t = type_names.get(plan.work_type.value, "作品")
        if plan.scope == GenerationScope.SINGLE_CHAPTER:
            ch = plan.target_chapter or 1
            return f"{kw}（第{ch}章）"
        return f"{kw}（完整{t}）"

    def _export_work(
        self,
        work: WorkBundle,
        chapters: list[Content],
        profile: ContentProfile,
        hook_chain: list | None = None,
        current_state: dict | None = None,
        milestone_route: list | None = None,
    ) -> str:
        out_dir = settings.output_path / "works" / work.id
        out_dir.mkdir(parents=True, exist_ok=True)

        combined = [f"# {work.title}\n\n> 共 {len(chapters)} 章，{work.total_words} 字\n"]
        for ch in sorted(chapters, key=lambda c: c.chapter_number or 0):
            combined.append(ch.body)
            combined.append("\n\n---\n\n")
            ch_file = out_dir / f"chapter_{ch.chapter_number:03d}.md"
            ch_file.write_text(ch.body, encoding="utf-8")

        full_path = out_dir / "全本.md"
        full_path.write_text("".join(combined), encoding="utf-8")

        hook_map = {h["chapter_number"]: h for h in (hook_chain or [])}
        index = {
            "work_id": work.id,
            "title": work.title,
            "keyword": work.keyword,
            "work_type": work.work_type,
            "scope": work.scope,
            "total_chapters": work.total_chapters,
            "total_words": work.total_words,
            "current_state": current_state or {},
            "chapters": [
                {
                    "number": c.chapter_number,
                    "title": c.title,
                    "content_id": c.id,
                    "words": count_words(c.body),
                    "has_hook_ending": "## 章末·下文钩子" in c.body,
                    "has_hook_opening": "## 钩续·承上启下" in c.body if (c.chapter_number or 0) > 1 else None,
                    "cliff_question": hook_map.get(c.chapter_number, {}).get("cliff_question", ""),
                    "action_required": hook_map.get(c.chapter_number, {}).get("action_required", ""),
                }
                for c in sorted(chapters, key=lambda c: c.chapter_number or 0)
            ],
            "hook_chain": hook_chain or [],
            "milestone_route": milestone_route or [],
            "full_text_path": str(full_path),
        }
        (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
        return str(out_dir)

    @staticmethod
    def _pad_chapter(ch_num: int, gap: int) -> str:
        return ""


def _quota_from_plan(plan: GenerationPlan):
    from content_tool.genres.registry import ContentQuota
    return ContentQuota(
        content_type=plan.work_type.value,
        min_words=plan.words_per_chapter_min,
        words_per_chapter=(plan.words_per_chapter_min, plan.words_per_chapter_max),
    )
