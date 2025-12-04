"""백링크 분석기 - 링크 전략 및 최적화"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
import aiohttp
from bs4 import BeautifulSoup
import logging
from urllib.parse import urlparse

from blog_analyzer.models.content import BacklinkStrategy
from blog_analyzer.models.blog import BLOG_CONFIGS

logger = logging.getLogger(__name__)


@dataclass
class LinkOpportunity:
    """링크 기회"""
    source_blog: str
    target_blog: str
    anchor_text: str
    context: str  # 링크를 넣을 문맥
    relevance_score: float = 0.0


@dataclass
class InternalLinkMap:
    """내부 링크 맵"""
    blog_domain: str
    total_posts: int = 0
    linked_posts: int = 0
    orphan_posts: int = 0  # 링크가 없는 고립된 글
    link_suggestions: List[LinkOpportunity] = field(default_factory=list)


class BacklinkAnalyzer:
    """백링크 분석기"""

    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(headers=self.headers)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    def generate_backlink_strategy(
        self, keyword: str, blog_domain: str
    ) -> BacklinkStrategy:
        """
        백링크 전략 생성

        Args:
            keyword: 타겟 키워드
            blog_domain: 블로그 도메인

        Returns:
            BacklinkStrategy: 백링크 전략
        """
        strategy = BacklinkStrategy()

        # 블로그 설정 가져오기
        blog_config = BLOG_CONFIGS.get(blog_domain, {})
        blog_keywords = blog_config.get("keywords", [])

        # 1. 내부 링크 제안 (20개 블로그 간 연결)
        strategy.internal_link_suggestions = self._suggest_internal_links(
            keyword, blog_domain, blog_keywords
        )

        # 2. 외부 링크 제안
        strategy.external_link_suggestions = self._suggest_external_links(keyword)

        # 3. 앵커 텍스트 추천
        strategy.anchor_text_recommendations = self._suggest_anchor_texts(keyword)

        # 4. 링크 빌딩 팁
        strategy.link_building_tips = self._generate_link_building_tips(
            keyword, blog_domain
        )

        return strategy

    def _suggest_internal_links(
        self, keyword: str, blog_domain: str, blog_keywords: List[str]
    ) -> List[str]:
        """내부 링크 제안 (20개 블로그 네트워크 활용)"""
        suggestions = []

        # 연관 블로그 찾기
        related_blogs = self._find_related_blogs(blog_domain, keyword)

        for related_domain, relevance in related_blogs[:5]:
            related_config = BLOG_CONFIGS.get(related_domain, {})
            related_name = related_config.get("name", related_domain)
            related_keywords = related_config.get("keywords", [])

            if related_keywords:
                anchor = related_keywords[0]
                suggestions.append(
                    f"'{anchor}' 키워드로 {related_name}({related_domain}) 블로그로 링크"
                )

        # 같은 블로그 내 관련 글 링크
        for kw in blog_keywords[:3]:
            if kw != keyword:
                suggestions.append(f"같은 블로그 내 '{kw}' 관련 글로 내부 링크")

        return suggestions

    def _find_related_blogs(
        self, current_domain: str, keyword: str
    ) -> List[tuple]:
        """연관 블로그 찾기"""
        related = []

        current_config = BLOG_CONFIGS.get(current_domain, {})
        current_category = current_config.get("category", "")
        current_keywords = set(current_config.get("keywords", []))

        for domain, config in BLOG_CONFIGS.items():
            if domain == current_domain:
                continue

            relevance = 0.0

            # 같은 카테고리면 높은 연관성
            if config.get("category") == current_category:
                relevance += 0.5

            # 키워드 겹침 체크
            other_keywords = set(config.get("keywords", []))
            overlap = len(current_keywords & other_keywords)
            relevance += overlap * 0.1

            # 키워드가 다른 블로그에 관련되면
            for kw in config.get("keywords", []):
                if keyword.lower() in kw.lower() or kw.lower() in keyword.lower():
                    relevance += 0.3
                    break

            if relevance > 0:
                related.append((domain, relevance))

        # 연관성 높은 순으로 정렬
        related.sort(key=lambda x: x[1], reverse=True)
        return related

    def _suggest_external_links(self, keyword: str) -> List[str]:
        """외부 링크 제안"""
        suggestions = [
            "위키백과 - 정의 및 개념 설명 시 참조",
            "정부 공식 사이트 (정책, 규정 관련)",
            "학술 자료 (연구 결과 인용 시)",
            "공식 브랜드 사이트 (제품 정보)",
            "뉴스 기사 (최신 트렌드 인용)",
        ]

        # 키워드별 맞춤 제안
        keyword_lower = keyword.lower()

        if any(w in keyword_lower for w in ["건강", "영양", "다이어트", "운동"]):
            suggestions.extend([
                "질병관리청 (health.kdca.go.kr)",
                "식품안전나라 (foodsafetykorea.go.kr)",
            ])

        if any(w in keyword_lower for w in ["여행", "관광", "항공"]):
            suggestions.extend([
                "한국관광공사 (visitkorea.or.kr)",
                "외교부 해외안전여행 (0404.go.kr)",
            ])

        if any(w in keyword_lower for w in ["청년", "지원금", "정책"]):
            suggestions.extend([
                "정부24 (gov.kr)",
                "고용노동부 (moel.go.kr)",
                "온통청년 (youthcenter.go.kr)",
            ])

        if any(w in keyword_lower for w in ["IT", "개발", "프로그래밍", "코딩"]):
            suggestions.extend([
                "MDN Web Docs (developer.mozilla.org)",
                "GitHub 공식 문서",
                "Stack Overflow",
            ])

        return suggestions

    def _suggest_anchor_texts(self, keyword: str) -> List[str]:
        """앵커 텍스트 추천"""
        return [
            f"정확 일치: '{keyword}'",
            f"부분 일치: '{keyword} 추천', '{keyword} 방법'",
            f"관련어: '{keyword}' 동의어나 유사어 사용",
            "자연스러운 문장: '자세한 내용은 여기서 확인하세요'",
            "브랜드명: 블로그 이름 사용",
            f"복합 키워드: '2024년 {keyword} 가이드'",
        ]

    def _generate_link_building_tips(
        self, keyword: str, blog_domain: str
    ) -> List[str]:
        """링크 빌딩 팁 생성"""
        tips = [
            # 내부 링크 전략
            "📌 내부 링크 전략",
            "- 한 글에 3-5개 내부 링크 포함",
            "- 관련 주제의 글끼리 상호 링크 (허브 & 스포크 구조)",
            "- 신규 글에서 인기 글로 링크, 인기 글에서 신규 글로 링크",
            "- 앵커 텍스트에 키워드 자연스럽게 포함",
            "",
            # 외부 링크 전략
            "📌 외부 링크 전략",
            "- 신뢰할 수 있는 출처 1-2개 링크 (권위 사이트)",
            "- 외부 링크는 새 탭에서 열리도록 설정",
            "- 경쟁 블로그나 유사 사이트 링크 피하기",
            "- 깨진 링크 정기적으로 체크",
            "",
            # 20개 블로그 네트워크 활용
            "📌 블로그 네트워크 활용 (20개 블로그)",
            "- 관련 주제 블로그끼리 자연스럽게 상호 링크",
            "- 다른 블로그 글 인용 시 출처로 링크",
            "- 시리즈 글 작성 시 여러 블로그에 분산",
            "- 한 블로그에 과도한 링크 집중 피하기",
            "",
            # SEO 최적화
            "📌 SEO 링크 최적화",
            "- dofollow/nofollow 적절히 사용",
            "- 이미지 링크보다 텍스트 링크 선호",
            "- 사이드바/푸터보다 본문 링크가 더 가치있음",
            "- 글 상단보다 중간/하단 링크가 자연스러움",
        ]

        return tips

    def get_cross_blog_link_map(self) -> Dict[str, List[str]]:
        """
        20개 블로그 간 크로스 링크 맵 생성

        Returns:
            Dict: 블로그별 연결 가능한 다른 블로그 목록
        """
        link_map = {}

        for domain in BLOG_CONFIGS.keys():
            related_blogs = self._find_related_blogs(domain, "")
            link_map[domain] = [rb[0] for rb in related_blogs[:5]]

        return link_map

    def suggest_cross_link_opportunities(
        self, source_domain: str, target_keyword: str
    ) -> List[LinkOpportunity]:
        """
        크로스 링크 기회 제안

        Args:
            source_domain: 소스 블로그 도메인
            target_keyword: 타겟 키워드

        Returns:
            List[LinkOpportunity]: 링크 기회 목록
        """
        opportunities = []

        source_config = BLOG_CONFIGS.get(source_domain, {})
        source_keywords = source_config.get("keywords", [])

        for target_domain, config in BLOG_CONFIGS.items():
            if target_domain == source_domain:
                continue

            target_keywords = config.get("keywords", [])

            # 타겟 키워드와 연관성 있는 블로그 찾기
            for tkw in target_keywords:
                if (
                    target_keyword.lower() in tkw.lower()
                    or tkw.lower() in target_keyword.lower()
                ):
                    opportunity = LinkOpportunity(
                        source_blog=source_domain,
                        target_blog=target_domain,
                        anchor_text=tkw,
                        context=f"'{tkw}' 관련 내용 작성 시 {config.get('name')} 블로그로 링크",
                        relevance_score=0.8,
                    )
                    opportunities.append(opportunity)
                    break

        return opportunities
