"""키워드 분석기 - 검색량, 경쟁도, 연관키워드 분석"""

import asyncio
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import aiohttp
from bs4 import BeautifulSoup
import logging

from blog_analyzer.models.keyword import (
    Keyword,
    KeywordAnalysis,
    RelatedKeyword,
    KeywordDifficulty,
    SearchIntent,
)
from blog_analyzer.models.blog import Blog, BLOG_CONFIGS

logger = logging.getLogger(__name__)


class KeywordAnalyzer:
    """키워드 분석기"""

    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(headers=self.headers)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def analyze_keyword(
        self, keyword: str, blog_domain: str
    ) -> KeywordAnalysis:
        """
        키워드 종합 분석

        Args:
            keyword: 분석할 키워드
            blog_domain: 블로그 도메인 (주제 컨텍스트용)

        Returns:
            KeywordAnalysis: 분석 결과
        """
        analysis = KeywordAnalysis(
            main_keyword=keyword,
            blog_domain=blog_domain,
        )

        # 병렬로 분석 수행
        tasks = [
            self._analyze_keyword_metrics(keyword),
            self._get_related_keywords(keyword),
            self._get_long_tail_keywords(keyword),
            self._get_question_keywords(keyword),
            self._analyze_search_intent(keyword),
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 결과 처리
        if not isinstance(results[0], Exception):
            analysis.keyword_info = results[0]

        if not isinstance(results[1], Exception):
            analysis.related_keywords = results[1]

        if not isinstance(results[2], Exception):
            analysis.long_tail_keywords = results[2]

        if not isinstance(results[3], Exception):
            analysis.question_keywords = results[3]

        if not isinstance(results[4], Exception) and analysis.keyword_info:
            analysis.keyword_info.intent = results[4]

        # 추천 키워드 생성
        analysis.recommended_keywords = self._generate_recommendations(analysis)

        # SEO 점수 계산
        analysis.seo_score = self._calculate_seo_score(analysis)
        analysis.opportunity_score = self._calculate_opportunity_score(analysis)

        return analysis

    async def _analyze_keyword_metrics(self, keyword: str) -> Keyword:
        """키워드 메트릭 분석 (검색량, 경쟁도)"""
        try:
            # 네이버 검색 결과에서 힌트 얻기
            search_volume = await self._estimate_search_volume(keyword)
            competition = await self._estimate_competition(keyword)

            difficulty = self._calculate_difficulty(search_volume, competition)

            return Keyword(
                keyword=keyword,
                search_volume=search_volume,
                competition=competition,
                difficulty=difficulty,
                trend=await self._get_trend(keyword),
            )
        except Exception as e:
            logger.error(f"키워드 메트릭 분석 실패: {e}")
            return Keyword(keyword=keyword)

    async def _estimate_search_volume(self, keyword: str) -> int:
        """검색량 추정 (네이버 자동완성 기반)"""
        try:
            if not self.session:
                return 0

            # 네이버 검색 자동완성 API 활용
            url = f"https://ac.search.naver.com/nx/ac"
            params = {
                "q": keyword,
                "con": "1",
                "frm": "nv",
                "ans": "2",
                "r_format": "json",
                "r_enc": "UTF-8",
                "r_unicode": "0",
                "t_koreng": "1",
                "run": "2",
                "rev": "4",
                "q_enc": "UTF-8",
            }

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    # 자동완성 결과 수에 따른 검색량 추정
                    items = data.get("items", [[]])[0]
                    base_volume = len(items) * 1000

                    # 키워드 길이에 따른 보정
                    if len(keyword) <= 2:
                        base_volume *= 5
                    elif len(keyword) <= 4:
                        base_volume *= 2

                    return base_volume

            return 1000  # 기본값
        except Exception as e:
            logger.error(f"검색량 추정 실패: {e}")
            return 1000

    async def _estimate_competition(self, keyword: str) -> float:
        """경쟁도 추정 (네이버 검색 결과 기반)"""
        try:
            if not self.session:
                return 0.5

            url = f"https://search.naver.com/search.naver"
            params = {"query": keyword, "where": "blog"}

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, "html.parser")

                    # 검색 결과 수 추출
                    result_count = soup.select_one(".title_num")
                    if result_count:
                        text = result_count.get_text()
                        numbers = re.findall(r"[\d,]+", text)
                        if numbers:
                            count = int(numbers[0].replace(",", ""))
                            # 결과 수에 따른 경쟁도 계산
                            if count < 10000:
                                return 0.2
                            elif count < 50000:
                                return 0.4
                            elif count < 100000:
                                return 0.6
                            elif count < 500000:
                                return 0.8
                            else:
                                return 0.95

            return 0.5
        except Exception as e:
            logger.error(f"경쟁도 추정 실패: {e}")
            return 0.5

    async def _get_related_keywords(self, keyword: str) -> List[RelatedKeyword]:
        """연관 키워드 수집"""
        related = []
        try:
            if not self.session:
                return related

            # 네이버 연관 검색어
            url = f"https://search.naver.com/search.naver"
            params = {"query": keyword, "where": "nexearch"}

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, "html.parser")

                    # 연관 검색어 추출
                    related_section = soup.select(".related_srch .keyword")
                    for item in related_section[:10]:
                        related_keyword = item.get_text().strip()
                        if related_keyword and related_keyword != keyword:
                            related.append(
                                RelatedKeyword(
                                    keyword=related_keyword,
                                    relation_type="similar",
                                    relevance_score=0.8,
                                )
                            )

        except Exception as e:
            logger.error(f"연관 키워드 수집 실패: {e}")

        return related

    async def _get_long_tail_keywords(self, keyword: str) -> List[RelatedKeyword]:
        """롱테일 키워드 생성"""
        long_tails = []

        # 롱테일 키워드 패턴
        patterns = [
            f"{keyword} 추천",
            f"{keyword} 비교",
            f"{keyword} 가격",
            f"{keyword} 후기",
            f"{keyword} 순위",
            f"{keyword} 방법",
            f"{keyword} 종류",
            f"best {keyword}",
            f"{keyword} 2024",
            f"{keyword} 2025",
            f"{keyword} 꿀팁",
            f"{keyword} 장단점",
        ]

        for pattern in patterns:
            long_tails.append(
                RelatedKeyword(
                    keyword=pattern,
                    relation_type="long_tail",
                    relevance_score=0.7,
                )
            )

        return long_tails

    async def _get_question_keywords(self, keyword: str) -> List[RelatedKeyword]:
        """질문형 키워드 생성"""
        questions = []

        # 질문 패턴
        patterns = [
            f"{keyword} 뭐가 좋을까",
            f"{keyword} 어떻게",
            f"{keyword} 왜",
            f"{keyword} 언제",
            f"{keyword}란",
            f"{keyword} 차이",
            f"{keyword} vs",
            f"{keyword} 필요한가",
            f"{keyword} 효과",
        ]

        for pattern in patterns:
            questions.append(
                RelatedKeyword(
                    keyword=pattern,
                    relation_type="question",
                    relevance_score=0.6,
                )
            )

        return questions

    async def _analyze_search_intent(self, keyword: str) -> SearchIntent:
        """검색 의도 분석"""
        keyword_lower = keyword.lower()

        # 거래 의도 키워드
        transactional_words = ["구매", "구입", "주문", "가격", "할인", "쿠폰", "최저가", "배송"]
        if any(word in keyword_lower for word in transactional_words):
            return SearchIntent.TRANSACTIONAL

        # 상업 의도 키워드
        commercial_words = ["추천", "비교", "순위", "best", "top", "후기", "리뷰", "vs"]
        if any(word in keyword_lower for word in commercial_words):
            return SearchIntent.COMMERCIAL

        # 네비게이션 의도
        navigational_words = ["공식", "홈페이지", "사이트", "로그인", "다운로드"]
        if any(word in keyword_lower for word in navigational_words):
            return SearchIntent.NAVIGATIONAL

        # 기본: 정보 탐색
        return SearchIntent.INFORMATIONAL

    async def _get_trend(self, keyword: str) -> str:
        """트렌드 분석"""
        # TODO: 네이버 데이터랩 API 연동
        return "stable"

    def _calculate_difficulty(
        self, search_volume: int, competition: float
    ) -> KeywordDifficulty:
        """키워드 난이도 계산"""
        # 경쟁도가 낮고 검색량이 높으면 쉬움
        score = competition * 100 - (search_volume / 1000)

        if score < 20:
            return KeywordDifficulty.EASY
        elif score < 50:
            return KeywordDifficulty.MEDIUM
        elif score < 80:
            return KeywordDifficulty.HARD
        else:
            return KeywordDifficulty.VERY_HARD

    def _generate_recommendations(self, analysis: KeywordAnalysis) -> List[str]:
        """추천 키워드 생성"""
        recommendations = []

        # 롱테일 키워드 중 추천
        for kw in analysis.long_tail_keywords[:5]:
            recommendations.append(kw.keyword)

        # 연관 키워드 추가
        for kw in analysis.related_keywords[:3]:
            if kw.keyword not in recommendations:
                recommendations.append(kw.keyword)

        return recommendations

    def _calculate_seo_score(self, analysis: KeywordAnalysis) -> float:
        """SEO 점수 계산"""
        score = 50.0  # 기본 점수

        if analysis.keyword_info:
            # 검색량 점수 (최대 25점)
            volume_score = min(analysis.keyword_info.search_volume / 10000 * 25, 25)
            score += volume_score

            # 경쟁도 점수 (경쟁 낮을수록 높음, 최대 25점)
            competition_score = (1 - analysis.keyword_info.competition) * 25
            score += competition_score

        return min(score, 100)

    def _calculate_opportunity_score(self, analysis: KeywordAnalysis) -> float:
        """노출 기회 점수 계산"""
        if not analysis.keyword_info:
            return 50.0

        # 검색량 대비 경쟁도가 낮으면 기회 높음
        volume = analysis.keyword_info.search_volume
        competition = analysis.keyword_info.competition

        if competition == 0:
            return 100.0

        opportunity = (volume / 1000) / (competition * 10 + 1)
        return min(opportunity * 10, 100)

    async def get_keyword_suggestions_for_blog(
        self, blog_domain: str
    ) -> List[KeywordAnalysis]:
        """블로그별 키워드 추천"""
        blog = Blog.from_domain(blog_domain)
        if not blog:
            return []

        suggestions = []
        for keyword in blog.keywords[:5]:  # 상위 5개 키워드 분석
            analysis = await self.analyze_keyword(keyword, blog_domain)
            suggestions.append(analysis)

        return suggestions
