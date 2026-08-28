#!/usr/bin/env python3
"""命令行入口"""

from __future__ import annotations

import argparse
import json
import sys

from content_tool.config import settings
from content_tool.db import db
from content_tool.generator.manager import GenerationManager
from content_tool.keywords.queue import KeywordQueue
from content_tool.llm import LLMClient
from content_tool.models import ContentType, KeywordStatus
from content_tool.pipeline import Pipeline
from content_tool.publisher.publisher import Publisher
from content_tool.research.profile_builder import ResearchEngine


def cmd_research(args: argparse.Namespace) -> None:
    engine = ResearchEngine(LLMClient() if not args.no_llm else None)
    profile = engine.run(args.keyword, use_llm=not args.no_llm)
    out = profile.model_dump()
    gp = out.get("generation_plan", {})
    print("=== 生成计划（调研判定）===")
    print(f"  范围: {gp.get('scope', '?')}  |  类型: {gp.get('work_type', '?')}")
    print(f"  章节: {gp.get('total_chapters', '?')}  |  每章: {gp.get('words_per_chapter_min')}-{gp.get('words_per_chapter_max')}字")
    print(f"  说明: {gp.get('reason', '')}")
    print(json.dumps(out, ensure_ascii=False, indent=2, default=str))


def cmd_mine(args: argparse.Namespace) -> None:
    queue = KeywordQueue()
    seeds = args.seed if isinstance(args.seed, list) else [args.seed]
    tasks = queue.mine(seeds, expand=args.expand)
    print(f"入队 {len(tasks)} 个关键词")
    for t in tasks[:20]:
        print(f"  [{t.kqs_score:.0f}] {t.keyword} ({t.content_type.value})")
    if len(tasks) > 20:
        print(f"  ... 还有 {len(tasks) - 20} 个")


def cmd_expand(args: argparse.Namespace) -> None:
    variants = KeywordQueue().expand_only(args.keyword)
    for v in variants:
        print(v)


def cmd_generate(args: argparse.Namespace) -> None:
    profile = db.get_profile(args.profile_id)
    if not profile:
        print(f"画像不存在: {args.profile_id}", file=sys.stderr)
        sys.exit(1)
    ctype = ContentType(args.type) if args.type else None
    llm = None if args.offline else LLMClient()
    mgr = GenerationManager(llm)
    explicit_scope = "single" if args.scope == "single" or args.chapter else None
    result = mgr.generate_work(
        profile,
        content_type=ctype,
        offline=args.offline,
        skip_critic=args.offline,
        explicit_scope=explicit_scope,
        explicit_chapter=args.chapter,
        max_chapters=args.max_chapters,
    )
    print(json.dumps({
        "work_id": result.work.id,
        "title": result.work.title,
        "scope": result.work.scope,
        "work_type": result.work.work_type,
        "total_chapters": result.work.total_chapters,
        "total_words": result.total_words,
        "quota_passed": result.quota_passed,
        "hooks_passed": result.hooks_passed,
        "hook_validation": result.hook_validation,
        "diversity_passed": result.diversity_passed,
        "failed_chapters": result.failed_chapters,
        "output_path": result.work.output_path,
        "generation_plan": profile.generation_plan,
        "first_chapter_id": result.chapters[0].id if result.chapters else None,
    }, ensure_ascii=False, indent=2))


def cmd_pipeline(args: argparse.Namespace) -> None:
    seeds = args.seed if args.seed else None
    ctype = ContentType(args.type) if args.type else None
    pipeline = Pipeline(use_llm=not args.dry_run)
    result = pipeline.run(
        seeds=seeds,
        count=args.count,
        content_type=ctype,
        skip_publish=args.skip_publish,
        dry_run=args.dry_run,
        expand=not args.no_expand,
    )
    print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))


def cmd_publish(args: argparse.Namespace) -> None:
    content = db.get_content(args.content_id)
    if not content:
        print(f"内容不存在: {args.content_id}", file=sys.stderr)
        sys.exit(1)
    task = None
    for t in db.list_keyword_tasks(limit=500):
        if t.content_id == content.id:
            task = t
            break
    url = Publisher().publish(content, task)
    print(f"已发布: {url}")


def cmd_queue(args: argparse.Namespace) -> None:
    tasks = db.list_keyword_tasks(status=args.status, limit=args.limit)
    for t in tasks:
        print(f"[{t.status.value}] {t.kqs_score:.0f} {t.keyword} → {t.url or '-'}")


def cmd_dashboard(_: argparse.Namespace) -> None:
    stats = db.dashboard_stats()
    print("=== 运营总览 ===")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="文章·故事·小说生成工具")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("research", help="关键词调研")
    p.add_argument("--keyword", "-k", required=True)
    p.add_argument("--no-llm", action="store_true", help="仅用模板，不调用 AI")
    p.set_defaults(func=cmd_research)

    p = sub.add_parser("mine", help="挖词入队")
    p.add_argument("--seed", "-s", required=True, nargs="+")
    p.add_argument("--expand", action="store_true", default=True)
    p.add_argument("--no-expand", action="store_true")
    p.set_defaults(func=cmd_mine)

    p = sub.add_parser("expand", help="长尾扩展")
    p.add_argument("--keyword", "-k", required=True)
    p.set_defaults(func=cmd_expand)

    p = sub.add_parser("generate", help="按画像生成")
    p.add_argument("--profile-id", required=True)
    p.add_argument("--type", choices=["article", "story", "novel", "chapter"])
    p.add_argument("--offline", action="store_true", help="离线模板生成，无需 API Key")
    p.add_argument("--scope", choices=["full", "single"], default="full",
                   help="full=完整作品（默认）, single=仅生成单章")
    p.add_argument("--chapter", type=int, default=None, help="仅生成指定章（隐含 scope=single）")
    p.add_argument("--max-chapters", type=int, default=None,
                   help="调试：限制最多生成章数（默认按调研计划全本）")
    p.set_defaults(func=cmd_generate)

    p = sub.add_parser("pipeline", help="全自动流水线")
    p.add_argument("--seed", "-s", nargs="*")
    p.add_argument("--count", "-c", type=int, default=10)
    p.add_argument("--type", choices=["article", "story", "novel", "chapter"])
    p.add_argument("--skip-publish", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--no-expand", action="store_true")
    p.set_defaults(func=cmd_pipeline)

    p = sub.add_parser("publish", help="发布内容")
    p.add_argument("--content-id", required=True)
    p.set_defaults(func=cmd_publish)

    p = sub.add_parser("queue", help="查看队列")
    p.add_argument("--status", default="pending")
    p.add_argument("--limit", type=int, default=50)
    p.set_defaults(func=cmd_queue)

    p = sub.add_parser("dashboard", help="运营总览")
    p.set_defaults(func=cmd_dashboard)

    args = parser.parse_args()
    if hasattr(args, "no_expand") and args.no_expand:
        args.expand = False
    args.func(args)


if __name__ == "__main__":
    main()
