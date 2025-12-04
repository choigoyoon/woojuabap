"""FastAPI 메인 애플리케이션 - 블로그 키워드 분석기 API"""

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime

from blog_analyzer.models.blog import Blog, BLOG_CONFIGS
from blog_analyzer.analyzers.keyword_analyzer import KeywordAnalyzer
from blog_analyzer.analyzers.serp_analyzer import SerpAnalyzer
from blog_analyzer.analyzers.content_analyzer import ContentAnalyzer
from blog_analyzer.analyzers.backlink_analyzer import BacklinkAnalyzer
from blog_analyzer.ai.seo_advisor import SEOAdvisor

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """FastAPI 앱 생성"""
    app = FastAPI(
        title="블로그 키워드 분석기 API",
        description="20개 블로그를 위한 SEO 키워드 분석 및 최적화 API",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS 설정 (대시보드 연결용)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 프로덕션에서는 특정 도메인으로 제한
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    return app


app = create_app()


# ========== Pydantic 모델 ==========

class BlogResponse(BaseModel):
    domain: str
    name: str
    category: str
    keywords: List[str]


class KeywordRequest(BaseModel):
    keyword: str = Field(..., description="분석할 키워드")
    blog_domain: str = Field(..., description="블로그 도메인")


class ContentAnalysisRequest(BaseModel):
    url: str = Field(..., description="분석할 URL")
    keyword: str = Field(..., description="타겟 키워드")
    blog_domain: Optional[str] = Field(None, description="블로그 도메인")


class TextAnalysisRequest(BaseModel):
    text: str = Field(..., description="분석할 텍스트")
    keyword: str = Field(..., description="타겟 키워드")


class AIRecommendationRequest(BaseModel):
    keyword: str = Field(..., description="키워드")
    blog_domain: str = Field(..., description="블로그 도메인")
    advice_type: str = Field(
        "content_strategy",
        description="조언 유형 (content_strategy, keyword, backlink, algorithm)"
    )


# ========== 블로그 관련 API ==========

@app.get("/", tags=["기본"])
async def root():
    """API 상태 확인"""
    return {
        "status": "running",
        "service": "블로그 키워드 분석기",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/blogs", response_model=List[BlogResponse], tags=["블로그"])
async def get_all_blogs():
    """모든 블로그 목록 조회 (20개)"""
    blogs = []
    for domain, config in BLOG_CONFIGS.items():
        blogs.append(
            BlogResponse(
                domain=domain,
                name=config["name"],
                category=config["category"],
                keywords=config["keywords"],
            )
        )
    return blogs


@app.get("/blogs/{domain}", response_model=BlogResponse, tags=["블로그"])
async def get_blog(domain: str):
    """특정 블로그 정보 조회"""
    config = BLOG_CONFIGS.get(domain)
    if not config:
        raise HTTPException(status_code=404, detail=f"블로그를 찾을 수 없습니다: {domain}")

    return BlogResponse(
        domain=domain,
        name=config["name"],
        category=config["category"],
        keywords=config["keywords"],
    )


@app.get("/blogs/category/{category}", tags=["블로그"])
async def get_blogs_by_category(category: str):
    """카테고리별 블로그 조회"""
    blogs = []
    for domain, config in BLOG_CONFIGS.items():
        if config["category"].lower() == category.lower():
            blogs.append({
                "domain": domain,
                "name": config["name"],
                "category": config["category"],
                "keywords": config["keywords"],
            })
    return {"category": category, "blogs": blogs, "count": len(blogs)}


# ========== 키워드 분석 API ==========

@app.post("/analyze/keyword", tags=["키워드 분석"])
async def analyze_keyword(request: KeywordRequest):
    """
    키워드 종합 분석

    - 검색량 추정
    - 경쟁도 분석
    - 연관 키워드
    - 롱테일 키워드
    - SEO 점수
    """
    try:
        async with KeywordAnalyzer() as analyzer:
            result = await analyzer.analyze_keyword(
                request.keyword, request.blog_domain
            )
            return result.to_dict()
    except Exception as e:
        logger.error(f"키워드 분석 실패: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analyze/keyword/{keyword}", tags=["키워드 분석"])
async def analyze_keyword_simple(
    keyword: str,
    blog_domain: str = Query(..., description="블로그 도메인"),
):
    """키워드 분석 (GET 방식)"""
    try:
        async with KeywordAnalyzer() as analyzer:
            result = await analyzer.analyze_keyword(keyword, blog_domain)
            return result.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/keywords/suggestions/{blog_domain}", tags=["키워드 분석"])
async def get_keyword_suggestions(blog_domain: str):
    """블로그별 키워드 추천"""
    if blog_domain not in BLOG_CONFIGS:
        raise HTTPException(status_code=404, detail="블로그를 찾을 수 없습니다")

    try:
        async with KeywordAnalyzer() as analyzer:
            suggestions = await analyzer.get_keyword_suggestions_for_blog(blog_domain)
            return {
                "blog_domain": blog_domain,
                "suggestions": [s.to_dict() for s in suggestions],
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== SERP 분석 API ==========

@app.get("/analyze/serp/{keyword}", tags=["SERP 분석"])
async def analyze_serp(
    keyword: str,
    search_engine: str = Query("naver", description="검색 엔진 (naver/google)"),
):
    """
    SERP (검색 결과 페이지) 분석

    상위 노출 글들의 패턴을 분석합니다.
    """
    try:
        async with SerpAnalyzer() as analyzer:
            results = await analyzer.analyze_serp(keyword, search_engine)
            return {
                "keyword": keyword,
                "search_engine": search_engine,
                "results_count": len(results),
                "results": [
                    {
                        "rank": r.rank,
                        "title": r.title,
                        "url": r.url,
                        "description": r.description,
                        "title_has_keyword": r.title_has_keyword,
                    }
                    for r in results
                ],
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analyze/serp-pattern/{keyword}", tags=["SERP 분석"])
async def analyze_serp_pattern(
    keyword: str,
    search_engine: str = Query("naver", description="검색 엔진"),
):
    """
    SERP 패턴 분석

    상위 노출 글들의 공통 특성을 파악합니다.
    """
    try:
        async with SerpAnalyzer() as analyzer:
            pattern = await analyzer.analyze_serp_pattern(keyword, search_engine)
            return {
                "keyword": pattern.keyword,
                "search_engine": pattern.search_engine,
                "avg_title_length": pattern.avg_title_length,
                "title_patterns": pattern.title_patterns,
                "common_words": pattern.common_title_words,
                "content_types": pattern.content_types,
                "insights": pattern.insights,
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/strategy/exposure/{keyword}", tags=["SERP 분석"])
async def get_exposure_strategy(
    keyword: str,
    blog_domain: str = Query(..., description="블로그 도메인"),
):
    """
    노출 전략 가이드

    네이버/구글 상위 노출을 위한 전략을 제공합니다.
    """
    try:
        async with SerpAnalyzer() as analyzer:
            strategy = await analyzer.get_exposure_strategy(keyword, blog_domain)
            return strategy
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== 콘텐츠 분석 API ==========

@app.post("/analyze/content", tags=["콘텐츠 분석"])
async def analyze_content(request: ContentAnalysisRequest):
    """
    콘텐츠 SEO 분석

    URL의 콘텐츠를 분석하고 SEO 점수를 계산합니다.
    """
    try:
        async with ContentAnalyzer() as analyzer:
            result = await analyzer.analyze_content(
                request.url, request.keyword, request.blog_domain or ""
            )
            return result.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze/text", tags=["콘텐츠 분석"])
async def analyze_text(request: TextAnalysisRequest):
    """
    텍스트 직접 분석

    URL 없이 텍스트를 직접 분석합니다.
    """
    try:
        analyzer = ContentAnalyzer()
        result = analyzer.analyze_text(request.text, request.keyword)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/guide/writing/{keyword}", tags=["콘텐츠 분석"])
async def get_writing_guide(
    keyword: str,
    blog_domain: str = Query(..., description="블로그 도메인"),
):
    """
    글쓰기 가이드

    키워드에 맞는 글쓰기 가이드를 제공합니다.
    """
    try:
        analyzer = ContentAnalyzer()
        guide = analyzer.generate_writing_guide(keyword, blog_domain)
        return guide.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== 백링크 분석 API ==========

@app.get("/strategy/backlink/{keyword}", tags=["백링크 분석"])
async def get_backlink_strategy(
    keyword: str,
    blog_domain: str = Query(..., description="블로그 도메인"),
):
    """
    백링크 전략

    20개 블로그 네트워크를 활용한 백링크 전략을 제공합니다.
    """
    try:
        analyzer = BacklinkAnalyzer()
        strategy = analyzer.generate_backlink_strategy(keyword, blog_domain)
        return {
            "keyword": keyword,
            "blog_domain": blog_domain,
            "internal_link_suggestions": strategy.internal_link_suggestions,
            "external_link_suggestions": strategy.external_link_suggestions,
            "anchor_text_recommendations": strategy.anchor_text_recommendations,
            "link_building_tips": strategy.link_building_tips,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/network/link-map", tags=["백링크 분석"])
async def get_cross_blog_link_map():
    """
    크로스 블로그 링크 맵

    20개 블로그 간 연결 관계를 보여줍니다.
    """
    try:
        analyzer = BacklinkAnalyzer()
        link_map = analyzer.get_cross_blog_link_map()
        return {
            "total_blogs": len(link_map),
            "link_map": link_map,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== AI SEO 어드바이저 API ==========

@app.post("/ai/recommend", tags=["AI SEO 어드바이저"])
async def get_ai_recommendation(request: AIRecommendationRequest):
    """
    AI SEO 추천

    GPT를 활용한 SEO 전략 추천을 제공합니다.
    """
    try:
        advisor = SEOAdvisor()

        if request.advice_type == "keyword":
            result = await advisor.get_keyword_recommendations(
                request.blog_domain, request.keyword
            )
        elif request.advice_type == "backlink":
            result = await advisor.get_backlink_strategy(
                request.keyword, request.blog_domain
            )
        elif request.advice_type == "algorithm":
            result = await advisor.analyze_exposure_algorithm(request.keyword)
        else:  # content_strategy
            result = await advisor.get_content_strategy(
                request.keyword, request.blog_domain
            )

        return {
            "keyword": request.keyword,
            "blog_domain": request.blog_domain,
            "advice_type": request.advice_type,
            "recommendations": result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/ai/content-ideas/{blog_domain}", tags=["AI SEO 어드바이저"])
async def get_content_ideas(
    blog_domain: str,
    count: int = Query(10, description="생성할 아이디어 수"),
):
    """
    AI 콘텐츠 아이디어 생성

    블로그에 맞는 콘텐츠 아이디어를 AI가 생성합니다.
    """
    if blog_domain not in BLOG_CONFIGS:
        raise HTTPException(status_code=404, detail="블로그를 찾을 수 없습니다")

    try:
        advisor = SEOAdvisor()
        result = await advisor.generate_content_ideas(blog_domain, count)
        return {
            "blog_domain": blog_domain,
            "ideas": result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ai/improve-content", tags=["AI SEO 어드바이저"])
async def improve_content(
    content: str = Query(..., description="분석할 콘텐츠"),
    keyword: str = Query(..., description="타겟 키워드"),
    title: str = Query("", description="현재 제목"),
):
    """
    AI 콘텐츠 개선 제안

    기존 콘텐츠를 분석하고 개선점을 제안합니다.
    """
    try:
        advisor = SEOAdvisor()
        result = await advisor.analyze_and_improve_content(content, keyword, title)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== 종합 분석 API ==========

@app.get("/analyze/full/{keyword}", tags=["종합 분석"])
async def full_analysis(
    keyword: str,
    blog_domain: str = Query(..., description="블로그 도메인"),
):
    """
    종합 분석

    키워드에 대한 전체 분석을 한 번에 수행합니다.
    - 키워드 분석
    - SERP 분석
    - 노출 전략
    - 백링크 전략
    - 글쓰기 가이드
    """
    if blog_domain not in BLOG_CONFIGS:
        raise HTTPException(status_code=404, detail="블로그를 찾을 수 없습니다")

    results = {}

    try:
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
                "common_words": serp_pattern.common_title_words,
            }

            exposure = await serp_analyzer.get_exposure_strategy(keyword, blog_domain)
            results["exposure_strategy"] = exposure

        # 백링크 전략
        bl_analyzer = BacklinkAnalyzer()
        backlink = bl_analyzer.generate_backlink_strategy(keyword, blog_domain)
        results["backlink_strategy"] = {
            "internal": backlink.internal_link_suggestions,
            "external": backlink.external_link_suggestions,
            "tips": backlink.link_building_tips[:5],
        }

        # 글쓰기 가이드
        content_analyzer = ContentAnalyzer()
        guide = content_analyzer.generate_writing_guide(keyword, blog_domain)
        results["writing_guide"] = guide.to_dict()

        return {
            "keyword": keyword,
            "blog_domain": blog_domain,
            "blog_name": BLOG_CONFIGS[blog_domain]["name"],
            "analyzed_at": datetime.now().isoformat(),
            "results": results,
        }

    except Exception as e:
        logger.error(f"종합 분석 실패: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ========== 똑똑한 판단기 API (핵심!) ==========

@app.get("/judge/recommend/{site_id}", tags=["판단기"])
async def judge_content_recommendation(
    site_id: int,
    db_path: str = Query(..., description="EMPIRE DB 파일 경로"),
):
    """
    🧠 똑똑한 판단기 - 이 블로그에 뭘 쓸지 결정

    DB 분석 + SERP 분석 → "이 글 써라" 추천
    로컬 LLM에 전달할 형식으로 출력합니다.
    """
    try:
        from blog_analyzer.judge import ContentJudge

        judge = ContentJudge(db_path=db_path)
        recommendation = await judge.judge(site_id=site_id)

        return {
            "status": "success",
            "recommendation": recommendation.to_dict(),
            "llm_prompt": recommendation.to_llm_prompt(),
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"DB 파일을 찾을 수 없습니다: {str(e)}")
    except Exception as e:
        logger.error(f"판단기 실행 실패: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/judge/recommend-all", tags=["판단기"])
async def judge_all_blogs(
    db_path: str = Query(..., description="EMPIRE DB 파일 경로"),
):
    """
    🧠 모든 블로그 판단 - 20개 블로그 전체 추천

    각 블로그별로 뭘 쓸지 한 번에 결정합니다.
    """
    try:
        from blog_analyzer.judge import ContentJudge

        judge = ContentJudge(db_path=db_path)
        recommendations = await judge.judge_all_blogs()

        return {
            "status": "success",
            "total_blogs": len(recommendations),
            "recommendations": [
                {
                    "blog": rec.blog_domain,
                    "keyword": rec.keyword,
                    "title": rec.title,
                    "priority_score": rec.priority_score,
                }
                for rec in recommendations
            ],
            "details": [rec.to_dict() for rec in recommendations],
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"DB 파일을 찾을 수 없습니다: {str(e)}")
    except Exception as e:
        logger.error(f"전체 판단 실패: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/judge/db-stats/{site_id}", tags=["판단기"])
async def get_db_stats(
    site_id: int,
    db_path: str = Query(..., description="EMPIRE DB 파일 경로"),
):
    """
    📊 DB 분석 - 블로그 현황 확인

    해당 블로그의 현재 상태를 분석합니다.
    - 기존 글 수
    - 사용한 키워드
    - 빠진 키워드
    - 콘텐츠 갭
    """
    try:
        from blog_analyzer.judge import DBAnalyzer

        with DBAnalyzer(db_path) as analyzer:
            data = analyzer.analyze_blog_for_content(site_id)

        return {
            "status": "success",
            "analysis": data,
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"DB 파일을 찾을 수 없습니다: {str(e)}")
    except Exception as e:
        logger.error(f"DB 분석 실패: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/judge/llm-prompt/{site_id}", tags=["판단기"])
async def get_llm_prompt(
    site_id: int,
    db_path: str = Query(..., description="EMPIRE DB 파일 경로"),
):
    """
    🤖 로컬 LLM용 프롬프트 생성

    판단 결과를 로컬 LLM에 바로 전달할 수 있는
    프롬프트 형식으로 출력합니다.
    """
    try:
        from blog_analyzer.judge import ContentJudge

        judge = ContentJudge(db_path=db_path)
        recommendation = await judge.judge(site_id=site_id)

        return {
            "status": "success",
            "blog": recommendation.blog_domain,
            "keyword": recommendation.keyword,
            "prompt": recommendation.to_llm_prompt(),
            "image_prompts": recommendation.image_prompts,
        }
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"DB 파일을 찾을 수 없습니다: {str(e)}")
    except Exception as e:
        logger.error(f"프롬프트 생성 실패: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 앱 실행 (개발용)
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
