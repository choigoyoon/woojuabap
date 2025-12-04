"""AI SEO 어드바이저 - GPT 기반 SEO 분석 및 추천"""

import os
import json
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import openai
from openai import AsyncOpenAI

from blog_analyzer.models.blog import Blog, BLOG_CONFIGS
from blog_analyzer.models.keyword import KeywordAnalysis
from blog_analyzer.models.content import ContentAnalysis, WritingGuide

logger = logging.getLogger(__name__)


@dataclass
class SEORecommendation:
    """SEO 추천 결과"""
    keyword: str
    blog_domain: str

    # AI 분석 결과
    title_suggestions: List[str]
    content_outline: List[Dict[str, str]]
    keyword_recommendations: List[str]
    writing_tips: List[str]
    seo_score_prediction: float
    exposure_strategy: str

    # 경쟁 분석
    competitor_analysis: str
    differentiation_tips: List[str]


class SEOAdvisor:
    """AI 기반 SEO 어드바이저"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.client = AsyncOpenAI(api_key=self.api_key) if self.api_key else None
        self.model = "gpt-4o-mini"  # 비용 효율적인 모델

    async def get_keyword_recommendations(
        self,
        blog_domain: str,
        topic: str = "",
    ) -> Dict[str, Any]:
        """
        블로그에 맞는 키워드 추천

        Args:
            blog_domain: 블로그 도메인
            topic: 특정 주제 (선택)

        Returns:
            Dict: 키워드 추천 결과
        """
        blog_config = BLOG_CONFIGS.get(blog_domain, {})
        blog_name = blog_config.get("name", blog_domain)
        blog_category = blog_config.get("category", "")
        blog_keywords = blog_config.get("keywords", [])

        prompt = f"""당신은 SEO 전문가입니다. 다음 블로그에 적합한 키워드를 추천해주세요.

블로그 정보:
- 도메인: {blog_domain}
- 이름: {blog_name}
- 카테고리: {blog_category}
- 기존 키워드: {', '.join(blog_keywords)}
{f'- 특정 주제: {topic}' if topic else ''}

다음 형식으로 JSON 응답해주세요:
{{
    "main_keywords": ["키워드1", "키워드2", ...],  // 메인 타겟 키워드 5개
    "long_tail_keywords": ["롱테일1", "롱테일2", ...],  // 롱테일 키워드 10개
    "trending_keywords": ["트렌드1", ...],  // 현재 트렌드 키워드 5개
    "low_competition_keywords": ["경쟁낮음1", ...],  // 경쟁 낮은 블루오션 키워드 5개
    "seasonal_keywords": ["시즌1", ...],  // 시즌/계절 키워드 3개
    "analysis": "키워드 전략 분석 및 조언"
}}"""

        return await self._get_ai_response(prompt)

    async def get_content_strategy(
        self,
        keyword: str,
        blog_domain: str,
        competitor_titles: List[str] = None,
    ) -> Dict[str, Any]:
        """
        콘텐츠 전략 생성

        Args:
            keyword: 타겟 키워드
            blog_domain: 블로그 도메인
            competitor_titles: 경쟁 글 제목들

        Returns:
            Dict: 콘텐츠 전략
        """
        blog_config = BLOG_CONFIGS.get(blog_domain, {})

        prompt = f"""당신은 블로그 SEO 전문가입니다. 다음 키워드로 상위 노출될 수 있는 콘텐츠 전략을 제안해주세요.

키워드: {keyword}
블로그: {blog_domain} ({blog_config.get('name', '')})
카테고리: {blog_config.get('category', '')}
{f'경쟁 글 제목들: {chr(10).join(competitor_titles[:5])}' if competitor_titles else ''}

다음 형식으로 JSON 응답해주세요:
{{
    "title_suggestions": [
        "클릭률 높은 제목 1",
        "클릭률 높은 제목 2",
        "클릭률 높은 제목 3"
    ],
    "content_outline": [
        {{"heading": "H2 제목", "points": ["포함할 내용1", "포함할 내용2"]}},
        ...
    ],
    "word_count_recommendation": 2500,
    "image_recommendations": ["이미지 제안1", "이미지 제안2"],
    "internal_link_suggestions": ["관련 주제1", "관련 주제2"],
    "meta_description": "150자 내외 메타 설명",
    "focus_keywords": ["핵심키워드1", "핵심키워드2"],
    "differentiation_strategy": "경쟁 글과 차별화 전략"
}}"""

        return await self._get_ai_response(prompt)

    async def analyze_and_improve_content(
        self,
        content: str,
        keyword: str,
        current_title: str = "",
    ) -> Dict[str, Any]:
        """
        기존 콘텐츠 분석 및 개선 제안

        Args:
            content: 분석할 콘텐츠
            keyword: 타겟 키워드
            current_title: 현재 제목

        Returns:
            Dict: 개선 제안
        """
        # 콘텐츠가 너무 길면 요약
        max_content_length = 3000
        if len(content) > max_content_length:
            content = content[:max_content_length] + "... (이하 생략)"

        prompt = f"""당신은 SEO 콘텐츠 전문가입니다. 다음 블로그 글을 분석하고 개선점을 제안해주세요.

타겟 키워드: {keyword}
현재 제목: {current_title}

콘텐츠:
{content}

다음 형식으로 JSON 응답해주세요:
{{
    "seo_score": 75,  // 현재 SEO 점수 (0-100)
    "strengths": ["강점1", "강점2"],
    "weaknesses": ["약점1", "약점2"],
    "title_improvement": "개선된 제목 제안",
    "keyword_usage": {{
        "current_density": "현재 키워드 밀도",
        "recommendation": "키워드 사용 개선 제안"
    }},
    "structure_improvements": ["구조 개선1", "구조 개선2"],
    "content_additions": ["추가할 내용1", "추가할 내용2"],
    "readability_tips": ["가독성 개선1", "가독성 개선2"],
    "priority_actions": ["우선 조치1", "우선 조치2", "우선 조치3"]
}}"""

        return await self._get_ai_response(prompt)

    async def get_backlink_strategy(
        self,
        keyword: str,
        blog_domain: str,
        other_blogs: List[str] = None,
    ) -> Dict[str, Any]:
        """
        백링크 전략 생성

        Args:
            keyword: 타겟 키워드
            blog_domain: 소스 블로그 도메인
            other_blogs: 연결 가능한 다른 블로그들

        Returns:
            Dict: 백링크 전략
        """
        # 20개 블로그 정보 요약
        blog_network = []
        for domain, config in list(BLOG_CONFIGS.items())[:10]:
            blog_network.append(f"- {domain}: {config.get('category')} ({', '.join(config.get('keywords', [])[:3])})")

        prompt = f"""당신은 SEO 링크 빌딩 전문가입니다. 다음 블로그 네트워크를 활용한 백링크 전략을 제안해주세요.

타겟 블로그: {blog_domain}
타겟 키워드: {keyword}

보유 블로그 네트워크:
{chr(10).join(blog_network)}

다음 형식으로 JSON 응답해주세요:
{{
    "internal_linking_strategy": [
        {{"from_blog": "도메인1", "to_blog": "도메인2", "anchor_text": "앵커텍스트", "context": "어떤 글에서 링크할지"}}
    ],
    "hub_page_suggestion": "허브 페이지 전략",
    "anchor_text_variations": ["앵커1", "앵커2", "앵커3"],
    "link_building_schedule": "링크 빌딩 일정/순서",
    "avoid_patterns": ["피해야 할 패턴1", "피해야 할 패턴2"],
    "natural_link_tips": ["자연스러운 링크 팁1", "팁2"]
}}"""

        return await self._get_ai_response(prompt)

    async def generate_content_ideas(
        self,
        blog_domain: str,
        count: int = 10,
    ) -> Dict[str, Any]:
        """
        콘텐츠 아이디어 생성

        Args:
            blog_domain: 블로그 도메인
            count: 생성할 아이디어 수

        Returns:
            Dict: 콘텐츠 아이디어
        """
        blog_config = BLOG_CONFIGS.get(blog_domain, {})

        prompt = f"""당신은 블로그 콘텐츠 전략가입니다. 다음 블로그에 적합한 콘텐츠 아이디어를 {count}개 제안해주세요.

블로그: {blog_domain}
이름: {blog_config.get('name', '')}
카테고리: {blog_config.get('category', '')}
관련 키워드: {', '.join(blog_config.get('keywords', []))}

다음 형식으로 JSON 응답해주세요:
{{
    "content_ideas": [
        {{
            "title": "글 제목",
            "keyword": "타겟 키워드",
            "type": "리스트형/가이드형/리뷰형/비교형",
            "difficulty": "쉬움/보통/어려움",
            "estimated_traffic": "예상 트래픽 (높음/중간/낮음)",
            "brief": "간단한 내용 설명"
        }}
    ],
    "content_calendar": "콘텐츠 발행 전략 (주간/월간)",
    "pillar_content_suggestion": "핵심 기둥 콘텐츠 제안"
}}"""

        return await self._get_ai_response(prompt)

    async def analyze_exposure_algorithm(
        self,
        keyword: str,
        serp_data: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """
        노출 알고리즘 분석 및 전략

        Args:
            keyword: 분석할 키워드
            serp_data: SERP 분석 데이터

        Returns:
            Dict: 노출 알고리즘 분석 결과
        """
        prompt = f"""당신은 검색엔진 알고리즘 전문가입니다. '{keyword}' 키워드의 노출 전략을 분석해주세요.

{f'SERP 데이터: {json.dumps(serp_data, ensure_ascii=False)}' if serp_data else ''}

다음 형식으로 JSON 응답해주세요:
{{
    "naver_algorithm_factors": [
        {{"factor": "요소명", "importance": "높음/중간/낮음", "optimization_tip": "최적화 팁"}}
    ],
    "google_algorithm_factors": [
        {{"factor": "요소명", "importance": "높음/중간/낮음", "optimization_tip": "최적화 팁"}}
    ],
    "ranking_signals": {{
        "on_page": ["온페이지 시그널1", "시그널2"],
        "off_page": ["오프페이지 시그널1", "시그널2"],
        "technical": ["기술적 시그널1", "시그널2"]
    }},
    "quick_wins": ["빠르게 적용 가능한 전략1", "전략2"],
    "long_term_strategy": "장기 SEO 전략",
    "common_mistakes": ["흔한 실수1", "실수2"],
    "2024_trends": ["2024년 SEO 트렌드1", "트렌드2"]
}}"""

        return await self._get_ai_response(prompt)

    async def _get_ai_response(self, prompt: str) -> Dict[str, Any]:
        """AI 응답 받기"""
        if not self.client:
            # API 키가 없으면 기본 응답 반환
            return self._get_default_response()

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "당신은 한국 블로그 SEO 전문가입니다. 네이버와 구글 검색 최적화에 능통합니다. 항상 JSON 형식으로 응답합니다."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content
            return json.loads(content)

        except Exception as e:
            logger.error(f"AI 응답 실패: {e}")
            return {"error": str(e), "fallback": self._get_default_response()}

    def _get_default_response(self) -> Dict[str, Any]:
        """기본 응답 (API 키 없을 때)"""
        return {
            "message": "OpenAI API 키가 설정되지 않았습니다.",
            "tip": "OPENAI_API_KEY 환경변수를 설정해주세요.",
            "default_recommendations": [
                "제목에 키워드 포함",
                "2,000자 이상 작성",
                "H2, H3 태그로 구조화",
                "이미지 5개 이상 포함",
                "내부 링크 3-5개 추가",
            ]
        }


# 편의 함수
async def get_seo_advice(
    keyword: str,
    blog_domain: str,
    advice_type: str = "content_strategy"
) -> Dict[str, Any]:
    """
    SEO 조언 받기 (간편 함수)

    Args:
        keyword: 타겟 키워드
        blog_domain: 블로그 도메인
        advice_type: 조언 유형 (content_strategy, keyword, backlink)

    Returns:
        Dict: SEO 조언
    """
    advisor = SEOAdvisor()

    if advice_type == "keyword":
        return await advisor.get_keyword_recommendations(blog_domain, keyword)
    elif advice_type == "backlink":
        return await advisor.get_backlink_strategy(keyword, blog_domain)
    elif advice_type == "algorithm":
        return await advisor.analyze_exposure_algorithm(keyword)
    else:
        return await advisor.get_content_strategy(keyword, blog_domain)
