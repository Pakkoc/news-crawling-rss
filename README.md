# 뉴스 본문 및 이미지 크롤러

이 프로젝트는 뉴스 기사의 본문과 이미지를 크롤링하는 도구입니다. 본문 텍스트와 이미지를 원래 순서대로 수집하여 저장합니다.

## 기능

- 뉴스 기사 본문 텍스트 크롤링
- 기사 내 이미지 다운로드
- 본문과 이미지의 원래 순서 유지
- JSON 및 텍스트 형식으로 결과 저장

## 설치 방법

1. 필요한 라이브러리 설치:

```bash
pip install -r requirements.txt
```

## 사용 방법

### 기본 사용법

```python
from news_image_crawler_test import NewsContentCrawler

# 크롤러 인스턴스 생성
crawler = NewsContentCrawler(save_dir='./crawled_news')

# 뉴스 URL 크롤링
url = "https://www.example.com/news/article/123456"
article_data = crawler.crawl_article(url)

# 결과 저장
json_path = crawler.save_article(article_data, format='json')
txt_path = crawler.save_article(article_data, format='txt')

print(f"JSON 저장 경로: {json_path}")
print(f"텍스트 저장 경로: {txt_path}")
```

### 크롤링 방법 선택

두 가지 크롤링 방법을 선택할 수 있습니다:

1. BeautifulSoup (기본값): 본문과 이미지의 순서를 유지하며 크롤링
   ```python
   article_data = crawler.crawl_article(url, method='bs4')
   ```

2. newspaper3k: 더 간단하지만 순서가 유지되지 않을 수 있음
   ```python
   article_data = crawler.crawl_article(url, method='newspaper')
   ```

## 결과 형식

### JSON 형식

```json
{
  "url": "https://www.example.com/news/article/123456",
  "title": "기사 제목",
  "publish_date": "2024-03-08T12:34:56+09:00",
  "text": "전체 본문 텍스트...",
  "content_elements": [
    {
      "type": "text",
      "content": "첫 번째 문단..."
    },
    {
      "type": "image",
      "url": "https://www.example.com/images/123.jpg",
      "local_path": "./crawled_news/images/article123_1234567890.jpg",
      "alt": "이미지 설명",
      "caption": "이미지 캡션"
    },
    {
      "type": "text",
      "content": "두 번째 문단..."
    }
  ],
  "images": [
    {
      "url": "https://www.example.com/images/123.jpg",
      "local_path": "./crawled_news/images/article123_1234567890.jpg",
      "alt": "이미지 설명",
      "caption": "이미지 캡션"
    }
  ]
}
```

### 텍스트 형식

```
제목: 기사 제목
URL: https://www.example.com/news/article/123456
발행일: 2024-03-08T12:34:56+09:00

본문:
첫 번째 문단...

[이미지: article123_1234567890.jpg]
캡션: 이미지 캡션

두 번째 문단...

이미지 목록:
1. article123_1234567890.jpg
```

## 주의사항

- 웹사이트의 이용약관을 준수하여 사용하세요.
- 서버에 과부하를 주지 않도록 적절한 간격을 두고 크롤링하세요.
- 일부 웹사이트는 크롤링을 차단할 수 있습니다.

# 뉴스 크롤링 및 네이버 카페 자동 게시 프로그램

## 개요
이 프로그램은 다양한 부동산 관련 뉴스 RSS 피드에서 기사를 수집하고, 네이버 카페에 자동으로 게시하는 기능을 제공합니다.

## 주요 기능
- 여러 RSS 피드에서 부동산 관련 뉴스 수집
- 여러 네이버 계정을 번갈아가며 사용하여 기사 게시
- 기사 내용 자동 정리 및 포맷팅
- 이미 게시한 기사 관리로 중복 방지
- 빠른 타이핑 속도로 효율적인 글 작성

## 설정 방법

### .env 파일 설정
민감한 정보는 `.env` 파일에서 관리됩니다. 프로젝트 루트에 `.env` 파일을 생성하고 다음 내용을 입력하세요:

```
OPENAI_API_KEY=your_openai_api_key
CAFE_URL=https://cafe.naver.com/your_cafe_name
```

### config.json 파일 수정
RSS 피드 및 계정 설정은 `config.json` 파일에서 관리됩니다. 이 파일을 수정하여 프로그램의 동작을 변경할 수 있습니다.

```json
{
    "rss_url": {
        "한국경제": "https://www.hankyung.com/feed/realestate",
        "매일경제": "https://www.mk.co.kr/rss/50300009/",
        "이투데이": "https://rss.etoday.co.kr/eto/land_news.xml",
        "부동산전문신문": "http://www.gbis.co.kr/?r=s183951&m=news&mod=rss&mid=18",
        "연합인포맥스": "https://news.einfomax.co.kr/rss/S1N17.xml",
        "이데일리": "http://rss.edaily.co.kr/realestate_news.xml",
        "MBN": "https://www.mbn.co.kr/rss/estate/"
    },
    "posted_articles_file": "posted_articles.json",
    "naver_accounts": [
        {
            "id": "네이버아이디1",
            "pw": "네이버비밀번호1"
        },
        {
            "id": "네이버아이디2",
            "pw": "네이버비밀번호2"
        },
        {
            "id": "네이버아이디3",
            "pw": "네이버비밀번호3"
        }
    ],
    "notice_board": "자유게시판"
}
```

### 설정 항목 설명
- `rss_url`: 뉴스를 수집할 RSS 피드 URL 목록 (언론사별)
- `posted_articles_file`: 이미 게시한 기사 목록을 저장할 파일 경로
- `naver_accounts`: 네이버 로그인 정보 목록 (여러 계정 사용)
  - 각 기사마다 랜덤으로 계정을 선택하여 사용합니다
  - 여러 계정을 번갈아 사용하면 한 계정에 너무 많은 글이 집중되는 것을 방지할 수 있습니다
  - 최소 1개 이상의 계정 정보가 필요합니다
- `notice_board`: 게시할 카페 게시판 이름

## 실행 방법
```
python news_crawler.py
```

## 작동 방식
1. 설정된 RSS 피드에서 최신 기사를 수집합니다.
2. 이미 게시한 기사를 제외한 새 기사 목록을 생성합니다.
3. 첫 번째 기사 작성을 위해 랜덤으로 계정을 선택하여 로그인합니다.
4. 기사를 작성한 후, 다음 기사를 위해 로그아웃하고 새로운 랜덤 계정으로 로그인합니다.
5. 모든 기사가 게시될 때까지 3-4 과정을 반복합니다.
6. 모든 기사 게시가 완료되면 1시간 후 다시 확인합니다.

## 성능 최적화
- 대용량 텍스트 입력: 한 번에 500자씩 입력하여 타이핑 속도 대폭 향상
- 타이핑 간격 최소화: 텍스트 입력 간격을 0.05~0.1초로 단축
- 대기 시간 최적화: 로그인, 페이지 전환, 글 작성 등 모든 과정에서 필요한 최소 대기 시간만 적용
- 계정 전환 시간 단축: 로그아웃 및 로그인 과정의 대기 시간 최적화
- 재시도 메커니즘: 오류 발생 시 최대 3회까지 자동으로 재시도

## 주의사항
- 네이버 로그인 정보는 보안에 주의하세요.
- 너무 많은 게시물을 짧은 시간에 올리면 카페 운영 정책에 위배될 수 있습니다.
- RSS 피드 URL이 변경될 수 있으니 주기적으로 확인하세요.
- 여러 계정을 사용할 때는 모든 계정이 해당 카페의 회원이어야 합니다. 