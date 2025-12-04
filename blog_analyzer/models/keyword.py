"""키워드 분석 모델"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class KeywordDifficulty(Enum):
    """키워드 난이도"""
    EASY = "easy"           # 경쟁 낮음
    MEDIUM = "medium"       # 경쟁 보통
    HARD = "hard"           # 경쟁 높음
    VERY_HARD = "very_hard" # 경쟁 매우 높음


class SearchIntent(Enum):
    """검색 의도"""
    INFORMATIONAL = "informational"  # 정보 탐색
    NAVIGATIONAL = "navigational"    # 특정 사이트 찾기
    TRANSACTIONAL = "transactional"  # 구매 의도
    COMMERCIAL = "commercial"        # 구매 전 조사


@dataclass
class Keyword:
    """키워드 정보"""
    keyword: str
    search_volume: int = 0              # 월간 검색량
    competition: float = 0.0            # 경쟁도 (0-1)
    difficulty: KeywordDifficulty = KeywordDifficulty.MEDIUM
    intent: SearchIntent = SearchIntent.INFORMATIONAL
    cpc: float = 0.0                    # 클릭당 비용 (광고 단가)
    trend: str = "stable"               # 트렌드 (rising, stable, declining)

    @property
    def score(self) -> float:
        """키워드 점수 계산 (검색량 대비 경쟁도)"""
        if self.competition == 0:
            return self.search_volume
        return self.search_volume / (self.competition * 100 + 1)


@dataclass
class RelatedKeyword:
    """연관 키워드"""
    keyword: str
    relation_type: str  # "similar", "long_tail", "question", "trending"
    search_volume: int = 0
    relevance_score: float = 0.0


@dataclass
class KeywordAnalysis:
    """키워드 분석 결과"""
    main_keyword: str
    blog_domain: str
    analyzed_at: datetime = field(default_factory=datetime.now)

    # 기본 분석
    keyword_info: Optional[Keyword] = None

    # 연관 키워드
    related_keywords: List[RelatedKeyword] = field(default_factory=list)
    long_tail_keywords: List[RelatedKeyword] = field(default_factory=list)
    question_keywords: List[RelatedKeyword] = field(default_factory=list)

    # 추천
    recommended_keywords: List[str] = field(default_factory=list)
    avoid_keywords: List[str] = field(default_factory=list)

    # SEO 점수
    seo_score: float = 0.0
    opportunity_score: float = 0.0  # 노출 기회 점수

    # AI 분석 코멘트
    ai_analysis: str = ""
    ai_recommendations: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """딕셔너리로 변환"""
        return {
            "main_keyword": self.main_keyword,
            "blog_domain": self.blog_domain,
            "analyzed_at": self.analyzed_at.isoformat(),
            "keyword_info": {
                "search_volume": self.keyword_info.search_volume if self.keyword_info else 0,
                "competition": self.keyword_info.competition if self.keyword_info else 0,
                "difficulty": self.keyword_info.difficulty.value if self.keyword_info else "medium",
                "intent": self.keyword_info.intent.value if self.keyword_info else "informational",
                "score": self.keyword_info.score if self.keyword_info else 0,
            },
            "related_keywords": [
                {"keyword": k.keyword, "type": k.relation_type, "volume": k.search_volume}
                for k in self.related_keywords
            ],
            "long_tail_keywords": [
                {"keyword": k.keyword, "volume": k.search_volume}
                for k in self.long_tail_keywords
            ],
            "question_keywords": [
                {"keyword": k.keyword, "volume": k.search_volume}
                for k in self.question_keywords
            ],
            "recommended_keywords": self.recommended_keywords,
            "seo_score": self.seo_score,
            "opportunity_score": self.opportunity_score,
            "ai_analysis": self.ai_analysis,
            "ai_recommendations": self.ai_recommendations,
        }
