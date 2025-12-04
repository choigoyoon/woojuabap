#!/usr/bin/env python3
"""블로그 키워드 분석기 실행 스크립트"""

import argparse
import asyncio
import sys
import os

# 프로젝트 루트를 Python 경로에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run_api_server(host: str = "0.0.0.0", port: int = 8000):
    """API 서버 실행"""
    import uvicorn
    from blog_analyzer.api.main import app

    print(f"🚀 블로그 키워드 분석기 API 서버 시작")
    print(f"📍 http://{host}:{port}")
    print(f"📚 API 문서: http://{host}:{port}/docs")
    print("-" * 50)

    uvicorn.run(app, host=host, port=port)


async def analyze_keyword(keyword: str, blog_domain: str):
    """키워드 분석 실행"""
    from blog_analyzer.analyzers.keyword_analyzer import KeywordAnalyzer

    print(f"\n🔍 키워드 분석: '{keyword}'")
    print(f"📝 블로그: {blog_domain}")
    print("-" * 50)

    async with KeywordAnalyzer() as analyzer:
        result = await analyzer.analyze_keyword(keyword, blog_domain)

        print(f"\n📊 분석 결과:")
        print(f"  - SEO 점수: {result.seo_score:.1f}")
        print(f"  - 노출 기회 점수: {result.opportunity_score:.1f}")

        if result.keyword_info:
            print(f"\n📈 키워드 메트릭:")
            print(f"  - 추정 검색량: {result.keyword_info.search_volume:,}")
            print(f"  - 경쟁도: {result.keyword_info.competition:.2f}")
            print(f"  - 난이도: {result.keyword_info.difficulty.value}")

        if result.recommended_keywords:
            print(f"\n💡 추천 키워드:")
            for kw in result.recommended_keywords[:5]:
                print(f"  - {kw}")


async def analyze_serp(keyword: str, engine: str = "naver"):
    """SERP 분석 실행"""
    from blog_analyzer.analyzers.serp_analyzer import SerpAnalyzer

    print(f"\n🔍 SERP 분석: '{keyword}' ({engine})")
    print("-" * 50)

    async with SerpAnalyzer() as analyzer:
        pattern = await analyzer.analyze_serp_pattern(keyword, engine)

        print(f"\n📊 상위 노출 패턴:")
        print(f"  - 평균 제목 길이: {pattern.avg_title_length:.0f}자")

        if pattern.title_patterns:
            print(f"\n📝 제목 패턴:")
            for p in pattern.title_patterns:
                print(f"  - {p}")

        if pattern.common_title_words:
            print(f"\n🔤 자주 사용되는 단어:")
            print(f"  {', '.join(pattern.common_title_words[:10])}")

        if pattern.insights:
            print(f"\n💡 인사이트:")
            for insight in pattern.insights:
                print(f"  - {insight}")


def show_blogs():
    """블로그 목록 출력"""
    from blog_analyzer.models.blog import BLOG_CONFIGS

    print("\n📚 등록된 블로그 목록 (20개)")
    print("-" * 70)
    print(f"{'도메인':<30} {'이름':<15} {'카테고리':<15}")
    print("-" * 70)

    for domain, config in BLOG_CONFIGS.items():
        print(f"{domain:<30} {config['name']:<15} {config['category']:<15}")


def get_writing_guide(keyword: str, blog_domain: str):
    """글쓰기 가이드 출력"""
    from blog_analyzer.analyzers.content_analyzer import ContentAnalyzer

    analyzer = ContentAnalyzer()
    guide = analyzer.generate_writing_guide(keyword, blog_domain)

    print(f"\n✍️ 글쓰기 가이드: '{keyword}'")
    print("-" * 50)

    print(f"\n📌 추천 제목:")
    for title in guide.title_templates[:5]:
        print(f"  - {title}")

    print(f"\n📏 글자수 가이드:")
    print(f"  - 최소: {guide.min_word_count:,}자")
    print(f"  - 최적: {guide.optimal_word_count:,}자")
    print(f"  - 최대: {guide.max_word_count:,}자")

    print(f"\n📝 콘텐츠 구조:")
    for item in guide.content_outline:
        print(f"  [{item['tag']}] {item['content']}")
        print(f"       → {item['tip']}")


def main():
    parser = argparse.ArgumentParser(
        description="블로그 키워드 분석기",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  python run_analyzer.py server                              # API 서버 시작
  python run_analyzer.py keyword "아이폰" -b iphoneeshop.co.kr  # 키워드 분석
  python run_analyzer.py serp "여행 준비물"                   # SERP 분석
  python run_analyzer.py blogs                               # 블로그 목록
  python run_analyzer.py guide "청년 지원금" -b youngstreet.co.kr  # 글쓰기 가이드
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="명령어")

    # 서버 명령어
    server_parser = subparsers.add_parser("server", help="API 서버 시작")
    server_parser.add_argument("--host", default="0.0.0.0", help="호스트 (기본: 0.0.0.0)")
    server_parser.add_argument("--port", type=int, default=8000, help="포트 (기본: 8000)")

    # 키워드 분석 명령어
    keyword_parser = subparsers.add_parser("keyword", help="키워드 분석")
    keyword_parser.add_argument("keyword", help="분석할 키워드")
    keyword_parser.add_argument("-b", "--blog", required=True, help="블로그 도메인")

    # SERP 분석 명령어
    serp_parser = subparsers.add_parser("serp", help="SERP 분석")
    serp_parser.add_argument("keyword", help="분석할 키워드")
    serp_parser.add_argument("-e", "--engine", default="naver", choices=["naver", "google"])

    # 블로그 목록 명령어
    subparsers.add_parser("blogs", help="블로그 목록 보기")

    # 글쓰기 가이드 명령어
    guide_parser = subparsers.add_parser("guide", help="글쓰기 가이드")
    guide_parser.add_argument("keyword", help="키워드")
    guide_parser.add_argument("-b", "--blog", required=True, help="블로그 도메인")

    args = parser.parse_args()

    if args.command == "server":
        run_api_server(args.host, args.port)
    elif args.command == "keyword":
        asyncio.run(analyze_keyword(args.keyword, args.blog))
    elif args.command == "serp":
        asyncio.run(analyze_serp(args.keyword, args.engine))
    elif args.command == "blogs":
        show_blogs()
    elif args.command == "guide":
        get_writing_guide(args.keyword, args.blog)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
