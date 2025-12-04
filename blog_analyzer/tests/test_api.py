"""API 테스트"""

import pytest
from fastapi.testclient import TestClient
from blog_analyzer.api.main import app


client = TestClient(app)


class TestBasicEndpoints:
    """기본 엔드포인트 테스트"""

    def test_root(self):
        """루트 엔드포인트"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"
        assert "version" in data

    def test_get_all_blogs(self):
        """모든 블로그 조회"""
        response = client.get("/blogs")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 20

    def test_get_single_blog(self):
        """단일 블로그 조회"""
        response = client.get("/blogs/100sesidae.com")
        assert response.status_code == 200
        data = response.json()
        assert data["domain"] == "100sesidae.com"
        assert data["name"] == "100세시대"

    def test_get_invalid_blog(self):
        """잘못된 블로그 조회"""
        response = client.get("/blogs/invalid.com")
        assert response.status_code == 404

    def test_get_blogs_by_category(self):
        """카테고리별 블로그 조회"""
        response = client.get("/blogs/category/시니어")
        assert response.status_code == 200
        data = response.json()
        assert data["category"] == "시니어"


class TestKeywordAnalysis:
    """키워드 분석 API 테스트"""

    def test_analyze_keyword_post(self):
        """키워드 분석 (POST)"""
        response = client.post(
            "/analyze/keyword",
            json={
                "keyword": "아이폰 케이스",
                "blog_domain": "iphoneeshop.co.kr",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["main_keyword"] == "아이폰 케이스"

    def test_analyze_keyword_get(self):
        """키워드 분석 (GET)"""
        response = client.get(
            "/analyze/keyword/스마트폰?blog_domain=mobileshop.kr"
        )
        assert response.status_code == 200

    def test_keyword_suggestions(self):
        """키워드 추천"""
        response = client.get("/keywords/suggestions/youngstreet.co.kr")
        assert response.status_code == 200
        data = response.json()
        assert data["blog_domain"] == "youngstreet.co.kr"


class TestSerpAnalysis:
    """SERP 분석 API 테스트"""

    def test_analyze_serp(self):
        """SERP 분석"""
        response = client.get("/analyze/serp/여행?search_engine=naver")
        assert response.status_code == 200
        data = response.json()
        assert data["keyword"] == "여행"
        assert data["search_engine"] == "naver"

    def test_serp_pattern(self):
        """SERP 패턴 분석"""
        response = client.get("/analyze/serp-pattern/다이어트")
        assert response.status_code == 200
        data = response.json()
        assert "insights" in data

    def test_exposure_strategy(self):
        """노출 전략"""
        response = client.get(
            "/strategy/exposure/건강식품?blog_domain=yourlifeguard.co.kr"
        )
        assert response.status_code == 200


class TestContentAnalysis:
    """콘텐츠 분석 API 테스트"""

    def test_analyze_text(self):
        """텍스트 분석"""
        response = client.post(
            "/analyze/text",
            json={
                "text": "아이폰 추천 아이폰 추천 아이폰 추천 글입니다. " * 10,
                "keyword": "아이폰 추천",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "word_count" in data
        assert "keyword_density" in data

    def test_writing_guide(self):
        """글쓰기 가이드"""
        response = client.get(
            "/guide/writing/청년정책?blog_domain=youngstreet.co.kr"
        )
        assert response.status_code == 200
        data = response.json()
        assert "title_templates" in data
        assert "content_outline" in data


class TestBacklinkAnalysis:
    """백링크 분석 API 테스트"""

    def test_backlink_strategy(self):
        """백링크 전략"""
        response = client.get(
            "/strategy/backlink/스마트워치?blog_domain=smart24shop.co.kr"
        )
        assert response.status_code == 200
        data = response.json()
        assert "internal_link_suggestions" in data
        assert "link_building_tips" in data

    def test_cross_blog_link_map(self):
        """크로스 블로그 링크 맵"""
        response = client.get("/network/link-map")
        assert response.status_code == 200
        data = response.json()
        assert data["total_blogs"] == 20
        assert "link_map" in data


class TestFullAnalysis:
    """종합 분석 API 테스트"""

    def test_full_analysis(self):
        """종합 분석"""
        response = client.get(
            "/analyze/full/여행준비물?blog_domain=planperfect.co.kr"
        )
        assert response.status_code == 200
        data = response.json()
        assert data["keyword"] == "여행준비물"
        assert "results" in data
        assert "keyword_analysis" in data["results"]
        assert "writing_guide" in data["results"]

    def test_full_analysis_invalid_blog(self):
        """잘못된 블로그로 종합 분석"""
        response = client.get("/analyze/full/테스트?blog_domain=invalid.com")
        assert response.status_code == 404
