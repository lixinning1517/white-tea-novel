# 白茶手记 · 《暗恋，是胆小鬼的最强言灵》许霜线阅读博客

这是一个专为 **GitHub Pages** 打造的极简静态小说阅读博客，零框架依赖，支持手机、平板和电脑自适应阅读（米白/白茶护眼/夜间三套主题、宋体/黑体切换、字号调节、自动记录上次阅读进度、按卷目录检索与键盘翻页）。

## 一、如何上线到 GitHub Pages（3 分钟完成）

1. 在 GitHub 上新建一个公开仓库（例如 `white-tea-novel`）。
2. 将本压缩包解压后的全部文件（包含隐藏目录 `.github/`）推送到该仓库的 `main` 分支：
   ```bash
   git init
   git add .
   git commit -m "init white-tea novel blog"
   git branch -M main
   git remote add origin https://github.com/lixinning1517/你的仓库名.git
   git push -u origin main
   ```
3. 打开仓库的 **Settings → Pages → Build and deployment → Source**，选择 **GitHub Actions**。
4. 等待约 30 秒，Actions 自动构建并部署完成后，访问 `https://lixinning1517.github.io/你的仓库名/` 即可分享给别人阅读！

## 二、日常追更如何发布新章节

每天晚上自动连载生成新的章节（例如 `第092-093章.txt`）后，你只需要做一件事：

- 把新的 `.txt` 文件直接放进仓库的 `chapters/` 目录（直接在 GitHub 网页端点 `Add file → Upload files` 上传也可以！），提交到 `main` 分支。
- **GitHub Actions 会自动运行 `scripts/build_index.py`**，自动识别所有 `第X章 标题`、更新字数统计与卷目录，并重新部署页面，完全不需要手改任何 HTML 或 JSON！

## 三、本地预览方法

```bash
python3 scripts/build_index.py
python3 -m http.server 8000
```
浏览器打开 `http://localhost:8000` 即可预览。
