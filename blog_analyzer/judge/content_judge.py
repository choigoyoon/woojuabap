"""
똑똑한 판단기 (Content Judge)
- DB 분석 + SERP 분석 → "이 글 써라" 결정
- 로컬 LLM용 프롬프트 형식으로 출력
"""

import asyncio
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime
import logging

from .db_analyzer import DBAnalyzer
from blog_analyzer.analyzers.serp_analyzer import SerpAnalyzer
from blog_analyzer.analyzers.content_analyzer import ContentAnalyzer

logger = logging.getLogger(__name__)


@dataclass
class ContentRecommendation:
    """콘텐츠 작성 추천 - 로컬 LLM에 전달할 형식"""

    # 타겟 블로그
    blog_domain: str
    blog_name: str
    blog_topic: str

    # 뭘 쓸지
    keyword: str
    title: str
    title_alternatives: List[str] = field(default_factory=list)

    # 어떻게 쓸지
    content_type: str = "리스트형"  # 리스트형, 가이드형, 리뷰형, 비교형
    structure: List[Dict[str, str]] = field(default_factory=list)
    word_count: int = 2500
    image_count: int = 7

    # SEO 가이드
    must_include_keywords: List[str] = field(default_factory=list)
    keyword_density: float = 1.5
    meta_description: str = ""

    # 이미지 프롬프트 (로컬 LLM 이미지 생성용)
    image_prompts: List[str] = field(default_factory=list)

    # 판단 근거
    reason: str = ""
    priority_score: float = 0.0
    serp_insights: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_llm_prompt(self) -> str:
        """로컬 LLM용 프롬프트 생성"""
        structure_text = "\n".join([
            f"  - [{s.get('tag', 'p')}] {s.get('content', '')}"
            for s in self.structure
        ])

        prompt = f"""# 블로그 글 작성 요청

## 블로그 정보
- 도메인: {self.blog_domain}
- 주제: {self.blog_topic}

## 작성할 글
- 제목: {self.title}
- 키워드: {self.keyword}
- 유형: {self.content_type}

## 글 구조
{structure_text}

## SEO 요구사항
- 글자수: {self.word_count}자 이상
- 키워드 밀도: {self.keyword_density}%
- 필수 포함 키워드: {', '.join(self.must_include_keywords)}
- 메타 설명: {self.meta_description}

## 이미지 요구사항
- 이미지 개수: {self.image_count}개
- 이미지 프롬프트:
{chr(10).join([f'  {i+1}. {p}' for i, p in enumerate(self.image_prompts)])}

## 주의사항
- 첫 문단에 키워드 자연스럽게 포함
- H2, H3 태그로 구조화
- 이미지 alt 텍스트에 키워드 포함
- FAQ 섹션 추가 (구글 검색 최적화)
"""
        return prompt

    def to_json(self) -> str:
        """JSON 형식 출력"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


class ContentJudge:
    """
    똑똑한 판단기

    역할:
    1. DB에서 블로그 현황 분석
    2. SERP에서 노출 패턴 분석
    3. "이 글 써라" 결정
    4. 로컬 LLM용 프롬프트 생성
    """

    def __init__(self, db_path: str = None):
        self.db_path = db_path
        self.db_analyzer = None
        self.serp_analyzer = None
        self.content_analyzer = None

    async def judge(self, site_id: int = None, blog_url: str = None) -> ContentRecommendation:
        """
        판단 실행 - 이 블로그에 뭘 쓸지 결정

        Args:
            site_id: 블로그 ID
            blog_url: 블로그 URL (site_id 없을 때)

        Returns:
            ContentRecommendation: 작성 추천
        """
        # 1. DB 분석
        db_data = self._analyze_db(site_id, blog_url)

        if not db_data:
            raise ValueError("블로그 분석 실패")

        # 2. 최적 키워드 선택
        best_keyword = self._select_best_keyword(db_data)

        if not best_keyword:
            raise ValueError("추천할 키워드가 없습니다")

        # 3. SERP 분석
        serp_data = await self._analyze_serp(best_keyword['keyword'])

        # 4. 추천 생성
        recommendation = self._generate_recommendation(
            db_data, best_keyword, serp_data
        )

        return recommendation

    async def judge_all_blogs(self) -> List[ContentRecommendation]:
        """모든 블로그에 대해 판단"""
        recommendations = []

        with DBAnalyzer(self.db_path) as analyzer:
            blogs = analyzer.get_all_blogs()

        for blog in blogs:
            try:
                rec = await self.judge(site_id=blog['id'])
                recommendations.append(rec)
            except Exception as e:
                logger.warning(f"블로그 {blog['url']} 분석 실패: {e}")

        return recommendations

    def _analyze_db(self, site_id: int = None, blog_url: str = None) -> Dict[str, Any]:
        """DB 분석"""
        with DBAnalyzer(self.db_path) as analyzer:
            if site_id:
                return analyzer.analyze_blog_for_content(site_id)
            elif blog_url:
                # URL로 site_id 찾기
                blogs = analyzer.get_all_blogs()
                for blog in blogs:
                    if blog_url in blog['url']:
                        return analyzer.analyze_blog_for_content(blog['id'])
        return None

    def _select_best_keyword(self, db_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """최적 키워드 선택"""
        priority_keywords = db_data.get('priority_keywords', [])
        content_gaps = db_data.get('content_gaps', [])

        # 우선순위 1: 검색량 높고 경쟁 낮은 키워드
        if priority_keywords:
            best = priority_keywords[0]
            return {
                'keyword': best['keyword'],
                'volume': best['volume'],
                'difficulty': best['difficulty'],
                'source': 'priority_keyword',
            }

        # 우선순위 2: 콘텐츠 갭에서 추출
        if content_gaps:
            gap = content_gaps[0]
            keyword = ' '.join(gap.get('keywords', [])[:2])
            return {
                'keyword': keyword,
                'volume': 0,
                'difficulty': 0,
                'source': 'content_gap',
            }

        # 우선순위 3: 블로그 주제 기반 기본 키워드
        topic = db_data.get('blog', {}).get('topic', '')
        if topic:
            topic_words = topic.split(',')[0].strip() if ',' in topic else topic.split()[0]
            return {
                'keyword': f"{topic_words} 추천",
                'volume': 0,
                'difficulty': 0,
                'source': 'topic_based',
            }

        return None

    async def _analyze_serp(self, keyword: str) -> Dict[str, Any]:
        """SERP 분석"""
        try:
            async with SerpAnalyzer() as analyzer:
                pattern = await analyzer.analyze_serp_pattern(keyword, "naver")
                return {
                    'avg_title_length': pattern.avg_title_length,
                    'title_patterns': pattern.title_patterns,
                    'common_words': pattern.common_title_words,
                    'content_types': pattern.content_types,
                    'insights': pattern.insights,
                }
        except Exception as e:
            logger.warning(f"SERP 분석 실패: {e}")
            return {}

    def _generate_recommendation(
        self,
        db_data: Dict[str, Any],
        keyword_data: Dict[str, Any],
        serp_data: Dict[str, Any],
    ) -> ContentRecommendation:
        """추천 생성"""
        blog = db_data.get('blog', {})
        keyword = keyword_data['keyword']

        # 콘텐츠 타입 결정
        content_type = self._determine_content_type(keyword, serp_data)

        # 제목 생성
        titles = self._generate_titles(keyword, content_type, serp_data)

        # 구조 생성
        structure = self._generate_structure(keyword, content_type)

        # 이미지 프롬프트 생성
        image_prompts = self._generate_image_prompts(keyword, blog.get('topic', ''))

        # 필수 키워드
        must_include = self._extract_must_include_keywords(keyword, serp_data)

        # 우선순위 점수
        priority_score = self._calculate_priority(keyword_data, db_data)

        return ContentRecommendation(
            blog_domain=blog.get('url', ''),
            blog_name=blog.get('name', ''),
            blog_topic=blog.get('topic', ''),
            keyword=keyword,
            title=titles[0] if titles else f"{keyword} 완벽 가이드",
            title_alternatives=titles[1:] if len(titles) > 1 else [],
            content_type=content_type,
            structure=structure,
            word_count=self._determine_word_count(serp_data),
            image_count=7,
            must_include_keywords=must_include,
            keyword_density=1.5,
            meta_description=f"{keyword}에 대한 완벽 가이드. 전문가가 추천하는 {keyword} 정보를 확인하세요.",
            image_prompts=image_prompts,
            reason=f"키워드 '{keyword}' - 검색량 {keyword_data.get('volume', 0)}, 경쟁도 {keyword_data.get('difficulty', 0)}",
            priority_score=priority_score,
            serp_insights=serp_data.get('insights', []),
        )

    def _determine_content_type(self, keyword: str, serp_data: Dict) -> str:
        """콘텐츠 타입 결정"""
        keyword_lower = keyword.lower()

        # 키워드 패턴으로 판단
        if any(w in keyword_lower for w in ['추천', '순위', 'top', 'best', '비교']):
            return "리스트형"
        elif any(w in keyword_lower for w in ['방법', '하는법', '가이드', '따라']):
            return "가이드형"
        elif any(w in keyword_lower for w in ['후기', '리뷰', '사용']):
            return "리뷰형"
        elif any(w in keyword_lower for w in ['vs', '차이', '비교']):
            return "비교형"

        # SERP 데이터로 판단
        content_types = serp_data.get('content_types', {})
        if content_types:
            top_type = max(content_types.items(), key=lambda x: x[1])
            return top_type[0]

        return "리스트형"  # 기본값

    def _generate_titles(self, keyword: str, content_type: str, serp_data: Dict) -> List[str]:
        """제목 생성"""
        year = datetime.now().year
        titles = []

        if content_type == "리스트형":
            titles = [
                f"[{year}] {keyword} 추천 TOP 10 - 전문가 엄선",
                f"{keyword} 베스트 5 - 꼭 알아야 할 정보",
                f"가성비 {keyword} 순위 - 완벽 비교 분석",
            ]
        elif content_type == "가이드형":
            titles = [
                f"{keyword} 완벽 가이드 - 초보자도 쉽게",
                f"[{year}] {keyword} 방법 A to Z",
                f"{keyword} 총정리 - 전문가 꿀팁 포함",
            ]
        elif content_type == "리뷰형":
            titles = [
                f"{keyword} 솔직 후기 - 장단점 총정리",
                f"[실사용] {keyword} 리뷰 - 구매 전 필독",
                f"{keyword} 경험담 - 돈 아끼는 선택법",
            ]
        elif content_type == "비교형":
            titles = [
                f"{keyword} 비교 분석 - 뭐가 좋을까?",
                f"[{year}] {keyword} 차이점 완벽 정리",
                f"{keyword} VS 비교 - 현명한 선택 가이드",
            ]

        # SERP 공통 단어 반영
        common_words = serp_data.get('common_words', [])
        if common_words and len(titles) > 0:
            for word in common_words[:2]:
                if word not in titles[0]:
                    titles.append(f"{keyword} {word} - {year}년 완벽 가이드")

        return titles[:5]

    def _generate_structure(self, keyword: str, content_type: str) -> List[Dict[str, str]]:
        """글 구조 생성"""
        if content_type == "리스트형":
            return [
                {"tag": "intro", "content": f"{keyword} 소개 및 선정 기준 (150자)"},
                {"tag": "H2", "content": f"{keyword} 선택 시 고려사항"},
                {"tag": "H2", "content": f"{keyword} TOP 10 (각 항목 H3로)"},
                {"tag": "H2", "content": f"{keyword} 비교표"},
                {"tag": "H2", "content": "자주 묻는 질문 (FAQ)"},
                {"tag": "conclusion", "content": "결론 및 추천 요약"},
            ]
        elif content_type == "가이드형":
            return [
                {"tag": "intro", "content": f"{keyword}란? (정의 및 중요성)"},
                {"tag": "H2", "content": f"{keyword} 준비물/필요한 것"},
                {"tag": "H2", "content": f"{keyword} 단계별 방법 (Step 1~5)"},
                {"tag": "H2", "content": f"{keyword} 주의사항"},
                {"tag": "H2", "content": f"{keyword} 꿀팁"},
                {"tag": "H2", "content": "자주 묻는 질문 (FAQ)"},
                {"tag": "conclusion", "content": "마무리 및 핵심 정리"},
            ]
        elif content_type == "리뷰형":
            return [
                {"tag": "intro", "content": "리뷰 배경 및 사용 기간"},
                {"tag": "H2", "content": f"{keyword} 기본 정보/스펙"},
                {"tag": "H2", "content": "장점 (3~5가지)"},
                {"tag": "H2", "content": "단점 (2~3가지)"},
                {"tag": "H2", "content": "실사용 후기"},
                {"tag": "H2", "content": "추천 대상"},
                {"tag": "H2", "content": "자주 묻는 질문 (FAQ)"},
                {"tag": "conclusion", "content": "총평 및 평점"},
            ]
        else:  # 비교형
            return [
                {"tag": "intro", "content": "비교 대상 소개"},
                {"tag": "H2", "content": "A vs B 핵심 차이점"},
                {"tag": "H2", "content": "상세 비교표"},
                {"tag": "H2", "content": "상황별 추천"},
                {"tag": "H2", "content": "자주 묻는 질문 (FAQ)"},
                {"tag": "conclusion", "content": "결론 - 뭘 선택할까?"},
            ]

    def _generate_image_prompts(self, keyword: str, topic: str) -> List[str]:
        """이미지 프롬프트 생성"""
        prompts = [
            f"{keyword} 대표 이미지, 고품질, 밝은 조명",
            f"{keyword} 사용 장면, 자연스러운 모습",
            f"{keyword} 비교 인포그래픽",
            f"{keyword} 상세 특징 클로즈업",
            f"{keyword} 사용자 후기 이미지",
            f"{keyword} 추천 배너 이미지",
            f"{keyword} FAQ 아이콘 이미지",
        ]
        return prompts

    def _extract_must_include_keywords(self, keyword: str, serp_data: Dict) -> List[str]:
        """필수 포함 키워드 추출"""
        must_include = [keyword]

        # 연관 키워드 추가
        common_words = serp_data.get('common_words', [])
        for word in common_words[:5]:
            if word not in must_include and len(word) >= 2:
                must_include.append(word)

        # 기본 추가
        year = str(datetime.now().year)
        if year not in must_include:
            must_include.append(year)

        return must_include[:10]

    def _determine_word_count(self, serp_data: Dict) -> int:
        """권장 글자수 결정"""
        # SERP 분석 기반 (없으면 기본값)
        avg_word_count = serp_data.get('avg_word_count', 0)
        if avg_word_count > 0:
            return max(int(avg_word_count * 1.2), 2000)  # 경쟁사보다 20% 더
        return 2500

    def _calculate_priority(self, keyword_data: Dict, db_data: Dict) -> float:
        """우선순위 점수 계산"""
        score = 50.0  # 기본

        # 검색량 반영
        volume = keyword_data.get('volume', 0)
        score += min(volume / 100, 30)  # 최대 30점

        # 경쟁도 반영 (낮을수록 좋음)
        difficulty = keyword_data.get('difficulty', 50)
        score += max(20 - difficulty / 5, 0)  # 최대 20점

        return min(score, 100)


# 편의 함수
async def get_content_recommendation(
    db_path: str,
    site_id: int = None,
    blog_url: str = None,
) -> ContentRecommendation:
    """콘텐츠 추천 받기"""
    judge = ContentJudge(db_path=db_path)
    return await judge.judge(site_id=site_id, blog_url=blog_url)


async def get_all_recommendations(db_path: str) -> List[ContentRecommendation]:
    """모든 블로그 추천 받기"""
    judge = ContentJudge(db_path=db_path)
    return await judge.judge_all_blogs()
