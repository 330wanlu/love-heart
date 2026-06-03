# 爱心动画 · Love Heart

用 Python 生成可在微信中分享的爱心动画页面。

## 在线预览

https://330wanlu.github.io/love-heart/

## 本地使用

```bash
# 生成动画 HTML
python generate_love.py -t "永远爱你" -s "想你了，我的小宝贝"

# 发布永久链接到 GitHub Pages
python generate_love.py --deploy

# 临时分享（需保持窗口打开）
python generate_love.py --share
```

Windows 可直接双击：

- `永久发布.bat` — 发布永久链接（推荐）
- `微信分享.bat` — 临时链接
- `生成爱心.bat` — 本地预览

## 文件说明

| 文件 | 说明 |
|------|------|
| `generate_love.py` | 主程序，生成 HTML 并支持发布 |
| `index.html` | GitHub Pages 展示的动画页面 |
| `*.bat` | Windows 一键脚本 |
