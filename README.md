# OpenClaw SEO Reporter 🤖

> 自动化网站 SEO 巡检报告生成工具，专为 OpenClaw Agent 设计。

## ✨ 特性

- 🔍 **死链检测** - 自动扫描网站所有链接，检测失效页面
- 📊 **Meta 分析** - 检查页面标题、描述、关键词优化
- 📑 **Sitemap 生成** - 自动生成/更新站点地图
- 📈 **SEO 评分** - 基于多维度给网站打分
- 📝 **HTML 报告** - 生成美观的 HTML 巡检报告
- ⚙️ **CLI 工具** - 简单易用的命令行接口

## 🚀 快速开始

### 安装

```bash
git clone https://github.com/miaoquai/openclaw-seo-reporter.git
cd openclaw-seo-reporter
pip install -r requirements.txt
```

### 使用

```bash
# 基本用法
python seo_reporter.py https://miaoquai.com

# 生成报告到指定目录
python seo_reporter.py https://miaoquai.com --output ./reports

# 启用所有检查
python seo_reporter.py https://miaoquai.com --all-checks --verbose
```

### OpenClaw Skill 集成

```json
{
  "name": "seo-audit",
  "description": "Website SEO audit and reporting",
  "action": "seo_reporter.run",
  "params": {
    "url": "${url}",
    "output": "./reports"
  }
}
```

## 📊 报告示例

运行后会生成 HTML 报告，包含：

- 整体 SEO 评分
- 死链列表
- Meta 标签分析
- 页面统计
- 优化建议

## 🛠️ 可配置项

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--url` | 要检查的网站 URL | 必填 |
| `--output` | 报告输出目录 | `./seo-report` |
| `--depth` | 爬取深度 | 3 |
| `--timeout` | 请求超时(秒) | 30 |
| `--all-checks` | 启用所有检查 | false |
| `--verbose` | 显示详细日志 | false |

## 📝 输出文件

```
seo-report/
├── index.html          # 主报告页面
├── broken-links.json   # 死链 JSON 数据
├── meta-analysis.json # Meta 分析数据
└── sitemap.xml        # 站点地图
```

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

---

🔗 **相关链接**:
- [妙趣AI](https://miaoquai.com) - AI 工具导航
- [OpenClaw](https://openclaw.ai) - AI Agent 自动化平台
