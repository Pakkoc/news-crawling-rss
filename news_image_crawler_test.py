# 필요한 라이브러리 임포트
import requests
from bs4 import BeautifulSoup
import os
import re
from urllib.parse import urljoin, urlparse
import pandas as pd
from newspaper import Article
import time
import random
from datetime import datetime

class NewsContentCrawler:
    def __init__(self, save_dir='./crawled_news'):
        """
        뉴스 본문과 이미지를 크롤링하는 클래스
        
        Args:
            save_dir (str): 크롤링한 이미지를 저장할 디렉토리
        """
        self.save_dir = save_dir
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # 저장 디렉토리 생성
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
        
        # 이미지 저장 디렉토리 생성
        self.img_dir = os.path.join(save_dir, 'images')
        if not os.path.exists(self.img_dir):
            os.makedirs(self.img_dir)
    
    def download_image(self, img_url, article_id):
        """
        이미지 URL에서 이미지를 다운로드하고 저장합니다.
        
        Args:
            img_url (str): 이미지 URL
            article_id (str): 기사 ID (이미지 파일명에 사용)
            
        Returns:
            str: 저장된 이미지의 로컬 경로 또는 실패 시 None
        """
        try:
            # URL이 상대 경로인 경우 처리
            if not bool(urlparse(img_url).netloc):
                return None
                
            # 이미지 확장자 추출
            img_ext = os.path.splitext(urlparse(img_url).path)[1]
            if not img_ext:
                img_ext = '.jpg'  # 기본 확장자
                
            # 이미지 파일명 생성 (기사ID_타임스탬프.확장자)
            timestamp = int(time.time() * 1000)
            img_filename = f"{article_id}_{timestamp}{img_ext}"
            img_path = os.path.join(self.img_dir, img_filename)
            
            # 이미지 다운로드
            response = requests.get(img_url, headers=self.headers, stream=True, timeout=10)
            if response.status_code == 200:
                with open(img_path, 'wb') as f:
                    for chunk in response.iter_content(1024):
                        f.write(chunk)
                return img_path
            return None
        except Exception as e:
            print(f"이미지 다운로드 실패: {img_url}, 오류: {e}")
            return None
    
    def crawl_with_newspaper(self, url):
        """
        newspaper3k 라이브러리를 사용하여 뉴스 기사를 크롤링합니다.
        
        Args:
            url (str): 뉴스 기사 URL
            
        Returns:
            dict: 크롤링된 기사 정보
        """
        try:
            article = Article(url, language='ko')
            article.download()
            article.parse()
            
            # 기사 ID 생성 (URL에서 추출)
            article_id = re.sub(r'[^\w]', '', urlparse(url).path)
            
            # 기본 정보 추출
            result = {
                'url': url,
                'title': article.title,
                'publish_date': article.publish_date,
                'text': article.text,
                'images': []
            }
            
            # 이미지 다운로드
            for img_url in article.images:
                img_path = self.download_image(img_url, article_id)
                if img_path:
                    result['images'].append({
                        'url': img_url,
                        'local_path': img_path
                    })
            
            return result
        except Exception as e:
            print(f"newspaper3k 크롤링 실패: {url}, 오류: {e}")
            return None
    
    def crawl_with_bs4(self, url):
        """
        BeautifulSoup을 사용하여 뉴스 기사를 크롤링합니다.
        본문과 이미지의 순서를 유지합니다.
        
        Args:
            url (str): 뉴스 기사 URL
            
        Returns:
            dict: 크롤링된 기사 정보
        """
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            if response.status_code != 200:
                return None
                
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 기사 ID 생성 (URL에서 추출)
            article_id = re.sub(r'[^\w]', '', urlparse(url).path)
            
            # 제목 추출 (일반적인 뉴스 사이트 패턴)
            title_candidates = [
                soup.select_one('h1.title'),
                soup.select_one('h1.headline'),
                soup.select_one('h1.article-title'),
                soup.select_one('h1.entry-title'),
                soup.select_one('h1.news-headline'),
                soup.select_one('div.article_header h1'),
                soup.select_one('div.article-header h1'),
                soup.select_one('div.news-header h1'),
                soup.select_one('div.headline h1')
            ]
            
            title = None
            for candidate in title_candidates:
                if candidate:
                    title = candidate.get_text(strip=True)
                    break
            
            # 본문 컨테이너 찾기 (일반적인 뉴스 사이트 패턴)
            content_candidates = [
                soup.select_one('div.article-content'),
                soup.select_one('div.article_content'),
                soup.select_one('div.news-content'),
                soup.select_one('div.entry-content'),
                soup.select_one('div.article-body'),
                soup.select_one('div.article_body'),
                soup.select_one('div.news-body'),
                soup.select_one('div#article-body'),
                soup.select_one('div#articleBody'),
                soup.select_one('div#newsContent'),
                soup.select_one('div#articleContent')
            ]
            
            content_container = None
            for candidate in content_candidates:
                if candidate:
                    content_container = candidate
                    break
            
            if not content_container:
                # 컨테이너를 찾지 못한 경우 newspaper3k로 대체
                return self.crawl_with_newspaper(url)
            
            # 본문과 이미지를 순서대로 추출
            content_elements = []
            for element in content_container.children:
                if element.name:  # 유효한 HTML 요소인 경우
                    # 텍스트 요소
                    if element.name in ['p', 'div', 'span'] and element.get_text(strip=True):
                        content_elements.append({
                            'type': 'text',
                            'content': element.get_text(strip=True)
                        })
                    # 이미지 요소
                    elif element.name == 'img' and element.get('src'):
                        img_url = element.get('src')
                        # 상대 URL을 절대 URL로 변환
                        if not bool(urlparse(img_url).netloc):
                            img_url = urljoin(url, img_url)
                        
                        img_path = self.download_image(img_url, article_id)
                        if img_path:
                            content_elements.append({
                                'type': 'image',
                                'url': img_url,
                                'local_path': img_path,
                                'alt': element.get('alt', '')
                            })
                    # 이미지를 포함하는 figure 요소
                    elif element.name == 'figure':
                        img = element.find('img')
                        if img and img.get('src'):
                            img_url = img.get('src')
                            # 상대 URL을 절대 URL로 변환
                            if not bool(urlparse(img_url).netloc):
                                img_url = urljoin(url, img_url)
                            
                            img_path = self.download_image(img_url, article_id)
                            if img_path:
                                # 캡션 추출
                                caption = ''
                                figcaption = element.find('figcaption')
                                if figcaption:
                                    caption = figcaption.get_text(strip=True)
                                
                                content_elements.append({
                                    'type': 'image',
                                    'url': img_url,
                                    'local_path': img_path,
                                    'alt': img.get('alt', ''),
                                    'caption': caption
                                })
            
            # 본문 텍스트 결합
            full_text = '\n'.join([e['content'] for e in content_elements if e['type'] == 'text'])
            
            # 이미지 목록 추출
            images = [e for e in content_elements if e['type'] == 'image']
            
            # 발행일 추출 시도
            publish_date = None
            date_meta = soup.select_one('meta[property="article:published_time"]')
            if date_meta:
                publish_date = date_meta.get('content')
            
            return {
                'url': url,
                'title': title,
                'publish_date': publish_date,
                'text': full_text,
                'content_elements': content_elements,
                'images': images
            }
        except Exception as e:
            print(f"BeautifulSoup 크롤링 실패: {url}, 오류: {e}")
            # 실패 시 newspaper3k로 대체
            return self.crawl_with_newspaper(url)
    
    def crawl_article(self, url, method='bs4'):
        """
        뉴스 기사를 크롤링합니다.
        
        Args:
            url (str): 뉴스 기사 URL
            method (str): 크롤링 방법 ('bs4' 또는 'newspaper')
            
        Returns:
            dict: 크롤링된 기사 정보
        """
        if method == 'newspaper':
            return self.crawl_with_newspaper(url)
        else:
            return self.crawl_with_bs4(url)
    
    def save_article(self, article_data, format='json'):
        """
        크롤링한 기사를 저장합니다.
        
        Args:
            article_data (dict): 크롤링된 기사 정보
            format (str): 저장 형식 ('json' 또는 'txt')
            
        Returns:
            str: 저장된 파일 경로
        """
        if not article_data:
            return None
            
        # 파일명 생성
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        article_id = re.sub(r'[^\w]', '', urlparse(article_data['url']).path)
        filename = f"{article_id}_{timestamp}"
        
        if format == 'json':
            import json
            file_path = os.path.join(self.save_dir, f"{filename}.json")
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(article_data, f, ensure_ascii=False, indent=2)
            return file_path
        else:
            # 텍스트 형식으로 저장
            file_path = os.path.join(self.save_dir, f"{filename}.txt")
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f"제목: {article_data['title']}\n")
                f.write(f"URL: {article_data['url']}\n")
                if article_data.get('publish_date'):
                    f.write(f"발행일: {article_data['publish_date']}\n")
                f.write("\n본문:\n")
                
                # content_elements가 있는 경우 순서대로 저장
                if article_data.get('content_elements'):
                    for element in article_data['content_elements']:
                        if element['type'] == 'text':
                            f.write(f"{element['content']}\n\n")
                        elif element['type'] == 'image':
                            f.write(f"[이미지: {os.path.basename(element['local_path'])}]\n")
                            if element.get('caption'):
                                f.write(f"캡션: {element['caption']}\n")
                            f.write("\n")
                else:
                    # content_elements가 없는 경우 텍스트만 저장
                    f.write(article_data['text'])
                
                # 이미지 정보 추가
                if article_data.get('images'):
                    f.write("\n\n이미지 목록:\n")
                    for i, img in enumerate(article_data['images'], 1):
                        f.write(f"{i}. {os.path.basename(img['local_path'])}\n")
            
            return file_path

# 사용 예시
if __name__ == "__main__":
    # 크롤러 인스턴스 생성
    crawler = NewsContentCrawler(save_dir='./crawled_news')
    
    # 테스트할 뉴스 URL 목록
    test_urls = [
        "https://biz.heraldcorp.com/article/10436647?ref=naver"
    ]
    
    # 각 URL에 대해 크롤링 수행
    for url in test_urls:
        print(f"\n{'='*50}")
        print(f"크롤링 시작: {url}")
        
        # BeautifulSoup으로 크롤링
        article_data = crawler.crawl_article(url, method='bs4')
        
        if article_data:
            print(f"제목: {article_data['title']}")
            print(f"본문 길이: {len(article_data['text'])} 글자")
            print(f"이미지 수: {len(article_data['images'])}")
            
            # 결과 저장
            json_path = crawler.save_article(article_data, format='json')
            txt_path = crawler.save_article(article_data, format='txt')
            
            print(f"JSON 저장 경로: {json_path}")
            print(f"텍스트 저장 경로: {txt_path}")
        else:
            print(f"크롤링 실패: {url}")
        
        # 서버 부하 방지를 위한 대기
        wait_time = random.uniform(1.0, 3.0)
        print(f"{wait_time:.1f}초 대기 중...")
        time.sleep(wait_time)
    
    print("\n크롤링 완료!")
