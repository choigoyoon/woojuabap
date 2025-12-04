"""블로그 및 카테고리 모델"""

from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum


# 20개 블로그 도메인과 주제 매핑
BLOG_CONFIGS = {
    "100sesidae.com": {
        "name": "100세시대",
        "category": "시니어",
        "keywords": ["시니어 라이프", "중장년층", "노후 준비", "건강관리", "실버 용품", "은퇴 생활", "노인복지", "효도 선물", "100세 시대"],
    },
    "100wonmall.co.kr": {
        "name": "100원몰",
        "category": "쇼핑",
        "keywords": ["저가 쇼핑", "할인마트", "1+1", "반값 세일", "초특가", "알뜰 구매", "아울렛", "직구", "가성비 최고"],
    },
    "copycopycopy.co.kr": {
        "name": "카피카피카피",
        "category": "문구/사무",
        "keywords": ["문구", "사무용품", "학용품", "필기구", "노트", "다이어리", "사무기기", "프린터", "복사기", "오피스 용품"],
    },
    "electronicshop.co.kr": {
        "name": "일렉트로닉샵",
        "category": "전자제품",
        "keywords": ["전자제품", "가전제품", "컴퓨터", "노트북", "PC부품", "카메라", "스마트홈", "IoT기기", "TV", "냉장고", "세탁기"],
    },
    "everyshopping.co.kr": {
        "name": "에브리쇼핑",
        "category": "종합쇼핑",
        "keywords": ["종합 쇼핑 가이드", "생활용품", "가전제품", "패션", "뷰티", "홈인테리어", "일상생활 필수품", "소비재 리뷰", "가성비 제품 추천"],
    },
    "eyeshopping.kr": {
        "name": "아이쇼핑",
        "category": "패션/뷰티",
        "keywords": ["패션", "의류", "악세서리", "뷰티", "화장품", "스킨케어", "헤어케어", "메이크업", "향수", "스타일링"],
    },
    "foodmaket.com": {
        "name": "푸드마켓",
        "category": "음식/요리",
        "keywords": ["음식", "요리 레시피", "맛집 추천", "식재료", "건강식", "다이어트 식단", "요리 팁", "레스토랑 리뷰", "푸드 트렌드"],
    },
    "goodmaket.co.kr": {
        "name": "굿마켓",
        "category": "생활용품",
        "keywords": ["종합 마켓", "생필품", "일상용품", "식료품", "생활잡화", "주방용품", "욕실용품", "청소용품", "편의점 상품"],
    },
    "heavenshop.co.kr": {
        "name": "헤븐샵",
        "category": "종교용품",
        "keywords": ["종교용품", "교회용품", "성경", "기독교 서적", "찬양 음반", "십자가", "성물", "영성", "신앙생활", "묵상"],
    },
    "hiddenshop.co.kr": {
        "name": "히든샵",
        "category": "특가/발굴",
        "keywords": ["히든아이템", "숨은 명품", "가성비 제품", "신상품 발굴", "특별한 선물", "독특한 제품", "알뜰 쇼핑", "할인 정보"],
    },
    "icelink.kr": {
        "name": "아이스링크",
        "category": "IT/개발",
        "keywords": ["IT 기술", "프로그래밍", "코딩", "개발", "소프트웨어 엔지니어링", "네트워크", "서버", "데이터베이스", "클라우드"],
    },
    "iphoneeshop.co.kr": {
        "name": "아이폰이샵",
        "category": "애플",
        "keywords": ["아이폰", "애플 제품", "맥북", "아이패드", "애플워치", "에어팟", "iOS", "MacOS", "애플 악세서리", "애플 생태계"],
    },
    "mobileshop.kr": {
        "name": "모바일샵",
        "category": "모바일",
        "keywords": ["모바일", "스마트폰", "갤럭시", "아이폰", "태블릿", "휴대폰 악세서리", "케이스", "보호필름", "무선이어폰", "통신사 요금제"],
    },
    "no1shopping.co.kr": {
        "name": "넘버원쇼핑",
        "category": "베스트상품",
        "keywords": ["베스트 상품", "인기 제품", "판매 1위", "히트상품", "트렌디 아이템", "필수템", "추천템", "핫딜"],
    },
    "planperfect.co.kr": {
        "name": "플랜퍼펙트",
        "category": "여행",
        "keywords": ["여행 계획", "여행지 추천", "해외여행 가이드", "국내여행 명소", "항공권", "호텔 예약", "여행 팁", "관광지 정보", "여행 준비물"],
    },
    "programshoping.com": {
        "name": "프로그램쇼핑",
        "category": "소프트웨어",
        "keywords": ["소프트웨어", "프로그램 리뷰", "앱 추천", "개발도구", "생산성 툴", "업무 효율화", "코딩", "IT 솔루션", "클라우드 서비스"],
    },
    "shopnavi.co.kr": {
        "name": "샵내비",
        "category": "쇼핑가이드",
        "keywords": ["쇼핑 가이드", "제품 비교", "리뷰", "구매 팁", "가격 비교", "브랜드 분석", "소비자 리포트", "쇼핑 트렌드"],
    },
    "smart24shop.co.kr": {
        "name": "스마트24샵",
        "category": "스마트기기",
        "keywords": ["스마트기기", "웨어러블", "스마트워치", "스마트밴드", "블루투스 기기", "무선충전기", "스마트홈 가전", "IoT"],
    },
    "youngstreet.co.kr": {
        "name": "영스트리트",
        "category": "청년",
        "keywords": ["청년", "청년정책", "청년지원금", "청년취업", "청년주거", "청년금융", "청년창업", "20대 30대", "청년복지"],
    },
    "yourlifeguard.co.kr": {
        "name": "유어라이프가드",
        "category": "건강/웰빙",
        "keywords": ["건강", "웰빙", "피트니스", "다이어트", "영양제", "건강식품", "운동 가이드", "명상", "정신건강", "생활습관 개선"],
    },
}


@dataclass
class BlogCategory:
    """블로그 카테고리"""
    name: str
    description: str
    main_keywords: List[str] = field(default_factory=list)


@dataclass
class Blog:
    """블로그 정보"""
    domain: str
    name: str
    category: str
    keywords: List[str] = field(default_factory=list)

    @classmethod
    def from_domain(cls, domain: str) -> Optional["Blog"]:
        """도메인으로 블로그 정보 가져오기"""
        config = BLOG_CONFIGS.get(domain)
        if not config:
            return None
        return cls(
            domain=domain,
            name=config["name"],
            category=config["category"],
            keywords=config["keywords"],
        )

    @classmethod
    def get_all_blogs(cls) -> List["Blog"]:
        """모든 블로그 목록 가져오기"""
        return [cls.from_domain(domain) for domain in BLOG_CONFIGS.keys()]
