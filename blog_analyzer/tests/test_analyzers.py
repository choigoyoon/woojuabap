"""분석기 테스트"""

import pytest
import asyncio
from blog_analyzer.models.blog import Blog, BLOG_CONFIGS
from blog_analyzer.models.keyword import Keyword, KeywordAnalysis
from blog_analyzer.analyzers.keyword_analyzer import KeywordAnalyzer
from blog_analyzer.analyzers.serp_analyzer import SerpAnalyzer
from blog_analyzer.analyzers.content_analyzer import ContentAnalyzer
from blog_analyzer.analyzers.backlink_analyzer import BacklinkAnalyzer


class TestBlogModel:
    """블로그 모델 테스트"""

    def test_blog_configs_count(self):
        """20개 블로그 설정 확인"""
        assert len(BLOG_CONFIGS) == 20

    def test_blog_from_domain(self):
        """도메인으로 블로그 가져오기"""
        blog = Blog.from_domain("100sesidae.com")
        assert blog is not None
        assert blog.name == "100세시대"
        assert blog.category == "시니어"

    def test_blog_from_invalid_domain(self):
        """잘못된 도메인"""
        blog = Blog.from_domain("invalid.com")
        assert blog is None

    def test_get_all_blogs(self):
        """모든 블로그 가져오기"""
        blogs = Blog.get_all_blogs()
        assert len(blogs) == 20


class TestKeywordModel:
    """키워드 모델 테스트"""

    def test_keyword_score(self):
        """키워드 점수 계산"""
        keyword = Keyword(
            keyword="테스트",
            search_volume=10000,
            competition=0.5,
        )
        assert keyword.score > 0

    def test_keyword_score_zero_competition(self):
        """경쟁도 0일 때 점수"""
        keyword = Keyword(
            keyword="테스트",
            search_volume=10000,
            competition=0,
        )
        assert keyword.score == 10000


class TestKeywordAnalyzer:
    """키워드 분석기 테스트"""

    @pytest.mark.asyncio
    async def test_analyze_keyword(self):
        """키워드 분석"""
        async with KeywordAnalyzer() as analyzer:
            result = await analyzer.analyze_keyword(
                "아이폰 추천", "iphoneeshop.co.kr"
            )
            assert isinstance(result, KeywordAnalysis)
            assert result.main_keyword == "아이폰 추천"
            assert result.blog_domain == "iphoneeshop.co.kr"

    @pytest.mark.asyncio
    async def test_long_tail_keywords(self):
        """롱테일 키워드 생성"""
        async with KeywordAnalyzer() as analyzer:
            long_tails = await analyzer._get_long_tail_keywords("스마트폰")
            assert len(long_tails) > 0
            assert any("추천" in kw.keyword for kw in long_tails)

    @pytest.mark.asyncio
    async def test_question_keywords(self):
        """질문형 키워드 생성"""
        async with KeywordAnalyzer() as analyzer:
            questions = await analyzer._get_question_keywords("다이어트")
            assert len(questions) > 0


class TestSerpAnalyzer:
    """SERP 분석기 테스트"""

    @pytest.mark.asyncio
    async def test_analyze_naver_serp(self):
        """네이버 SERP 분석"""
        async with SerpAnalyzer() as analyzer:
            results = await analyzer.analyze_serp("맛집 추천", "naver")
            # 결과가 있을 수도 없을 수도 있음 (네트워크 상태에 따라)
            assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_analyze_serp_pattern(self):
        """SERP 패턴 분석"""
        async with SerpAnalyzer() as analyzer:
            pattern = await analyzer.analyze_serp_pattern("여행 준비물", "naver")
            assert pattern.keyword == "여행 준비물"
            assert pattern.search_engine == "naver"


class TestContentAnalyzer:
    """콘텐츠 분석기 테스트"""

    def test_analyze_text(self):
        """텍스트 직접 분석"""
        analyzer = ContentAnalyzer()
        text = """
        아이폰 추천 가이드입니다. 오늘은 아이폰을 추천해드리겠습니다.
        아이폰은 애플에서 만든 스마트폰입니다. 아이폰 추천 모델을 알아보겠습니다.

        첫 번째로 아이폰 15 프로를 추천합니다.
        두 번째로 아이폰 15를 추천합니다.
        세 번째로 아이폰 SE를 추천합니다.

        이상으로 아이폰 추천을 마치겠습니다.
        """
        result = analyzer.analyze_text(text, "아이폰 추천")

        assert result["word_count"] > 0
        assert result["keyword_count"] >= 3
        assert "keyword_density" in result

    def test_generate_writing_guide(self):
        """글쓰기 가이드 생성"""
        analyzer = ContentAnalyzer()
        guide = analyzer.generate_writing_guide("청년 지원금", "youngstreet.co.kr")

        assert guide.keyword == "청년 지원금"
        assert len(guide.title_templates) > 0
        assert len(guide.content_outline) > 0


class TestBacklinkAnalyzer:
    """백링크 분석기 테스트"""

    def test_generate_backlink_strategy(self):
        """백링크 전략 생성"""
        analyzer = BacklinkAnalyzer()
        strategy = analyzer.generate_backlink_strategy(
            "스마트워치", "smart24shop.co.kr"
        )

        assert len(strategy.internal_link_suggestions) > 0
        assert len(strategy.external_link_suggestions) > 0
        assert len(strategy.link_building_tips) > 0

    def test_cross_blog_link_map(self):
        """크로스 블로그 링크 맵"""
        analyzer = BacklinkAnalyzer()
        link_map = analyzer.get_cross_blog_link_map()

        assert len(link_map) == 20
        for domain, related in link_map.items():
            assert domain not in related  # 자기 자신은 포함하지 않음

    def test_find_related_blogs(self):
        """연관 블로그 찾기"""
        analyzer = BacklinkAnalyzer()
        related = analyzer._find_related_blogs("mobileshop.kr", "스마트폰")

        # 모바일 관련 블로그들이 연관되어야 함
        domains = [r[0] for r in related]
        assert len(domains) > 0


# 비동기 테스트 설정
@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()
