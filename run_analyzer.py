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


# ========== 똑똑한 판단기 ==========

async def judge_blog(db_path: str, site_id: int):
    """블로그 판단 - 뭘 쓸지 결정"""
    from blog_analyzer.judge import ContentJudge

    print(f"\n🧠 똑똑한 판단기 실행")
    print(f"📂 DB: {db_path}")
    print(f"🆔 블로그 ID: {site_id}")
    print("-" * 50)

    judge = ContentJudge(db_path=db_path)
    rec = await judge.judge(site_id=site_id)

    print(f"\n✅ 판단 완료!")
    print(f"\n📝 블로그: {rec.blog_name} ({rec.blog_domain})")
    print(f"🎯 주제: {rec.blog_topic}")

    print(f"\n📌 이 글을 쓰세요:")
    print(f"  제목: {rec.title}")
    print(f"  키워드: {rec.keyword}")
    print(f"  유형: {rec.content_type}")
    print(f"  글자수: {rec.word_count:,}자")
    print(f"  이미지: {rec.image_count}개")

    print(f"\n📊 우선순위 점수: {rec.priority_score:.1f}/100")
    print(f"📋 판단 근거: {rec.reason}")

    print(f"\n🔤 필수 포함 키워드:")
    for kw in rec.must_include_keywords:
        print(f"  - {kw}")

    print(f"\n📐 글 구조:")
    for s in rec.structure:
        print(f"  [{s['tag']}] {s['content']}")

    print(f"\n🖼️ 이미지 프롬프트:")
    for i, prompt in enumerate(rec.image_prompts, 1):
        print(f"  {i}. {prompt}")

    # LLM 프롬프트 저장
    prompt_file = f"llm_prompt_{site_id}.txt"
    with open(prompt_file, "w", encoding="utf-8") as f:
        f.write(rec.to_llm_prompt())
    print(f"\n💾 LLM 프롬프트 저장: {prompt_file}")


async def judge_all(db_path: str):
    """모든 블로그 판단"""
    from blog_analyzer.judge import ContentJudge

    print(f"\n🧠 전체 블로그 판단 시작")
    print(f"📂 DB: {db_path}")
    print("-" * 50)

    judge = ContentJudge(db_path=db_path)
    recommendations = await judge.judge_all_blogs()

    print(f"\n✅ {len(recommendations)}개 블로그 판단 완료!\n")

    print(f"{'순위':<4} {'점수':<6} {'블로그':<25} {'키워드':<20} {'제목'}")
    print("-" * 100)

    # 우선순위 순 정렬
    sorted_recs = sorted(recommendations, key=lambda r: r.priority_score, reverse=True)

    for i, rec in enumerate(sorted_recs, 1):
        title_short = rec.title[:30] + "..." if len(rec.title) > 30 else rec.title
        print(f"{i:<4} {rec.priority_score:<6.1f} {rec.blog_domain:<25} {rec.keyword:<20} {title_short}")

    # JSON 저장
    import json
    output_file = "judge_results.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump([rec.to_dict() for rec in sorted_recs], f, ensure_ascii=False, indent=2)
    print(f"\n💾 결과 저장: {output_file}")


def analyze_db(db_path: str, site_id: int):
    """DB 분석"""
    from blog_analyzer.judge import DBAnalyzer

    print(f"\n📊 DB 분석")
    print(f"📂 DB: {db_path}")
    print(f"🆔 블로그 ID: {site_id}")
    print("-" * 50)

    with DBAnalyzer(db_path) as analyzer:
        data = analyzer.analyze_blog_for_content(site_id)

    blog = data.get('blog', {})
    stats = data.get('stats', {})

    print(f"\n📝 블로그: {blog.get('name')} ({blog.get('url')})")
    print(f"🎯 주제: {blog.get('topic')}")

    print(f"\n📈 통계:")
    print(f"  - 총 글 수: {stats.get('total_posts', 0):,}개")
    print(f"  - 최근 30일: {stats.get('recent_posts', 0)}개")
    print(f"  - 마지막 글: {stats.get('last_post_date', 'N/A')}")

    print(f"\n🔤 기존 키워드 (상위 10개):")
    for kw in data.get('existing_keywords', [])[:10]:
        print(f"  - {kw}")

    print(f"\n💡 추천 키워드 (우선순위):")
    for kw in data.get('priority_keywords', [])[:5]:
        print(f"  - {kw['keyword']} (검색량: {kw['volume']}, 경쟁: {kw['difficulty']})")

    print(f"\n🕳️ 콘텐츠 갭 (다른 블로그에 있는데 내 블로그에 없는 주제):")
    for gap in data.get('content_gaps', [])[:5]:
        print(f"  - {' '.join(gap.get('keywords', []))}")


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

🧠 똑똑한 판단기 (EMPIRE DB 연동):
  python run_analyzer.py judge -d /path/to/empire.db -s 1    # 특정 블로그 판단
  python run_analyzer.py judge-all -d /path/to/empire.db     # 전체 블로그 판단
  python run_analyzer.py db-stats -d /path/to/empire.db -s 1 # DB 분석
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

    # ========== 똑똑한 판단기 명령어 ==========

    # 단일 블로그 판단
    judge_parser = subparsers.add_parser("judge", help="🧠 블로그 판단 - 뭘 쓸지 결정")
    judge_parser.add_argument("-d", "--db", required=True, help="EMPIRE DB 파일 경로")
    judge_parser.add_argument("-s", "--site-id", type=int, required=True, help="블로그 site_id")

    # 전체 블로그 판단
    judge_all_parser = subparsers.add_parser("judge-all", help="🧠 전체 블로그 판단")
    judge_all_parser.add_argument("-d", "--db", required=True, help="EMPIRE DB 파일 경로")

    # DB 분석
    db_stats_parser = subparsers.add_parser("db-stats", help="📊 DB 분석")
    db_stats_parser.add_argument("-d", "--db", required=True, help="EMPIRE DB 파일 경로")
    db_stats_parser.add_argument("-s", "--site-id", type=int, required=True, help="블로그 site_id")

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
    # 똑똑한 판단기
    elif args.command == "judge":
        asyncio.run(judge_blog(args.db, args.site_id))
    elif args.command == "judge-all":
        asyncio.run(judge_all(args.db))
    elif args.command == "db-stats":
        analyze_db(args.db, args.site_id)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
