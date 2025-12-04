"""AWS Lambda 핸들러 - 블로그 키워드 분석기"""

import json
import asyncio
import logging
from typing import Dict, Any

from blog_analyzer.models.blog import BLOG_CONFIGS
from blog_analyzer.analyzers.keyword_analyzer import KeywordAnalyzer
from blog_analyzer.analyzers.serp_analyzer import SerpAnalyzer
from blog_analyzer.analyzers.content_analyzer import ContentAnalyzer
from blog_analyzer.analyzers.backlink_analyzer import BacklinkAnalyzer

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event: Dict[str, Any], context) -> Dict[str, Any]:
    """
    Lambda 핸들러

    이벤트 형식:
    {
        "action": "analyze_keyword" | "analyze_serp" | "full_analysis" | "list_blogs",
        "keyword": "키워드",
        "blog_domain": "도메인",
        "search_engine": "naver" | "google"
    }
    """
    try:
        # API Gateway에서 호출된 경우
        if "body" in event:
            body = json.loads(event.get("body", "{}"))
        else:
            body = event

        action = body.get("action", "list_blogs")

        # 액션별 처리
        if action == "list_blogs":
            result = get_blogs()
        elif action == "analyze_keyword":
            result = asyncio.get_event_loop().run_until_complete(
                analyze_keyword(
                    body.get("keyword", ""),
                    body.get("blog_domain", ""),
                )
            )
        elif action == "analyze_serp":
            result = asyncio.get_event_loop().run_until_complete(
                analyze_serp(
                    body.get("keyword", ""),
                    body.get("search_engine", "naver"),
                )
            )
        elif action == "full_analysis":
            result = asyncio.get_event_loop().run_until_complete(
                full_analysis(
                    body.get("keyword", ""),
                    body.get("blog_domain", ""),
                )
            )
        elif action == "writing_guide":
            result = get_writing_guide(
                body.get("keyword", ""),
                body.get("blog_domain", ""),
            )
        elif action == "backlink_strategy":
            result = get_backlink_strategy(
                body.get("keyword", ""),
                body.get("blog_domain", ""),
            )
        else:
            result = {"error": f"Unknown action: {action}"}

        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps(result, ensure_ascii=False),
        }

    except Exception as e:
        logger.error(f"Lambda 처리 실패: {e}")
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
            },
            "body": json.dumps({"error": str(e)}, ensure_ascii=False),
        }


def get_blogs() -> Dict[str, Any]:
    """블로그 목록 반환"""
    blogs = []
    for domain, config in BLOG_CONFIGS.items():
        blogs.append({
            "domain": domain,
            "name": config["name"],
            "category": config["category"],
            "keywords": config["keywords"],
        })
    return {"blogs": blogs, "count": len(blogs)}


async def analyze_keyword(keyword: str, blog_domain: str) -> Dict[str, Any]:
    """키워드 분석"""
    if not keyword:
        return {"error": "keyword is required"}

    if blog_domain and blog_domain not in BLOG_CONFIGS:
        return {"error": f"Unknown blog domain: {blog_domain}"}

    async with KeywordAnalyzer() as analyzer:
        result = await analyzer.analyze_keyword(keyword, blog_domain or "")
        return result.to_dict()


async def analyze_serp(keyword: str, search_engine: str) -> Dict[str, Any]:
    """SERP 분석"""
    if not keyword:
        return {"error": "keyword is required"}

    async with SerpAnalyzer() as analyzer:
        results = await analyzer.analyze_serp(keyword, search_engine)
        pattern = await analyzer.analyze_serp_pattern(keyword, search_engine)

        return {
            "keyword": keyword,
            "search_engine": search_engine,
            "results": [
                {
                    "rank": r.rank,
                    "title": r.title,
                    "url": r.url,
                    "title_has_keyword": r.title_has_keyword,
                }
                for r in results
            ],
            "pattern": {
                "avg_title_length": pattern.avg_title_length,
                "title_patterns": pattern.title_patterns,
                "common_words": pattern.common_title_words,
                "insights": pattern.insights,
            },
        }


async def full_analysis(keyword: str, blog_domain: str) -> Dict[str, Any]:
    """종합 분석"""
    if not keyword:
        return {"error": "keyword is required"}

    if not blog_domain or blog_domain not in BLOG_CONFIGS:
        return {"error": "valid blog_domain is required"}

    results = {}

    # 키워드 분석
    async with KeywordAnalyzer() as kw_analyzer:
        kw_result = await kw_analyzer.analyze_keyword(keyword, blog_domain)
        results["keyword_analysis"] = kw_result.to_dict()

    # SERP 분석
    async with SerpAnalyzer() as serp_analyzer:
        serp_pattern = await serp_analyzer.analyze_serp_pattern(keyword, "naver")
        results["serp_pattern"] = {
            "insights": serp_pattern.insights,
            "title_patterns": serp_pattern.title_patterns,
        }

    # 글쓰기 가이드
    content_analyzer = ContentAnalyzer()
    guide = content_analyzer.generate_writing_guide(keyword, blog_domain)
    results["writing_guide"] = guide.to_dict()

    # 백링크 전략
    bl_analyzer = BacklinkAnalyzer()
    backlink = bl_analyzer.generate_backlink_strategy(keyword, blog_domain)
    results["backlink_strategy"] = {
        "internal": backlink.internal_link_suggestions,
        "tips": backlink.link_building_tips[:5],
    }

    return {
        "keyword": keyword,
        "blog_domain": blog_domain,
        "results": results,
    }


def get_writing_guide(keyword: str, blog_domain: str) -> Dict[str, Any]:
    """글쓰기 가이드"""
    if not keyword:
        return {"error": "keyword is required"}

    analyzer = ContentAnalyzer()
    guide = analyzer.generate_writing_guide(keyword, blog_domain or "")
    return guide.to_dict()


def get_backlink_strategy(keyword: str, blog_domain: str) -> Dict[str, Any]:
    """백링크 전략"""
    if not keyword:
        return {"error": "keyword is required"}

    analyzer = BacklinkAnalyzer()
    strategy = analyzer.generate_backlink_strategy(keyword, blog_domain or "")
    return {
        "keyword": keyword,
        "blog_domain": blog_domain,
        "internal_links": strategy.internal_link_suggestions,
        "external_links": strategy.external_link_suggestions,
        "anchor_texts": strategy.anchor_text_recommendations,
        "tips": strategy.link_building_tips,
    }
