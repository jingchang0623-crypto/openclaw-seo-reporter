#!/usr/bin/env python3
"""
OpenClaw SEO Reporter - 自动化网站 SEO 巡检报告生成工具
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from html import escape
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup


class SEOReporter:
    """SEO 报告生成器"""
    
    def __init__(self, url, output_dir="./seo-report", max_depth=3, timeout=30):
        self.url = url.rstrip('/')
        self.base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
        self.output_dir = output_dir
        self.max_depth = max_depth
        self.timeout = timeout
        self.visited = set()
        self.broken_links = []
        self.pages = []
        self.meta_data = []
        
    def log(self, msg, level="INFO"):
        """日志输出"""
        print(f"[{level}] {msg}")
        
    def fetch_page(self, url):
        """获取页面内容"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (compatible; OpenClawSEO/1.0)'
            }
            response = requests.get(url, headers=headers, timeout=self.timeout, allow_redirects=True)
            response.raise_for_status()
            return response
        except Exception as e:
            self.log(f"Failed to fetch {url}: {e}", "ERROR")
            return None
    
    def extract_links(self, html, base_url):
        """提取页面中的链接"""
        soup = BeautifulSoup(html, 'html.parser')
        links = set()
        
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            # 过滤掉锚点和空链接
            if href and not href.startswith('#') and not href.startswith('javascript:'):
                full_url = urljoin(base_url, href)
                # 只保留同域名链接
                if urlparse(full_url).netloc == urlparse(self.base_url).netloc:
                    links.add(full_url)
                    
        return links
    
    def analyze_meta(self, html, url):
        """分析页面 Meta 标签"""
        soup = BeautifulSoup(html, 'html.parser')
        
        title = soup.find('title')
        title = title.text.strip() if title else ""
        
        description = soup.find('meta', attrs={'name': 'description'})
        description = description.get('content', '') if description else ""
        
        keywords = soup.find('meta', attrs={'name': 'keywords'})
        keywords = keywords.get('content', '') if keywords else ""
        
        h1_tags = [h.text.strip() for h in soup.find_all('h1')]
        
        # SEO 评分
        score = 0
        max_score = 100
        
        if title:
            score += 20
            if 10 <= len(title) <= 60:
                score += 10  # 标题长度合适
        if description:
            score += 20
            if 50 <= len(description) <= 160:
                score += 10  # 描述长度合适
        if keywords:
            score += 10
        if h1_tags:
            score += 10
            if len(h1_tags) == 1:
                score += 10  # 只有一个 H1
            
        return {
            'url': url,
            'title': title,
            'title_length': len(title),
            'description': description,
            'description_length': len(description),
            'keywords': keywords,
            'h1_tags': h1_tags,
            'h1_count': len(h1_tags),
            'score': min(score, max_score),
            'issues': self._get_meta_issues(title, description, h1_tags)
        }
    
    def _get_meta_issues(self, title, description, h1_tags):
        """获取 Meta 问题"""
        issues = []
        
        if not title:
            issues.append("缺少 <title> 标签")
        elif len(title) < 10:
            issues.append("标题太短")
        elif len(title) > 60:
            issues.append("标题太长 (>60字符)")
            
        if not description:
            issues.append("缺少 Meta description")
        elif len(description) < 50:
            issues.append("描述太短")
        elif len(description) > 160:
            issues.append("描述太长 (>160字符)")
            
        if not h1_tags:
            issues.append("缺少 <h1> 标签")
        elif len(h1_tags) > 1:
            issues.append("多个 <h1> 标签")
            
        return issues
    
    def check_broken_links(self, links):
        """检查死链"""
        self.log(f"检查 {len(links)} 个链接...")
        
        for i, link in enumerate(links):
            if i % 10 == 0:
                self.log(f"  进度: {i+1}/{len(links)}")
                
            if link in self.visited:
                continue
                
            response = self.fetch_page(link)
            if response is None:
                self.broken_links.append({
                    'url': link,
                    'status': 'error',
                    'error': 'Connection failed'
                })
            elif response.status_code >= 400:
                self.broken_links.append({
                    'url': link,
                    'status': response.status_code,
                    'error': f"HTTP {response.status_code}"
                })
                
            time.sleep(0.2)  # 礼貌限速
            
        self.log(f"死链检查完成，发现 {len(self.broken_links)} 个问题")
    
    def crawl(self, url, depth=0):
        """爬取网站"""
        if depth > self.max_depth or url in self.visited:
            return
            
        self.visited.add(url)
        self.log(f"爬取: {url} (深度: {depth})")
        
        response = self.fetch_page(url)
        if not response:
            return
            
        # 分析 Meta
        meta = self.analyze_meta(response.text, url)
        self.meta_data.append(meta)
        
        # 提取链接继续爬取
        if depth < self.max_depth:
            links = self.extract_links(response.text, url)
            for link in links:
                self.crawl(link, depth + 1)
    
    def generate_sitemap(self):
        """生成站点地图"""
        urls = sorted(self.visited)
        
        sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n'
        sitemap += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        
        for url in urls:
            sitemap += f'  <url>\n    <loc>{escape(url)}</loc>\n    <changefreq>daily</changefreq>\n  </url>\n'
            
        sitemap += '</urlset>'
        
        return sitemap
    
    def generate_html_report(self):
        """生成 HTML 报告"""
        # 计算平均分
        avg_score = sum(m['score'] for m in self.meta_data) / len(self.meta_data) if self.meta_data else 0
        
        # 问题汇总
        all_issues = []
        for m in self.meta_data:
            all_issues.extend([(m['url'], issue) for issue in m['issues']])
        
        html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SEO 巡检报告 - {escape(self.url)}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; 
               max-width: 1200px; margin: 0 auto; padding: 20px; background: #f5f5f5; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                  color: white; padding: 30px; border-radius: 10px; margin-bottom: 20px; }}
        .score {{ font-size: 48px; font-weight: bold; }}
        .score-good {{ color: #4ade80; }}
        .score-warn {{ color: #fbbf24; }}
        .score-bad {{ color: #f87171; }}
        .card {{ background: white; border-radius: 10px; padding: 20px; margin-bottom: 20px; 
                box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .stat-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }}
        .stat {{ background: #f8fafc; padding: 15px; border-radius: 8px; text-align: center; }}
        .stat-value {{ font-size: 24px; font-weight: bold; color: #1e293b; }}
        .stat-label {{ color: #64748b; font-size: 14px; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #e2e8f0; }}
        th {{ background: #f8fafc; font-weight: 600; }}
        .issue {{ color: #f87171; }}
        .link-broken {{ color: #f87171; text-decoration: line-through; }}
        .link-ok {{ color: #4ade80; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🤖 SEO 巡检报告</h1>
        <p>网站: <a href="{escape(self.url)}" style="color: white;">{escape(self.url)}</a></p>
        <p>生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
    </div>
    
    <div class="card">
        <h2>📊 整体评分</h2>
        <div class="score {'score-good' if avg_score >= 80 else 'score-warn' if avg_score >= 60 else 'score-bad'}">{avg_score:.1f}/100</div>
    </div>
    
    <div class="card">
        <h2>📈 统计概览</h2>
        <div class="stat-grid">
            <div class="stat">
                <div class="stat-value">{len(self.visited)}</div>
                <div class="stat-label">页面总数</div>
            </div>
            <div class="stat">
                <div class="stat-value">{len(self.broken_links)}</div>
                <div class="stat-label">死链数量</div>
            </div>
            <div class="stat">
                <div class="stat-value">{sum(1 for m in self.meta_data if m['issues'])}</div>
                <div class="stat-label">有问题页面</div>
            </div>
            <div class="stat">
                <div class="stat-value">{len(all_issues)}</div>
                <div class="stat-label">总问题数</div>
            </div>
        </div>
    </div>
    
    <div class="card">
        <h2>🔗 死链列表</h2>
        {f'<table><tr><th>URL</th><th>状态</th></tr>' + "".join(f"<tr><td class='link-broken'>{escape(b['url'])}</td><td>{b.get('status', 'error')}</td></tr>" for b in self.broken_links) + '</table>' if self.broken_links else '<p>✅ 没有发现死链！</p>'}
    </div>
    
    <div class="card">
        <h2>⚠️ Meta 问题</h2>
        {f'<table><tr><th>页面</th><th>问题</th></tr>' + "".join(f"<tr><td><a href='{escape(url)}'>{escape(url[:50])}...</a></td><td class='issue'>{escape(issue)}</td></tr>" for url, issue in all_issues) + '</table>' if all_issues else '<p>✅ Meta 标签都很好！</p>'}
    </div>
    
    <div class="card">
        <h2>📄 页面详情</h2>
        <table>
            <tr><th>URL</th><th>标题</th><th>描述长度</th><th>评分</th></tr>
            {"".join(f"<tr><td><a href='{escape(m['url'])}'>{escape(m['url'][:50])}...</a></td><td>{escape(m['title'][:30])}</td><td>{m['description_length']}</td><td>{m['score']}</td></tr>" for m in self.meta_data[:20])}
        </table>
    </div>
    
    <footer style="text-align: center; color: #64748b; margin-top: 40px;">
        <p>🤖 OpenClaw SEO Reporter - 自动化 SEO 巡检工具</p>
        <p><a href="https://miaoquai.com">妙趣AI</a> - AI 工具导航</p>
    </footer>
</body>
</html>'''
        
        return html
    
    def run(self, check_broken_links=False):
        """运行 SEO 巡检"""
        self.log(f"开始 SEO 巡检: {self.url}")
        
        # 创建输出目录
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 爬取网站
        self.crawl(self.url)
        
        self.log(f"爬取完成，共 {len(self.visited)} 个页面")
        
        # 检查死链
        if check_broken_links:
            links_to_check = list(self.visited)[:50]  # 限制检查数量
            self.check_broken_links(links_to_check)
        
        # 生成 sitemap
        sitemap = self.generate_sitemap()
        with open(os.path.join(self.output_dir, 'sitemap.xml'), 'w', encoding='utf-8') as f:
            f.write(sitemap)
            
        # 保存 JSON 数据
        with open(os.path.join(self.output_dir, 'meta-analysis.json'), 'w', encoding='utf-8') as f:
            json.dump(self.meta_data, f, ensure_ascii=False, indent=2)
            
        with open(os.path.join(self.output_dir, 'broken-links.json'), 'w', encoding='utf-8') as f:
            json.dump(self.broken_links, f, ensure_ascii=False, indent=2)
            
        # 生成 HTML 报告
        html_report = self.generate_html_report()
        with open(os.path.join(self.output_dir, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(html_report)
            
        self.log(f"报告生成完成: {self.output_dir}/index.html")
        
        return {
            'pages': len(self.visited),
            'broken_links': len(self.broken_links),
            'avg_score': sum(m['score'] for m in self.meta_data) / len(self.meta_data) if self.meta_data else 0
        }


def main():
    parser = argparse.ArgumentParser(description='OpenClaw SEO Reporter')
    parser.add_argument('url', help='要检查的网站 URL')
    parser.add_argument('--output', default='./seo-report', help='报告输出目录')
    parser.add_argument('--depth', type=int, default=3, help='爬取深度')
    parser.add_argument('--timeout', type=int, default=30, help='请求超时(秒)')
    parser.add_argument('--check-broken-links', action='store_true', help='启用死链检查')
    parser.add_argument('--verbose', action='store_true', help='显示详细日志')
    
    args = parser.parse_args()
    
    reporter = SEOReporter(
        url=args.url,
        output_dir=args.output,
        max_depth=args.depth,
        timeout=args.timeout
    )
    
    result = reporter.run(check_broken_links=args.check_broken_links)
    
    print(f"\n✅ SEO 巡检完成!")
    print(f"   页面数: {result['pages']}")
    print(f"   死链数: {result['broken_links']}")
    print(f"   平均分: {result['avg_score']:.1f}/100")


if __name__ == '__main__':
    main()
