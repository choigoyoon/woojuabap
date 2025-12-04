"""
DB 분석기 - EMPIRE DB에서 데이터 분석
"""

import sqlite3
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import Counter
import re
import logging

logger = logging.getLogger(__name__)


@dataclass
class BlogStats:
    """블로그 통계"""
    site_id: int
    name: str
    url: str
    topic: str
    total_posts: int = 0
    recent_posts: int = 0  # 최근 30일
    last_post_date: Optional[str] = None
    top_keywords: List[str] = field(default_factory=list)
    missing_keywords: List[str] = field(default_factory=list)
    content_gaps: List[str] = field(default_factory=list)


@dataclass
class KeywordInfo:
    """키워드 정보"""
    keyword: str
    volume: int = 0
    difficulty: int = 0
    status: str = "new"
    quality_score: int = 0
    competition_level: str = ""
    used_in_blogs: List[str] = field(default_factory=list)
    unused_in_blogs: List[str] = field(default_factory=list)


class DBAnalyzer:
    """EMPIRE DB 분석기"""

    def __init__(self, db_path: str = None):
        """
        Args:
            db_path: SQLite DB 파일 경로
                     환경변수 EMPIRE_DB_PATH로도 설정 가능
        """
        self.db_path = db_path or os.getenv("EMPIRE_DB_PATH", "empire.db")
        self.conn = None

    def connect(self):
        """DB 연결"""
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(f"DB 파일을 찾을 수 없습니다: {self.db_path}")
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row

    def close(self):
        """DB 연결 종료"""
        if self.conn:
            self.conn.close()

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    # ========== 블로그 분석 ==========

    def get_all_blogs(self) -> List[Dict[str, Any]]:
        """모든 블로그 목록"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT id, name, url, topic, is_active
            FROM wordpress_sites
            WHERE is_active = 1
        """)
        return [dict(row) for row in cursor.fetchall()]

    def get_blog_stats(self, site_id: int = None, url: str = None) -> BlogStats:
        """블로그 통계 분석"""
        cursor = self.conn.cursor()

        # 블로그 정보 가져오기
        if site_id:
            cursor.execute("SELECT * FROM wordpress_sites WHERE id = ?", (site_id,))
        elif url:
            cursor.execute("SELECT * FROM wordpress_sites WHERE url LIKE ?", (f"%{url}%",))
        else:
            raise ValueError("site_id 또는 url 필요")

        blog = cursor.fetchone()
        if not blog:
            raise ValueError("블로그를 찾을 수 없습니다")

        stats = BlogStats(
            site_id=blog['id'],
            name=blog['name'],
            url=blog['url'],
            topic=blog['topic'] or "",
        )

        # 글 통계
        site_identifier = blog['url'] or blog['name']

        cursor.execute("""
            SELECT COUNT(*) as total,
                   MAX(created_at) as last_date
            FROM contents
            WHERE site LIKE ? OR site_id = ?
        """, (f"%{site_identifier}%", str(blog['id'])))

        result = cursor.fetchone()
        stats.total_posts = result['total'] or 0
        stats.last_post_date = result['last_date']

        # 최근 30일 글 수
        thirty_days_ago = (datetime.now() - timedelta(days=30)).timestamp()
        cursor.execute("""
            SELECT COUNT(*) as recent
            FROM contents
            WHERE (site LIKE ? OR site_id = ?)
            AND created_at > ?
        """, (f"%{site_identifier}%", str(blog['id']), thirty_days_ago))

        stats.recent_posts = cursor.fetchone()['recent'] or 0

        # 이 블로그에서 사용한 키워드 분석
        stats.top_keywords = self._extract_blog_keywords(site_identifier)

        return stats

    def _extract_blog_keywords(self, site_identifier: str, limit: int = 20) -> List[str]:
        """블로그 글에서 키워드 추출"""
        cursor = self.conn.cursor()

        cursor.execute("""
            SELECT title FROM contents
            WHERE site LIKE ? OR site_id = ?
            ORDER BY created_at DESC
            LIMIT 500
        """, (f"%{site_identifier}%", site_identifier))

        titles = [row['title'] for row in cursor.fetchall() if row['title']]

        # 제목에서 키워드 추출 (간단한 방식)
        all_words = []
        for title in titles:
            # 한글, 영어 단어 추출
            words = re.findall(r'[가-힣]{2,}|[a-zA-Z]{3,}', title)
            all_words.extend(words)

        # 빈도수 계산
        word_counts = Counter(all_words)

        # 불용어 제거
        stopwords = {'있는', '없는', '하는', '되는', '이런', '저런', '그런', '모든', '가장'}
        filtered = [(w, c) for w, c in word_counts.most_common(limit * 2)
                    if w not in stopwords and len(w) >= 2]

        return [w for w, c in filtered[:limit]]

    # ========== 키워드 분석 ==========

    def get_all_keywords(self, status: str = None) -> List[KeywordInfo]:
        """모든 키워드 목록"""
        cursor = self.conn.cursor()

        if status:
            cursor.execute("""
                SELECT * FROM keywords WHERE status = ?
                ORDER BY volume DESC, quality_score DESC
            """, (status,))
        else:
            cursor.execute("""
                SELECT * FROM keywords
                ORDER BY volume DESC, quality_score DESC
            """)

        keywords = []
        for row in cursor.fetchall():
            kw = KeywordInfo(
                keyword=row['keyword'],
                volume=row['volume'] or 0,
                difficulty=row['difficulty'] or 0,
                status=row['status'] or 'new',
                quality_score=row['quality_score'] or 0,
                competition_level=row['competition_level'] or '',
            )
            keywords.append(kw)

        return keywords

    def get_unused_keywords_for_blog(self, site_id: int) -> List[KeywordInfo]:
        """특정 블로그에서 아직 사용하지 않은 키워드"""
        cursor = self.conn.cursor()

        # 블로그 정보
        cursor.execute("SELECT * FROM wordpress_sites WHERE id = ?", (site_id,))
        blog = cursor.fetchone()
        if not blog:
            return []

        site_identifier = blog['url'] or blog['name']
        topic = blog['topic'] or ""

        # 이 블로그의 기존 글 제목들
        cursor.execute("""
            SELECT title FROM contents
            WHERE site LIKE ? OR site_id = ?
        """, (f"%{site_identifier}%", str(site_id)))

        existing_titles = " ".join([row['title'] or '' for row in cursor.fetchall()]).lower()

        # 모든 키워드 중 사용 안 한 것 찾기
        all_keywords = self.get_all_keywords()
        unused = []

        for kw in all_keywords:
            keyword_lower = kw.keyword.lower()
            # 제목에 이 키워드가 없으면 unused
            if keyword_lower not in existing_titles:
                # 블로그 주제와 관련성 체크 (간단한 방식)
                if self._is_keyword_relevant(kw.keyword, topic):
                    unused.append(kw)

        return unused

    def _is_keyword_relevant(self, keyword: str, topic: str) -> bool:
        """키워드가 블로그 주제와 관련있는지"""
        if not topic:
            return True  # 주제 없으면 모두 허용

        keyword_lower = keyword.lower()
        topic_lower = topic.lower()

        # 주제 키워드 추출
        topic_words = set(re.findall(r'[가-힣]{2,}|[a-zA-Z]{3,}', topic_lower))
        keyword_words = set(re.findall(r'[가-힣]{2,}|[a-zA-Z]{3,}', keyword_lower))

        # 겹치는 단어가 있으면 관련있음
        if topic_words & keyword_words:
            return True

        # 주제별 연관 키워드 매핑 (확장 가능)
        topic_mappings = {
            '시니어': ['노인', '어르신', '중장년', '실버', '노후', '건강', '100세'],
            '쇼핑': ['구매', '할인', '가성비', '추천', '리뷰', '비교'],
            '전자': ['가전', '스마트', 'IT', '디지털', '컴퓨터'],
            '여행': ['관광', '호텔', '항공', '숙소', '맛집'],
            '건강': ['운동', '다이어트', '영양', '피트니스', '웰빙'],
            '청년': ['20대', '30대', '취업', '지원금', '정책'],
        }

        for topic_key, related_words in topic_mappings.items():
            if topic_key in topic_lower:
                if any(rw in keyword_lower for rw in related_words):
                    return True

        return False

    # ========== 콘텐츠 갭 분석 ==========

    def find_content_gaps(self, site_id: int) -> List[Dict[str, Any]]:
        """콘텐츠 갭 찾기 - 이 블로그에 없는 주제"""
        cursor = self.conn.cursor()

        # 블로그 정보
        cursor.execute("SELECT * FROM wordpress_sites WHERE id = ?", (site_id,))
        blog = cursor.fetchone()
        if not blog:
            return []

        topic = blog['topic'] or ""

        # 같은 주제 블로그들의 인기 글 분석
        cursor.execute("""
            SELECT title, site FROM contents
            WHERE status = 'published'
            ORDER BY created_at DESC
            LIMIT 1000
        """)

        all_titles = [row['title'] for row in cursor.fetchall() if row['title']]

        # 이 블로그에 없는 패턴 찾기
        site_identifier = blog['url'] or blog['name']
        cursor.execute("""
            SELECT title FROM contents
            WHERE site LIKE ? OR site_id = ?
        """, (f"%{site_identifier}%", str(site_id)))

        my_titles = " ".join([row['title'] or '' for row in cursor.fetchall()]).lower()

        # 다른 블로그에 있는데 내 블로그에 없는 키워드 패턴
        gaps = []
        patterns = ['추천', '비교', '순위', 'TOP', '방법', '가이드', '후기', '리뷰']

        topic_words = re.findall(r'[가-힣]{2,}', topic)

        for title in all_titles[:500]:
            title_lower = title.lower()
            # 패턴 매칭
            for pattern in patterns:
                if pattern.lower() in title_lower:
                    # 내 블로그에 비슷한 글 없으면
                    key_parts = re.findall(r'[가-힣]{2,}', title)[:3]
                    key_str = ' '.join(key_parts).lower()

                    if key_str and key_str not in my_titles:
                        # 주제 관련성 체크
                        if any(tw in title for tw in topic_words) or not topic_words:
                            gaps.append({
                                'title_pattern': title,
                                'pattern_type': pattern,
                                'keywords': key_parts,
                            })
                            break

        # 중복 제거
        seen = set()
        unique_gaps = []
        for gap in gaps:
            key = tuple(gap['keywords'])
            if key not in seen:
                seen.add(key)
                unique_gaps.append(gap)

        return unique_gaps[:20]

    # ========== 종합 분석 ==========

    def analyze_blog_for_content(self, site_id: int) -> Dict[str, Any]:
        """블로그 종합 분석 - 뭘 쓸지 판단 데이터"""
        stats = self.get_blog_stats(site_id=site_id)
        unused_keywords = self.get_unused_keywords_for_blog(site_id)
        content_gaps = self.find_content_gaps(site_id)

        # 우선순위 키워드 (검색량 높고 경쟁 낮은)
        priority_keywords = sorted(
            unused_keywords,
            key=lambda k: (k.volume or 0) - (k.difficulty or 0) * 100,
            reverse=True
        )[:10]

        return {
            'blog': {
                'id': stats.site_id,
                'name': stats.name,
                'url': stats.url,
                'topic': stats.topic,
            },
            'stats': {
                'total_posts': stats.total_posts,
                'recent_posts': stats.recent_posts,
                'last_post_date': stats.last_post_date,
            },
            'existing_keywords': stats.top_keywords,
            'priority_keywords': [
                {
                    'keyword': k.keyword,
                    'volume': k.volume,
                    'difficulty': k.difficulty,
                    'score': (k.volume or 0) - (k.difficulty or 0) * 100,
                }
                for k in priority_keywords
            ],
            'content_gaps': content_gaps[:10],
            'total_unused_keywords': len(unused_keywords),
        }
