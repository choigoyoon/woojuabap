"""SERP 분석기 - 검색 결과 페이지 분석 및 상위 노출 패턴 분석"""

import asyncio
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import aiohttp
from bs4 import BeautifulSoup
import logging
from urllib.parse import urlparse

from blog_analyzer.models.content import SerpResult, ContentAnalysis

logger = logging.getLogger(__name__)


@dataclass
class SerpPattern:
    """SERP 패턴 분석 결과"""
    keyword: str
    search_engine: str  # "naver", "google"

    # 상위 노출 글 특성
    avg_title_length: float = 0.0
    avg_word_count: float = 0.0
    avg_heading_count: float = 0.0
    avg_image_count: float = 0.0

    # 제목 패턴
    title_patterns: List[str] = None
    common_title_words: List[str] = None

    # 콘텐츠 패턴
    content_types: Dict[str, int] = None  # 리스트, 가이드, 리뷰 등
    avg_paragraph_length: float = 0.0

    # 노출 최적화 인사이트
    insights: List[str] = None


class SerpAnalyzer:
    """SERP (Search Engine Results Page) 분석기"""

    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
        }

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(headers=self.headers)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def analyze_serp(
        self, keyword: str, search_engine: str = "naver"
    ) -> List[SerpResult]:
        """
        SERP 분석

        Args:
            keyword: 검색 키워드
            search_engine: 검색 엔진 ("naver" 또는 "google")

        Returns:
            List[SerpResult]: 상위 검색 결과
        """
        if search_engine == "naver":
            return await self._analyze_naver_serp(keyword)
        elif search_engine == "google":
            return await self._analyze_google_serp(keyword)
        else:
            return await self._analyze_naver_serp(keyword)

    async def _analyze_naver_serp(self, keyword: str) -> List[SerpResult]:
        """네이버 SERP 분석"""
        results = []
        try:
            if not self.session:
                return results

            # 네이버 블로그 검색
            url = "https://search.naver.com/search.naver"
            params = {"query": keyword, "where": "blog"}

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, "html.parser")

                    # 블로그 검색 결과
                    blog_items = soup.select(".view_wrap")

                    for rank, item in enumerate(blog_items[:10], 1):
                        try:
                            # 제목 추출
                            title_elem = item.select_one(".title_link")
                            title = title_elem.get_text().strip() if title_elem else ""
                            link = title_elem.get("href", "") if title_elem else ""

                            # 설명 추출
                            desc_elem = item.select_one(".dsc_txt")
                            description = desc_elem.get_text().strip() if desc_elem else ""

                            # 키워드 포함 여부
                            title_has_keyword = keyword.lower() in title.lower()

                            result = SerpResult(
                                rank=rank,
                                title=title,
                                url=link,
                                description=description,
                                title_has_keyword=title_has_keyword,
                            )
                            results.append(result)
                        except Exception as e:
                            logger.warning(f"SERP 항목 파싱 실패: {e}")
                            continue

        except Exception as e:
            logger.error(f"네이버 SERP 분석 실패: {e}")

        return results

    async def _analyze_google_serp(self, keyword: str) -> List[SerpResult]:
        """구글 SERP 분석"""
        results = []
        try:
            if not self.session:
                return results

            url = "https://www.google.com/search"
            params = {"q": keyword, "hl": "ko", "gl": "kr"}

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, "html.parser")

                    # 검색 결과
                    search_results = soup.select(".g")

                    for rank, item in enumerate(search_results[:10], 1):
                        try:
                            title_elem = item.select_one("h3")
                            title = title_elem.get_text().strip() if title_elem else ""

                            link_elem = item.select_one("a")
                            link = link_elem.get("href", "") if link_elem else ""

                            desc_elem = item.select_one(".VwiC3b")
                            description = desc_elem.get_text().strip() if desc_elem else ""

                            title_has_keyword = keyword.lower() in title.lower()

                            result = SerpResult(
                                rank=rank,
                                title=title,
                                url=link,
                                description=description,
                                title_has_keyword=title_has_keyword,
                            )
                            results.append(result)
                        except Exception:
                            continue

        except Exception as e:
            logger.error(f"구글 SERP 분석 실패: {e}")

        return results

    async def analyze_serp_pattern(
        self, keyword: str, search_engine: str = "naver"
    ) -> SerpPattern:
        """
        SERP 패턴 분석 - 상위 노출 글의 공통 특성 파악

        Args:
            keyword: 검색 키워드
            search_engine: 검색 엔진

        Returns:
            SerpPattern: 패턴 분석 결과
        """
        pattern = SerpPattern(
            keyword=keyword,
            search_engine=search_engine,
            title_patterns=[],
            common_title_words=[],
            content_types={},
            insights=[],
        )

        # SERP 결과 가져오기
        serp_results = await self.analyze_serp(keyword, search_engine)

        if not serp_results:
            return pattern

        # 제목 분석
        titles = [r.title for r in serp_results]
        pattern.avg_title_length = sum(len(t) for t in titles) / len(titles)

        # 공통 제목 단어 추출
        word_freq = {}
        for title in titles:
            words = re.findall(r"[\w가-힣]+", title)
            for word in words:
                if len(word) > 1:
                    word_freq[word] = word_freq.get(word, 0) + 1

        pattern.common_title_words = [
            word for word, count in sorted(
                word_freq.items(), key=lambda x: x[1], reverse=True
            )[:10]
            if count >= 2
        ]

        # 제목 패턴 분석
        pattern.title_patterns = self._analyze_title_patterns(titles)

        # 콘텐츠 타입 분석
        pattern.content_types = self._analyze_content_types(serp_results)

        # 인사이트 생성
        pattern.insights = self._generate_serp_insights(pattern, serp_results)

        return pattern

    def _analyze_title_patterns(self, titles: List[str]) -> List[str]:
        """제목 패턴 분석"""
        patterns = []

        # 숫자 패턴
        number_count = sum(1 for t in titles if re.search(r"\d+", t))
        if number_count >= len(titles) * 0.3:
            patterns.append("숫자 포함 제목 (예: '10가지', '5선', '2024')")

        # 질문형 패턴
        question_count = sum(1 for t in titles if "?" in t or any(
            q in t for q in ["어떻게", "왜", "무엇", "언제", "어디"]
        ))
        if question_count >= len(titles) * 0.2:
            patterns.append("질문형 제목")

        # 리스트형 패턴
        list_count = sum(1 for t in titles if re.search(r"\d+[가지|선|개|종류]", t))
        if list_count >= len(titles) * 0.2:
            patterns.append("리스트형 제목 (예: 'TOP 10', '베스트 5')")

        # 후기/리뷰 패턴
        review_count = sum(1 for t in titles if any(
            r in t for r in ["후기", "리뷰", "사용기", "경험담"]
        ))
        if review_count >= len(titles) * 0.2:
            patterns.append("후기/리뷰 형태")

        # 비교 패턴
        compare_count = sum(1 for t in titles if any(
            c in t for c in ["vs", "비교", "차이", "VS"]
        ))
        if compare_count >= len(titles) * 0.2:
            patterns.append("비교형 제목")

        # 강조 패턴
        emphasis_count = sum(1 for t in titles if any(
            e in t for e in ["완벽", "최고", "필수", "꿀팁", "핵심"]
        ))
        if emphasis_count >= len(titles) * 0.2:
            patterns.append("강조형 표현 사용")

        return patterns

    def _analyze_content_types(
        self, results: List[SerpResult]
    ) -> Dict[str, int]:
        """콘텐츠 타입 분석"""
        types = {
            "리스트형": 0,
            "가이드형": 0,
            "리뷰형": 0,
            "뉴스형": 0,
            "비교형": 0,
            "정보형": 0,
        }

        for result in results:
            title = result.title.lower() + " " + result.description.lower()

            if any(w in title for w in ["가지", "선", "top", "best", "순위"]):
                types["리스트형"] += 1
            elif any(w in title for w in ["방법", "하는법", "가이드", "따라하기"]):
                types["가이드형"] += 1
            elif any(w in title for w in ["후기", "리뷰", "사용", "경험"]):
                types["리뷰형"] += 1
            elif any(w in title for w in ["비교", "vs", "차이"]):
                types["비교형"] += 1
            else:
                types["정보형"] += 1

        return types

    def _generate_serp_insights(
        self, pattern: SerpPattern, results: List[SerpResult]
    ) -> List[str]:
        """SERP 인사이트 생성"""
        insights = []

        # 제목 길이 인사이트
        if pattern.avg_title_length > 0:
            insights.append(
                f"상위 노출 글의 평균 제목 길이: {pattern.avg_title_length:.0f}자"
            )

        # 키워드 포함 인사이트
        keyword_in_title = sum(1 for r in results if r.title_has_keyword)
        keyword_ratio = keyword_in_title / len(results) * 100 if results else 0
        if keyword_ratio > 50:
            insights.append(
                f"상위 {len(results)}개 중 {keyword_ratio:.0f}%가 제목에 키워드 포함"
            )

        # 제목 패턴 인사이트
        if pattern.title_patterns:
            insights.append(f"주요 제목 패턴: {', '.join(pattern.title_patterns[:3])}")

        # 공통 단어 인사이트
        if pattern.common_title_words:
            insights.append(
                f"자주 사용되는 단어: {', '.join(pattern.common_title_words[:5])}"
            )

        # 콘텐츠 타입 인사이트
        if pattern.content_types:
            top_type = max(pattern.content_types.items(), key=lambda x: x[1])
            if top_type[1] > 0:
                insights.append(f"가장 많은 콘텐츠 유형: {top_type[0]}")

        return insights

    async def get_exposure_strategy(
        self, keyword: str, blog_domain: str
    ) -> Dict[str, Any]:
        """
        노출 전략 생성

        Args:
            keyword: 타겟 키워드
            blog_domain: 블로그 도메인

        Returns:
            Dict: 노출 전략 가이드
        """
        # 네이버, 구글 SERP 병렬 분석
        naver_pattern, google_pattern = await asyncio.gather(
            self.analyze_serp_pattern(keyword, "naver"),
            self.analyze_serp_pattern(keyword, "google"),
            return_exceptions=True,
        )

        strategy = {
            "keyword": keyword,
            "blog_domain": blog_domain,
            "title_recommendations": [],
            "content_recommendations": [],
            "structure_recommendations": [],
            "naver_insights": [],
            "google_insights": [],
        }

        # 네이버 전략
        if isinstance(naver_pattern, SerpPattern):
            strategy["naver_insights"] = naver_pattern.insights

            # 제목 추천
            if naver_pattern.title_patterns:
                strategy["title_recommendations"].extend([
                    f"네이버 상위 노출 제목 패턴: {p}"
                    for p in naver_pattern.title_patterns[:3]
                ])

            # 공통 단어 활용
            if naver_pattern.common_title_words:
                strategy["title_recommendations"].append(
                    f"제목에 포함 추천 단어: {', '.join(naver_pattern.common_title_words[:5])}"
                )

        # 구글 전략
        if isinstance(google_pattern, SerpPattern):
            strategy["google_insights"] = google_pattern.insights

        # 콘텐츠 구조 추천
        strategy["structure_recommendations"] = [
            "H1 태그에 메인 키워드 포함",
            "H2, H3 태그로 콘텐츠 구조화",
            "첫 문단에 키워드 자연스럽게 삽입",
            "이미지 alt 텍스트에 키워드 포함",
            "내부 링크 3-5개 추가",
            "외부 권위 있는 사이트 1-2개 링크",
        ]

        # 콘텐츠 추천
        strategy["content_recommendations"] = [
            "글자수 2,000자 이상 권장",
            "이미지 5-10개 포함",
            "목차 제공",
            "FAQ 섹션 추가 (구글 검색 최적화)",
            "명확한 결론 및 CTA 포함",
        ]

        return strategy
