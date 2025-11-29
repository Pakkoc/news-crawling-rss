# -*- coding: utf-8 -*-

# library
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys

from newspaper import Article
import feedparser
import requests
from bs4 import BeautifulSoup

import pandas as pd
from tqdm import tqdm  # 진행 상황 표시 라이브러리 추가

import time
from datetime import datetime
import json
import os

import re
import random

from openai import OpenAI
from dotenv import load_dotenv

from config import OPENAI_API_KEY

###### 변수 #########
# JSON 설정 파일 로드
def load_config():
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"설정 파일 로드 중 오류 발생: {str(e)}")
        exit(1)

# 설정 로드
config = load_config()

# 설정에서 변수 추출
rss_url = config['rss_url']
cafe_url = os.getenv('CAFE_URL', config.get('cafe_url', ''))
posted_articles_file = config['posted_articles_file']
# 계정 정보는 글 작성 시 랜덤으로 선택
naver_accounts = config['naver_accounts']
notice_board = config['notice_board']

# 랜덤으로 네이버 계정 선택
def select_random_account():
    account = random.choice(naver_accounts)
    print(f"선택된 계정: {account['id']}")
    return account['id'], account['pw']

###### 환경 설정 #########
load_dotenv()
client = OpenAI(api_key=OPENAI_API_KEY)

# 환경 변수 확인
if not cafe_url:
    print("경고: CAFE_URL이 설정되지 않았습니다. .env 파일을 확인하세요.")
    exit(1)

######### 함수 #########
def input_text_js(driver, element_id, text):
    js_code = f'document.getElementById("{element_id}").value = "{text}";'
    driver.execute_script(js_code)

def parse_rss_feed(feed_url):
    """RSS 피드를 파싱 + 기사 목록 반환"""

    print(f"RSS 피드 파싱중: {feed_url}")

    # feedparse로 RSS 피드 가져오기
    feed = feedparser.parse(feed_url)

    # 피드의 기본 정보 출력
    print("-" * 50)
    try:
        print(f"피드 제목: {getattr(feed.feed, 'title', '제목 없음')}")
        print(f"피드 설명: {getattr(feed.feed, 'description', '설명 없음')}")
        print(f"총 기사 수: {len(feed.entries)}")
    except AttributeError as e:
        print(f"피드 정보 추출 중 오류 발생: {e}")
        print("기본 정보를 표시할 수 없지만 계속 진행합니다.")
    print("-" * 50)
    
    return feed

def extract_article(feed, max_articles = 5):
    """기사 항목 추출 및 기본 정보 확인"""
    # 기사 정보를 저장할 빈 list 생성
    articles = []
    
    # 최대 기사 수 제한
    entries = feed.entries[:max_articles]
    
    # tqdm으로 진행 상황 표시
    feed_title = getattr(feed.feed, 'title', '알 수 없는 피드')
    for i, entry in enumerate(tqdm(entries, desc=f"{feed_title} 기사 추출", unit="기사"), 1):
        # newspaper3k를 사용하여 기사 본문 가져오기
        try:
            # entry 객체의 필수 속성들 안전하게 추출
            title = getattr(entry, 'title', '제목 없음')
            link = getattr(entry, 'link', '')
            published = getattr(entry, 'published', '')
            
            # 링크가 없으면 건너뛰기
            if not link:
                print(f"기사 {i}: 링크가 없어서 건너뜁니다.")
                continue
            
            # Article 객체 생성 및 다운로드
            article_obj = Article(link, language='ko')
            article_obj.download()
            article_obj.parse()
            
            # 기사 본문 추출
            content_text = article_obj.text.strip()
            
            # "뉴스 요약쏙"으로 시작하는 기사는 건너뛰기
            if content_text.startswith("뉴스 요약쏙"):
                continue
                
            print(f"기사 {i}:")
            print(f"제목: {title}")
            print(f"링크: {link}")
            print(f"발행일: {published if published else '정보 없음'}")
            print(f"본문: {content_text}")
            print("-" * 50)
            
            # 기사 정보를 딕셔너리로 저장
            article = {
                'title': title,
                'link': link,
                'published': published,
                'content': content_text,
                'source': feed_title
            }
            
            articles.append(article)
            
        except AttributeError as e:
            print(f"기사 {i}: 속성 오류 발생 - {str(e)} (다음으로 넘어갑니다)")
            continue
        except Exception as e:
            try:
                title = getattr(entry, 'title', '제목 없음')
                link = getattr(entry, 'link', '링크 없음')
                published = getattr(entry, 'published', '정보 없음')
                
                content_text = f"본문 추출 실패: {str(e)}"
                print(f"기사 {i}:")
                print(f"제목: {title}")
                print(f"링크: {link}")
                print(f"발행일: {published}")
                print(f"오류: {content_text}")
                print("-" * 50)
            except AttributeError:
                print(f"기사 {i}: 기사 정보 추출 불가능 (다음으로 넘어갑니다)")
            continue
    
    return articles

def login_naver(driver):
    # 랜덤으로 계정 선택
    id, pw = select_random_account()
    
    driver.get("http://naver.com")
    time.sleep(random.uniform(1.8, 2.2))

    wait = WebDriverWait(driver, 10)
    login_button = wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="account"]/div/a')))
    login_button.click()

    input_text_js(driver, "id", id)
    time.sleep(random.uniform(1.1, 1.6))
    input_text_js(driver, "pw", pw)
    time.sleep(random.uniform(1.1, 1.8))

    login_submit = wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="log.login"]')))
    login_submit.click()
    time.sleep(random.uniform(1.5, 2.0))  # 대기 시간 단축
    print(f"{id}의 로그인 진행 완료!")
    
    # 로그인한 계정 정보 반환
    return id

def load_posted_articles():
    """이미 작성한 기사 목록을 로드"""
    if os.path.exists(posted_articles_file):
        with open(posted_articles_file, 'r', encoding='utf-8') as f:
            try:
                data = json.load(f)
                # 기존 배열 형태를 딕셔너리 형태로 변환
                if isinstance(data, list):
                    print("기존 배열 형태를 새로운 딕셔너리 형태로 변환합니다...")
                    # 기존 기사들은 현재 시간으로 저장 (하위 호환성)
                    current_time = datetime.now().isoformat()
                    converted_data = {link: current_time for link in data}
                    # 변환된 데이터를 파일에 저장
                    with open(posted_articles_file, 'w', encoding='utf-8') as write_f:
                        json.dump(converted_data, write_f, ensure_ascii=False, indent=2)
                    return converted_data
                return data
            except json.JSONDecodeError:
                print("기존 파일을 읽는 중 오류가 발생했습니다. 새 파일을 생성합니다.")
                return {}
    else:
        return {}

def save_posted_article(article_link):
    """작성한 기사 링크와 작성 날짜를 저장"""
    posted_articles = load_posted_articles()
    if article_link not in posted_articles:
        # 현재 시간을 ISO 형식으로 저장
        current_time = datetime.now().isoformat()
        posted_articles[article_link] = current_time
        with open(posted_articles_file, 'w', encoding='utf-8') as f:
            json.dump(posted_articles, f, ensure_ascii=False, indent=2)

def cleanup_old_articles(days=5):
    """5일이 지난 기사들을 자동으로 삭제"""
    posted_articles = load_posted_articles()
    if not posted_articles:
        return
    
    current_time = datetime.now()
    cutoff_time = current_time - pd.Timedelta(days=days)
    
    # 삭제할 기사들 찾기
    articles_to_remove = []
    for link, posted_date_str in posted_articles.items():
        try:
            # ISO 형식의 날짜 문자열을 datetime 객체로 변환
            posted_date = datetime.fromisoformat(posted_date_str.replace('Z', '+00:00'))
            # timezone 정보 제거 (naive datetime으로 변환)
            if posted_date.tzinfo is not None:
                posted_date = posted_date.replace(tzinfo=None)
            
            # cutoff_time보다 오래된 기사라면 삭제 대상에 추가
            if posted_date < cutoff_time:
                articles_to_remove.append(link)
        except (ValueError, AttributeError) as e:
            print(f"날짜 파싱 오류 ({link}): {e}")
            # 날짜 파싱에 실패한 기사는 삭제하지 않음
            continue
    
    # 오래된 기사들 삭제
    if articles_to_remove:
        print(f"{days}일이 지난 기사 {len(articles_to_remove)}개를 삭제합니다...")
        for link in articles_to_remove:
            del posted_articles[link]
        
        # 파일에 저장
        with open(posted_articles_file, 'w', encoding='utf-8') as f:
            json.dump(posted_articles, f, ensure_ascii=False, indent=2)
        
        print(f"정리 완료! 현재 저장된 기사 수: {len(posted_articles)}개")
    else:
        print(f"{days}일이 지난 기사가 없습니다. 현재 저장된 기사 수: {len(posted_articles)}개")

def format_article_content(article):
    """기사 내용을 포맷팅"""
    completion = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {
            "role": "system", 
            "content": "당신은 뉴스 기사의 포맷만 정리하는 도구입니다. 원문의 단어나 문장은 절대 수정하지 말고, 오직 문단 구분과 레이아웃만 정리해서 가독성을 높여주세요. 내용 자체는 100% 원본 그대로 유지하되, '영상 모듈 닫기', '이미지 크게 보기', '사진 확대', '[사진 출처 = 연합뉴스]'와 같은 사진 관련 문구, '문의 : 010-XXXX-XXXX'와 같은 연락처 정보, 기자 이메일, 웹 UI 관련 텍스트와 불필요한 요소들은 모두 제거해주세요."
        },
        {
            "role": "user",
            "content": f"다음 뉴스 기사에서 '영상 모듈 닫기', '이미지 크게 보기', '사진 확대', '[사진 출처 = 연합뉴스]'와 같은 사진 관련 문구, '문의 : 010-XXXX-XXXX'와 같은 연락처 정보, 기자 이메일, 웹 UI 관련 텍스트와 불필요한 요소들을 모두 제거하고, 과도한 들여쓰기 없이 자연스러운 문단으로 정리해주세요. 단어나 문장은 전혀 바꾸지 말고, 오직 문단 구분과 레이아웃만 정리해서 카페 회원들이 읽기 쉽게 해주세요:\n\n{article['content']}"
        }
    ]
    )
    return completion.choices[0].message.content

def post_article_to_cafe(article, driver, max_retries=3):
    """기사를 카페에 게시"""
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            # 글쓰기 버튼
            write_button = WebDriverWait(driver, 15).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, 'div.cafe-write-btn'))
            )
            write_button.click()

            driver.switch_to.window(driver.window_handles[-1])

            wait = WebDriverWait(driver, 5)
            element = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.button")))
            element.click()

            wait = WebDriverWait(driver, 10)
            options = wait.until(EC.presence_of_all_elements_located((By.CLASS_NAME, 'option_text')))
            time.sleep(random.uniform(0.8, 1.2))

            for option in options:
                if option.text == notice_board:
                    button = option.find_element(By.XPATH, './ancestor::button')
                    button.click()
                    break
            time.sleep(random.uniform(0.8, 1.0))

            # 제목 입력 - 언론사 이름 자동 추가
            title_input = WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'textarea.textarea_input'))
            )
            # 언론사 이름 추출 (source에서 가져옴)
            try:
                source_name = article.get('source', '뉴스')
                # 한국경제, 매일경제 등의 형태로 언론사 이름이 저장되어 있을 수 있으므로 적절히 처리
                if "한국경제" in source_name:
                    source_name = "한국경제"
                elif "매일경제" in source_name:
                    source_name = "매일경제"
                elif "이투데이" in source_name:
                    source_name = "이투데이"
                elif "부동산전문신문" in source_name:
                    source_name = "부동산전문신문"
                elif "연합인포맥스" in source_name:
                    source_name = "연합인포맥스"
                elif "이데일리" in source_name:
                    source_name = "이데일리"
                elif "MBN" in source_name:
                    source_name = "MBN"
                
                article_title = article.get('title', '제목 없음')
                title_input.send_keys(f"[{source_name}] {article_title}")
                
            except (KeyError, AttributeError) as e:
                print(f"제목 설정 중 속성 오류: {e}")
                # 기본 제목으로 대체
                title_input.send_keys(f"[뉴스] {article.get('title', '제목 없음')}")

            # 내용 입력
            substance = format_article_content(article)

            content_area = WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '.se-component-content'))
            )
            ActionChains(driver).move_to_element(content_area).click().perform() 

            # 타이핑 속도 향상 - 한 번에 더 많은 텍스트 입력
            # 텍스트를 여러 부분으로 나누어 입력
            chunk_size = 500  # 한 번에 입력할 문자 수 증가
            for i in range(0, len(substance), chunk_size):
                chunk = substance[i:i+chunk_size]
                ActionChains(driver).send_keys(chunk).perform()
                time.sleep(random.uniform(0.05, 0.1))  # 타이핑 간격 단축

            # 출처 추가
            # 줄바꿈 두 번 추가
            ActionChains(driver).send_keys("\n\n").perform()
            time.sleep(0.5)

            # "[출처] " 텍스트 입력
            ActionChains(driver).send_keys("[출처] ").perform()
            time.sleep(0.5)

            # 링크 입력 후 엔터 클릭(엔터를 클릭해야지 링크로 추가됨)
            try:
                link = article.get('link', '')
                if link:
                    ActionChains(driver).send_keys(link).perform()
                    time.sleep(0.5)
                    ActionChains(driver).send_keys(Keys.ENTER).perform()
                    time.sleep(random.uniform(5.0, 7.0))
                else:
                    print("링크가 없어서 출처를 추가하지 않습니다.")
                    time.sleep(1.0)
            except (KeyError, AttributeError) as e:
                print(f"링크 설정 중 속성 오류: {e}")
                time.sleep(1.0)

            # 발행버튼
            driver.find_element(By.CSS_SELECTOR, 'span.BaseButton__txt').click()
            time.sleep(random.uniform(3.0, 4.0))

            # 작성한 기사 링크 저장
            try:
                link = article.get('link', '')
                if link:
                    save_posted_article(link)
            except (KeyError, AttributeError) as e:
                print(f"기사 링크 저장 중 속성 오류: {e}")
                pass
            
            # 현재 창(글쓰기 창) 닫기
            driver.close()
            
            # 메인 페이지로 돌아가기 (첫 번째 창으로 전환)
            driver.switch_to.window(driver.window_handles[0])
            time.sleep(random.uniform(2.0, 3.0))  # 페이지 전환 대기
            
            # 성공적으로 완료되면 함수 종료
            return True
            
        except Exception as e:
            retry_count += 1
            print(f"오류 발생 (시도 {retry_count}/{max_retries}): {str(e)}")
            
            # 열려있는 창 정리
            try:
                # 메인 창을 제외한 모든 창 닫기
                current_handles = driver.window_handles
                if len(current_handles) > 1:
                    main_handle = current_handles[0]
                    for handle in current_handles[1:]:
                        driver.switch_to.window(handle)
                        driver.close()
                    driver.switch_to.window(main_handle)
            except:
                pass
                
            # 마지막 시도에서도 실패했다면
            if retry_count >= max_retries:
                print(f"최대 재시도 횟수({max_retries})를 초과했습니다. 다음 기사로 넘어갑니다.")
                return False
                
            # 재시도 전 대기
            wait_time = random.uniform(5.0, 8.0)  # 대기 시간 단축
            print(f"{wait_time:.1f}초 후 재시도합니다...")
            time.sleep(wait_time)
            
            # 재로그인 후 카페 페이지로 이동
            try:
                print("재로그인을 시도합니다...")
                login_naver(driver)
                time.sleep(random.uniform(1.0, 1.8))
                driver.get(cafe_url)
                time.sleep(random.uniform(2.5, 4.0))
            except Exception as login_error:
                print(f"재로그인 중 오류 발생: {str(login_error)}")
                # 재로그인 실패시에도 카페 페이지로 이동 시도
                driver.get(cafe_url)
                time.sleep(random.uniform(2.5, 4.0))

def main():
    while True:  # 무한 루프 시작
        try:
            print(f"\n{'='*50}")
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"작업 시작 시간: {current_time}")
            print(f"{'='*50}\n")
            
            # 모든 기사를 저장할 리스트
            all_articles = []
            
            # 각 RSS 피드에서 기사 가져오기
            for source, url in tqdm(rss_url.items(), desc="RSS 피드 처리", unit="피드"):
                print(f"{source} RSS 피드 파싱 시작")
                feed = parse_rss_feed(url)
                
                # 각 소스에서 최대 50개 기사 추출
                articles = extract_article(feed, max_articles=50)
                all_articles.extend(articles)
                print(f"{source}에서 {len(articles)}개 기사 추출 완료")
            
            # 5일 지난 기사들 자동 삭제
            print("오래된 기사들을 정리합니다...")
            cleanup_old_articles(days=5)
            
            # 이미 작성한 기사 목록 로드
            posted_articles = load_posted_articles()
            print(f"이미 작성한 기사 수: {len(posted_articles)}")
            
            # 작성할 기사 필터링 (이미 작성한 기사 제외)
            # posted_articles가 이제 딕셔너리이므로 .keys()를 사용
            new_articles = [article for article in all_articles if article['link'] not in posted_articles.keys()]
            print(f"새로 작성할 기사 수: {len(new_articles)}")
            
            if not new_articles:
                print("작성할 새 기사가 없습니다.")
                print(f"다음 확인 시간: {(datetime.now() + pd.Timedelta(hours=1)).strftime('%Y-%m-%d %H:%M:%S')}")
                time.sleep(3600)  # 1시간(3600초) 대기
                continue
            
            # 발행일 기준으로 오래된 것부터 정렬
            # 발행일 형식이 다를 수 있으므로 datetime 객체로 변환하여 정렬
            def parse_date(date_str):
                try:
                    # RSS 피드마다 날짜 형식이 다를 수 있으므로 여러 형식 시도
                    for fmt in [
                        '%a, %d %b %Y %H:%M:%S %z',  # 일반적인 RSS 형식
                        '%a, %d %b %Y %H:%M:%S %Z',
                        '%Y-%m-%dT%H:%M:%S%z',       # ISO 형식
                        '%Y-%m-%d %H:%M:%S',
                    ]:
                        try:
                            dt = datetime.strptime(date_str, fmt)
                            # timezone 정보가 있는 경우 naive datetime으로 변환
                            if dt.tzinfo is not None:
                                dt = dt.replace(tzinfo=None)
                            return dt
                        except ValueError:
                            continue
                    # 모든 형식이 실패하면 현재 시간 반환
                    print(f"날짜 파싱 실패: {date_str}")
                    return datetime.now()
                except Exception as e:
                    print(f"날짜 처리 중 오류: {str(e)}")
                    return datetime.now()
            
            # 발행일 기준으로 정렬 (오래된 것부터)
            new_articles.sort(key=lambda x: parse_date(x['published']) if x['published'] else datetime.now())
            
            # 브라우저 설정
            options = Options()
            options.add_argument('--incognito')
            options.add_argument('disable-gpu')
            options.add_argument('disable-blink-features=AutomationControlled')
            options.add_argument('--start-maximized')
            options.add_experimental_option('excludeSwitches', ['enable-automation'])
            options.add_experimental_option('useAutomationExtension', False)
            options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36')
            options.add_argument('accept=text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7')
            options.add_argument('accept-language=ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7')
            # SSL 오류 무시 옵션 추가
            options.add_argument('--ignore-certificate-errors')
            options.add_argument('--ignore-ssl-errors')

            driver = webdriver.Chrome(options=options)

            try:
                # 네이버 로그인 (랜덤 계정 사용)
                login_naver(driver)
                time.sleep(random.uniform(1.0, 1.8))

                driver.get(cafe_url)
                time.sleep(random.uniform(1.0, 1.8))
                
                # 모든 새 기사 작성(중복 제외)
                posted_count = 0
                for i, article in enumerate(tqdm(new_articles, desc="기사 게시 중", unit="기사")):
                    try:
                        article_title = article.get('title', '제목 없음')
                        print(f"기사 {i+1}/{len(new_articles)} 작성 중: {article_title}")
                    except (KeyError, AttributeError) as e:
                        print(f"기사 {i+1}/{len(new_articles)} 작성 중: 제목 정보 없음 (속성 오류: {e})")
                        article_title = '제목 없음'
                    
                    # 각 기사마다 새로운 계정으로 로그인
                    if i > 0:  # 첫 번째 기사는 이미 로그인되어 있음
                        # 로그아웃
                        try:
                            driver.get("https://nid.naver.com/nidlogin.logout")
                            time.sleep(random.uniform(2.0, 3.5))  # 대기 시간 단축
                            
                            # 새 계정으로 로그인
                            login_naver(driver)
                            time.sleep(random.uniform(3.0, 4.0))
                            
                            # 카페로 이동
                            driver.get(cafe_url)
                            time.sleep(random.uniform(1.0, 1.8))
                        except Exception as e:
                            print(f"계정 전환 중 오류 발생: {str(e)}")
                            # 오류 발생 시 새 브라우저 세션 시작
                            driver.quit()
                            driver = webdriver.Chrome(options=options)
                            login_naver(driver)
                            time.sleep(random.uniform(1.0, 1.8))
                            driver.get(cafe_url)
                            time.sleep(random.uniform(1.0, 1.8))
                    
                    success = post_article_to_cafe(article, driver)
                    
                    if success:
                        try:
                            article_title = article.get('title', '제목 없음')
                            print(f"기사 작성 완료: {article_title}")
                        except (KeyError, AttributeError):
                            print(f"기사 작성 완료: 제목 정보 없음")
                        posted_count += 1
                    else:
                        try:
                            article_title = article.get('title', '제목 없음')
                            print(f"기사 작성 실패: {article_title}")
                        except (KeyError, AttributeError):
                            print(f"기사 작성 실패: 제목 정보 없음")
                        
                    # 다음 기사 작성 전 대기 시간 추가
                    wait_time = random.uniform(5.0, 8.0)  # 대기 시간 단축
                    print(f"다음 기사 작성까지 {wait_time:.1f}초 대기 중...")
                    time.sleep(wait_time)
                
                print(f"\n{'='*50}")
                print(f"작업 완료 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"총 {posted_count}개 기사 게시 완료")
                print(f"다음 확인 시간: {(datetime.now() + pd.Timedelta(hours=1)).strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"{'='*50}\n")
                
            except Exception as e:
                print(f"치명적 오류 발생: {str(e)}")
            finally:
                driver.quit()
            
            # 1시간 대기 후 다시 실행
            time.sleep(3600)  # 1시간(3600초) 대기
            
        except AttributeError as e:
            print(f"속성 오류 발생: {str(e)} (다음 사이클로 넘어갑니다)")
            # AttributeError는 일시적인 오류일 가능성이 높으므로 짧게 대기
            time.sleep(60)  # 1분 대기 후 재시도
        except Exception as e:
            print(f"프로그램 실행 중 예외 발생: {str(e)}")
            print("10분 후 다시 시도합니다...")
            time.sleep(600)  # 10분 대기 후 재시도

if __name__ == "__main__":
    main()