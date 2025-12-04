"""콘텐츠 분석 모델"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class ContentQuality(Enum):
    """콘텐츠 품질 등급"""
    EXCELLENT = "excellent"  # 90-100
    GOOD = "good"           # 70-89
    AVERAGE = "average"     # 50-69
    POOR = "poor"           # 0-49


@dataclass
class SerpResult:
    """검색 결과 (SERP) 항목"""
    rank: int
    title: str
    url: str
    description: str = ""

    # 분석 데이터
    word_count: int = 0
    has_images: bool = False
    has_video: bool = False
    heading_count: int = 0

    # 키워드 분석
    title_has_keyword: bool = False
    keyword_density: float = 0.0

    # 백링크 (추정)
    estimated_backlinks: int = 0
    domain_authority: float = 0.0


@dataclass
class ContentStructure:
    """콘텐츠 구조 분석"""
    word_count: int = 0
    paragraph_count: int = 0
    heading_count: int = 0
    image_count: int = 0
    video_count: int = 0

    # 키워드 분석
    keyword_in_title: bool = False
    keyword_in_h1: bool = False
    keyword_in_first_paragraph: bool = False
    keyword_density: float = 0.0
    keyword_count: int = 0

    # 링크 분석
    internal_links: int = 0
    external_links: int = 0
    broken_links: int = 0

    # 메타 데이터
    has_meta_description: bool = False
    meta_description_length: int = 0
    title_length: int = 0
    url_has_keyword: bool = False


@dataclass
class BacklinkStrategy:
    """백링크 전략"""
    internal_link_suggestions: List[str] = field(default_factory=list)
    external_link_suggestions: List[str] = field(default_factory=list)
    anchor_text_recommendations: List[str] = field(default_factory=list)
    link_building_tips: List[str] = field(default_factory=list)


@dataclass
class ContentAnalysis:
    """콘텐츠 분석 결과"""
    url: str = ""
    keyword: str = ""
    blog_domain: str = ""
    analyzed_at: datetime = field(default_factory=datetime.now)

    # 콘텐츠 구조
    structure: ContentStructure = field(default_factory=ContentStructure)

    # SERP 분석 (상위 10개)
    serp_results: List[SerpResult] = field(default_factory=list)

    # 경쟁 분석
    avg_competitor_word_count: int = 0
    avg_competitor_heading_count: int = 0
    avg_competitor_image_count: int = 0

    # SEO 점수
    overall_seo_score: float = 0.0
    title_score: float = 0.0
    content_score: float = 0.0
    structure_score: float = 0.0
    keyword_score: float = 0.0
    backlink_score: float = 0.0

    # 품질 등급
    quality: ContentQuality = ContentQuality.AVERAGE

    # 백링크 전략
    backlink_strategy: BacklinkStrategy = field(default_factory=BacklinkStrategy)

    # AI 추천
    improvement_suggestions: List[str] = field(default_factory=list)
    content_outline: List[str] = field(default_factory=list)
    optimal_word_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """딕셔너리로 변환"""
        return {
            "url": self.url,
            "keyword": self.keyword,
            "blog_domain": self.blog_domain,
            "analyzed_at": self.analyzed_at.isoformat(),
            "structure": {
                "word_count": self.structure.word_count,
                "paragraph_count": self.structure.paragraph_count,
                "heading_count": self.structure.heading_count,
                "image_count": self.structure.image_count,
                "keyword_density": self.structure.keyword_density,
                "internal_links": self.structure.internal_links,
                "external_links": self.structure.external_links,
            },
            "serp_analysis": {
                "top_results_count": len(self.serp_results),
                "avg_word_count": self.avg_competitor_word_count,
                "avg_heading_count": self.avg_competitor_heading_count,
            },
            "seo_scores": {
                "overall": self.overall_seo_score,
                "title": self.title_score,
                "content": self.content_score,
                "structure": self.structure_score,
                "keyword": self.keyword_score,
                "backlink": self.backlink_score,
            },
            "quality": self.quality.value,
            "backlink_strategy": {
                "internal_suggestions": self.backlink_strategy.internal_link_suggestions,
                "external_suggestions": self.backlink_strategy.external_link_suggestions,
                "anchor_texts": self.backlink_strategy.anchor_text_recommendations,
                "tips": self.backlink_strategy.link_building_tips,
            },
            "recommendations": {
                "improvements": self.improvement_suggestions,
                "content_outline": self.content_outline,
                "optimal_word_count": self.optimal_word_count,
            },
        }


@dataclass
class WritingGuide:
    """글쓰기 가이드"""
    keyword: str
    blog_domain: str

    # 제목 추천
    title_templates: List[str] = field(default_factory=list)

    # 콘텐츠 구조
    recommended_structure: Dict[str, Any] = field(default_factory=dict)

    # 글자수 가이드
    min_word_count: int = 1500
    optimal_word_count: int = 2500
    max_word_count: int = 4000

    # 키워드 사용
    keyword_usage_tips: List[str] = field(default_factory=list)
    keyword_density_target: float = 1.5  # 1.5%

    # 이미지/미디어
    recommended_image_count: int = 5
    image_alt_text_tips: List[str] = field(default_factory=list)

    # 백링크
    internal_linking_strategy: List[str] = field(default_factory=list)
    external_linking_tips: List[str] = field(default_factory=list)

    # AI 생성 아웃라인
    content_outline: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """딕셔너리로 변환"""
        return {
            "keyword": self.keyword,
            "blog_domain": self.blog_domain,
            "title_templates": self.title_templates,
            "word_count": {
                "min": self.min_word_count,
                "optimal": self.optimal_word_count,
                "max": self.max_word_count,
            },
            "keyword_usage": {
                "tips": self.keyword_usage_tips,
                "density_target": self.keyword_density_target,
            },
            "media": {
                "recommended_images": self.recommended_image_count,
                "alt_text_tips": self.image_alt_text_tips,
            },
            "linking": {
                "internal": self.internal_linking_strategy,
                "external": self.external_linking_tips,
            },
            "content_outline": self.content_outline,
        }
