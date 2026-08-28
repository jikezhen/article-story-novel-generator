"""发布管道"""

from __future__ import annotations

import json
from pathlib import Path

from content_tool.config import settings
from content_tool.db import db
from content_tool.models import Content, KeywordStatus, KeywordTask
from content_tool.seo.packager import SEOPackager


class Publisher:
    def __init__(self):
        self.seo = SEOPackager()
        self.output_dir = settings.output_path
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def publish(self, content: Content, task: KeywordTask | None = None) -> str:
        if self.seo.is_blocked(content.body):
            content.status = "blocked"
            db.save_content(content)
            if task:
                task.status = KeywordStatus.BLOCKED
                db.save_keyword_task(task)
            raise ValueError("内容命中敏感词，已阻止发布")

        pkg = self.seo.package(content)
        slug = pkg.slug

        html_path = self.output_dir / f"{slug}.html"
        json_path = self.output_dir / f"{slug}.json"

        html_path.write_text(pkg.html, encoding="utf-8")

        payload = {
            "id": content.id,
            "title": content.title,
            "slug": slug,
            "keyword": content.keyword,
            "content_type": content.content_type.value,
            "meta_description": content.meta_description,
            "body": content.body,
            "share_kit": content.share_kit.model_dump(),
            "critic_total": content.critic_total,
            "url": f"/article/{slug}",
        }
        json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

        url = f"/article/{slug}"
        content.url = url
        content.status = "published"
        db.save_content(content)

        if task:
            task.url = url
            task.content_id = content.id
            task.status = KeywordStatus.PUBLISHED
            db.save_keyword_task(task)

        self._update_sitemap(slug, content.title)
        return url

    def _update_sitemap(self, slug: str, title: str) -> None:
        sitemap_path = self.output_dir / "sitemap.json"
        entries = []
        if sitemap_path.exists():
            entries = json.loads(sitemap_path.read_text(encoding="utf-8"))
        url = f"/article/{slug}"
        if not any(e.get("url") == url for e in entries):
            entries.append({"url": url, "title": title})
        sitemap_path.write_text(
            json.dumps(entries, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
