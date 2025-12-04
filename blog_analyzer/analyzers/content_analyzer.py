"""콘텐츠 분석기 - 글 구조, SEO 점수, 최적화 분석"""

import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import aiohttp
from bs4 import BeautifulSoup
import logging
from urllib.parse import urlparse

from blog_analyzer.models.content import (
    ContentAnalysis,
    ContentStructure,
    ContentQuality,
    WritingGuide,
    BacklinkStrategy,
)

logger = logging.getLogger(__name__)


class ContentAnalyzer:
    """콘텐츠 분석기"""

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

    async def analyze_content(
        self, url: str, keyword: str, blog_domain: str = ""
    ) -> ContentAnalysis:
        """
        콘텐츠 분석

        Args:
            url: 분석할 URL
            keyword: 타겟 키워드
            blog_domain: 블로그 도메인

        Returns:
            ContentAnalysis: 분석 결과
        """
        analysis = ContentAnalysis(
            url=url,
            keyword=keyword,
            blog_domain=blog_domain,
        )

        try:
            if not self.session:
                return analysis

            async with self.session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, "html.parser")

                    # 구조 분석
                    analysis.structure = self._analyze_structure(soup, keyword, url)

                    # SEO 점수 계산
                    scores = self._calculate_seo_scores(analysis.structure, keyword)
                    analysis.title_score = scores["title"]
                    analysis.content_score = scores["content"]
                    analysis.structure_score = scores["structure"]
                    analysis.keyword_score = scores["keyword"]
                    analysis.overall_seo_score = scores["overall"]

                    # 품질 등급
                    analysis.quality = self._determine_quality(
                        analysis.overall_seo_score
                    )

                    # 개선 제안
                    analysis.improvement_suggestions = self._generate_suggestions(
                        analysis.structure, keyword
                    )

                    # 최적 글자수 계산
                    analysis.optimal_word_count = max(2000, analysis.structure.word_count)

        except Exception as e:
            logger.error(f"콘텐츠 분석 실패: {e}")

        return analysis

    def _analyze_structure(
        self, soup: BeautifulSoup, keyword: str, url: str
    ) -> ContentStructure:
        """HTML 구조 분석"""
        structure = ContentStructure()

        # 텍스트 추출
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)
        words = text.split()

        # 기본 통계
        structure.word_count = len(words)
        structure.paragraph_count = len(soup.find_all("p"))
        structure.heading_count = len(soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]))
        structure.image_count = len(soup.find_all("img"))
        structure.video_count = len(soup.find_all(["video", "iframe"]))

        # 키워드 분석
        keyword_lower = keyword.lower()
        text_lower = text.lower()

        # 제목 분석
        title_tag = soup.find("title")
        if title_tag:
            title_text = title_tag.get_text().lower()
            structure.keyword_in_title = keyword_lower in title_text
            structure.title_length = len(title_tag.get_text())

        # H1 분석
        h1_tag = soup.find("h1")
        if h1_tag:
            structure.keyword_in_h1 = keyword_lower in h1_tag.get_text().lower()

        # 첫 문단 분석
        first_p = soup.find("p")
        if first_p:
            structure.keyword_in_first_paragraph = (
                keyword_lower in first_p.get_text().lower()
            )

        # 키워드 밀도
        structure.keyword_count = text_lower.count(keyword_lower)
        if structure.word_count > 0:
            structure.keyword_density = (
                structure.keyword_count / structure.word_count
            ) * 100

        # 링크 분석
        all_links = soup.find_all("a", href=True)
        domain = urlparse(url).netloc

        for link in all_links:
            href = link.get("href", "")
            if href.startswith("http"):
                link_domain = urlparse(href).netloc
                if domain in link_domain:
                    structure.internal_links += 1
                else:
                    structure.external_links += 1
            elif href.startswith("/"):
                structure.internal_links += 1

        # 메타 설명
        meta_desc = soup.find("meta", {"name": "description"})
        if meta_desc and meta_desc.get("content"):
            structure.has_meta_description = True
            structure.meta_description_length = len(meta_desc.get("content"))

        # URL 키워드 분석
        structure.url_has_keyword = keyword_lower.replace(" ", "") in url.lower()

        return structure

    def _calculate_seo_scores(
        self, structure: ContentStructure, keyword: str
    ) -> Dict[str, float]:
        """SEO 점수 계산"""
        scores = {
            "title": 0.0,
            "content": 0.0,
            "structure": 0.0,
            "keyword": 0.0,
            "overall": 0.0,
        }

        # 제목 점수 (25점 만점)
        title_score = 0
        if structure.keyword_in_title:
            title_score += 15
        if 30 <= structure.title_length <= 60:
            title_score += 10
        elif structure.title_length > 0:
            title_score += 5
        scores["title"] = title_score

        # 콘텐츠 점수 (25점 만점)
        content_score = 0
        if structure.word_count >= 2000:
            content_score += 15
        elif structure.word_count >= 1000:
            content_score += 10
        elif structure.word_count >= 500:
            content_score += 5

        if structure.image_count >= 5:
            content_score += 10
        elif structure.image_count >= 3:
            content_score += 7
        elif structure.image_count >= 1:
            content_score += 3
        scores["content"] = min(content_score, 25)

        # 구조 점수 (25점 만점)
        structure_score = 0
        if structure.heading_count >= 5:
            structure_score += 10
        elif structure.heading_count >= 3:
            structure_score += 7
        elif structure.heading_count >= 1:
            structure_score += 3

        if structure.keyword_in_h1:
            structure_score += 5

        if structure.has_meta_description:
            structure_score += 5

        if structure.internal_links >= 3:
            structure_score += 5
        elif structure.internal_links >= 1:
            structure_score += 2
        scores["structure"] = min(structure_score, 25)

        # 키워드 점수 (25점 만점)
        keyword_score = 0
        if structure.keyword_in_first_paragraph:
            keyword_score += 10

        # 키워드 밀도 (1-2%가 최적)
        if 1.0 <= structure.keyword_density <= 2.0:
            keyword_score += 10
        elif 0.5 <= structure.keyword_density <= 3.0:
            keyword_score += 5

        if structure.url_has_keyword:
            keyword_score += 5
        scores["keyword"] = min(keyword_score, 25)

        # 전체 점수
        scores["overall"] = (
            scores["title"]
            + scores["content"]
            + scores["structure"]
            + scores["keyword"]
        )

        return scores

    def _determine_quality(self, score: float) -> ContentQuality:
        """품질 등급 결정"""
        if score >= 90:
            return ContentQuality.EXCELLENT
        elif score >= 70:
            return ContentQuality.GOOD
        elif score >= 50:
            return ContentQuality.AVERAGE
        else:
            return ContentQuality.POOR

    def _generate_suggestions(
        self, structure: ContentStructure, keyword: str
    ) -> List[str]:
        """개선 제안 생성"""
        suggestions = []

        # 제목 관련
        if not structure.keyword_in_title:
            suggestions.append(f"제목에 '{keyword}' 키워드를 포함하세요")

        if structure.title_length < 30:
            suggestions.append("제목을 30자 이상으로 늘려주세요")
        elif structure.title_length > 60:
            suggestions.append("제목을 60자 이하로 줄여주세요")

        # 콘텐츠 관련
        if structure.word_count < 1500:
            suggestions.append(
                f"글자수를 1,500자 이상으로 늘려주세요 (현재: {structure.word_count}자)"
            )

        if structure.image_count < 3:
            suggestions.append(
                f"이미지를 최소 5개 이상 추가하세요 (현재: {structure.image_count}개)"
            )

        # 구조 관련
        if structure.heading_count < 3:
            suggestions.append("H2, H3 태그로 콘텐츠를 구조화하세요")

        if not structure.keyword_in_h1:
            suggestions.append("H1 태그에 키워드를 포함하세요")

        if not structure.has_meta_description:
            suggestions.append("메타 설명을 추가하세요")

        # 키워드 관련
        if not structure.keyword_in_first_paragraph:
            suggestions.append("첫 문단에 키워드를 자연스럽게 포함하세요")

        if structure.keyword_density < 1.0:
            suggestions.append("키워드 사용 빈도를 높여주세요 (목표: 1-2%)")
        elif structure.keyword_density > 3.0:
            suggestions.append("키워드 과다 사용 - 자연스러운 문장으로 수정하세요")

        # 링크 관련
        if structure.internal_links < 3:
            suggestions.append("내부 링크를 3개 이상 추가하세요")

        if structure.external_links < 1:
            suggestions.append("신뢰할 수 있는 외부 사이트 링크를 추가하세요")

        return suggestions

    def analyze_text(self, text: str, keyword: str) -> Dict[str, Any]:
        """
        텍스트 직접 분석 (URL 없이)

        Args:
            text: 분석할 텍스트
            keyword: 타겟 키워드

        Returns:
            Dict: 분석 결과
        """
        keyword_lower = keyword.lower()
        text_lower = text.lower()
        words = text.split()

        word_count = len(words)
        keyword_count = text_lower.count(keyword_lower)
        keyword_density = (keyword_count / word_count * 100) if word_count > 0 else 0

        # 문단 수
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        paragraph_count = len(paragraphs)

        # 첫 문단 키워드
        keyword_in_first_para = (
            keyword_lower in paragraphs[0].lower() if paragraphs else False
        )

        # 점수 계산
        score = 0
        suggestions = []

        if word_count >= 2000:
            score += 30
        elif word_count >= 1000:
            score += 20
        else:
            suggestions.append(f"글자수를 늘려주세요 (현재: {word_count}자, 권장: 2,000자 이상)")

        if keyword_in_first_para:
            score += 20
        else:
            suggestions.append("첫 문단에 키워드를 포함하세요")

        if 1.0 <= keyword_density <= 2.0:
            score += 25
        elif 0.5 <= keyword_density <= 3.0:
            score += 15
        else:
            suggestions.append(f"키워드 밀도 조정 필요 (현재: {keyword_density:.1f}%, 권장: 1-2%)")

        if paragraph_count >= 5:
            score += 15
        else:
            suggestions.append("문단을 더 나눠주세요")

        if keyword_count >= 3:
            score += 10
        else:
            suggestions.append("키워드를 3회 이상 사용하세요")

        return {
            "word_count": word_count,
            "keyword_count": keyword_count,
            "keyword_density": round(keyword_density, 2),
            "paragraph_count": paragraph_count,
            "keyword_in_first_paragraph": keyword_in_first_para,
            "score": min(score, 100),
            "suggestions": suggestions,
        }

    def generate_writing_guide(
        self, keyword: str, blog_domain: str
    ) -> WritingGuide:
        """
        글쓰기 가이드 생성

        Args:
            keyword: 타겟 키워드
            blog_domain: 블로그 도메인

        Returns:
            WritingGuide: 글쓰기 가이드
        """
        guide = WritingGuide(keyword=keyword, blog_domain=blog_domain)

        # 제목 템플릿
        guide.title_templates = [
            f"{keyword} 완벽 가이드 - 2024년 최신 정보",
            f"{keyword} 추천 TOP 10 - 전문가 비교 분석",
            f"{keyword} 총정리 - 초보자도 쉽게 이해하는 가이드",
            f"{keyword} 후기 및 장단점 비교",
            f"[2024] {keyword} 꿀팁 - 알면 돈 버는 정보",
            f"{keyword} 방법 A to Z - 단계별 완벽 설명",
            f"{keyword} 비교 분석 - 어떤 게 좋을까?",
            f"실제 {keyword} 경험담 - 솔직 후기",
        ]

        # 키워드 사용 팁
        guide.keyword_usage_tips = [
            "제목에 키워드를 반드시 포함",
            "첫 문단 100자 이내에 키워드 삽입",
            "H2, H3 소제목에 키워드 변형 사용",
            "이미지 alt 텍스트에 키워드 포함",
            "마지막 문단에 키워드 재사용",
            "자연스러운 문장 흐름 유지 (억지로 넣지 않기)",
        ]

        # 이미지 팁
        guide.image_alt_text_tips = [
            f"'{keyword} 이미지' 형태로 alt 텍스트 작성",
            "설명적인 alt 텍스트 사용 (예: '{keyword} 비교표')",
            "이미지 파일명도 키워드 포함 (예: keyword-guide.jpg)",
        ]

        # 내부 링크 전략
        guide.internal_linking_strategy = [
            "관련 주제의 다른 글로 3-5개 내부 링크",
            "앵커 텍스트에 관련 키워드 사용",
            "글 중간과 끝에 자연스럽게 배치",
            "'더 읽어보기' 섹션 추가",
        ]

        # 외부 링크 팁
        guide.external_linking_tips = [
            "신뢰할 수 있는 출처 1-2개 링크",
            "정부 기관, 공식 사이트 우선",
            "새 탭에서 열리도록 설정",
            "경쟁 사이트 링크 피하기",
        ]

        # 콘텐츠 아웃라인
        guide.content_outline = [
            {
                "tag": "H1",
                "content": f"{keyword} - 메인 제목",
                "tip": "키워드 포함, 60자 이하",
            },
            {
                "tag": "intro",
                "content": "도입부 (150-200자)",
                "tip": "키워드 자연스럽게 포함, 독자 관심 유발",
            },
            {
                "tag": "H2",
                "content": f"{keyword}란? (정의)",
                "tip": "기본 개념 설명",
            },
            {
                "tag": "H2",
                "content": f"{keyword} 종류/유형",
                "tip": "리스트 형태로 정리",
            },
            {
                "tag": "H2",
                "content": f"{keyword} 선택 방법/기준",
                "tip": "실용적인 팁 제공",
            },
            {
                "tag": "H2",
                "content": f"{keyword} 추천 TOP 5",
                "tip": "구체적인 예시, 이미지 포함",
            },
            {
                "tag": "H2",
                "content": f"{keyword} 주의사항",
                "tip": "신뢰성 있는 정보",
            },
            {
                "tag": "H2",
                "content": "자주 묻는 질문 (FAQ)",
                "tip": "Q&A 형식, 구글 검색 최적화",
            },
            {
                "tag": "conclusion",
                "content": "결론 및 요약",
                "tip": "핵심 내용 정리, CTA 포함",
            },
        ]

        return guide
