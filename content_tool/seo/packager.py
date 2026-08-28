"""SEO 包装模块"""

from __future__ import annotations

import re
from dataclasses import dataclass

import markdown

from content_tool.config import settings
from content_tool.models import Content


@dataclass
class SEOPackage:
    title: str
    meta_description: str
    slug: str
    html: str
    keyword_density: float
    schema_json: dict


class SEOPackager:
    SENSITIVE_WORDS = ["违禁", "赌博", "色情"]

    def package(self, content: Content) -> SEOPackage:
        body_html = markdown.markdown(
            content.body,
            extensions=["tables", "fenced_code"],
        )
        density = self._keyword_density(content.body, content.keyword)
        slug = self._slugify(content.title or content.keyword)

        disclaimer = ""
        if settings.ai_disclaimer:
            disclaimer = '<p class="ai-disclaimer"><em>本文由 AI 辅助创作，经人工审核后发布。</em></p>'

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{content.title}</title>
  <meta name="description" content="{content.meta_description}">
  <meta property="og:title" content="{content.title}">
  <meta property="og:description" content="{content.meta_description}">
  <meta property="og:type" content="article">
  <link rel="canonical" href="/article/{slug}">
  <script type="application/ld+json">{{
    "@context": "https://schema.org",
    "@type": "Article",
    "headline": "{content.title}",
    "description": "{content.meta_description}",
    "keywords": "{content.keyword}"
  }}</script>
</head>
<body>
  <article>
    <h1>{content.title}</h1>
    {body_html}
    {disclaimer}
  </article>
</body>
</html>"""

        schema = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": content.title,
            "description": content.meta_description,
            "keywords": content.keyword,
        }

        return SEOPackage(
            title=content.title,
            meta_description=content.meta_description,
            slug=slug,
            html=html,
            keyword_density=density,
            schema_json=schema,
        )

    def is_blocked(self, text: str) -> bool:
        return any(w in text for w in self.SENSITIVE_WORDS)

    def _keyword_density(self, text: str, keyword: str) -> float:
        if not keyword or not text:
            return 0.0
        count = text.count(keyword)
        return round(count / max(len(text) / len(keyword), 1) * 100, 2)

    def _slugify(self, text: str) -> str:
        slug = re.sub(r"[^\w\u4e00-\u9fff]+", "-", text.strip().lower())
        return slug.strip("-")[:80] or "content"
