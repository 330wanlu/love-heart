#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成可在微信中发送、点开即看的爱心动画 HTML。

用法:
  python generate_love.py                          # 默认文案，输出 index.html
  python generate_love.py -t "小宝贝" -s "想你了"   # 自定义标题和副标题
  python generate_love.py --share                  # 临时链接（需保持窗口打开）
  python generate_love.py --deploy                 # 永久链接（推荐，只需登录 GitHub 一次）
"""

from __future__ import annotations

import argparse
import html
import http.server
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

PYTHON_DIR = Path(r"e:\AI\python")
CLOUDFLARED_PATH = PYTHON_DIR / "tools" / "cloudflared.exe"
CLOUDFLARED_URL = (
    "https://github.com/cloudflare/cloudflared/releases/download/"
    "2024.12.2/cloudflared-windows-amd64.exe"
)
DEFAULT_REPO_NAME = "love-heart"
PROJECT_ROOT = Path(__file__).parent
LINK_FILE = PROJECT_ROOT / "output" / "永久链接.txt"

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <title>{page_title}</title>
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
      overflow: hidden;
      background: radial-gradient(ellipse at 50% 30%, #2a0a18 0%, #0d0510 45%, #050208 100%);
      font-family: "PingFang SC", "Microsoft YaHei", sans-serif;
      cursor: pointer;
      user-select: none;
      -webkit-tap-highlight-color: transparent;
    }}
    canvas {{ display: block; position: fixed; inset: 0; }}
    .overlay {{
      position: fixed; inset: 0;
      display: flex; flex-direction: column;
      align-items: center; justify-content: center;
      pointer-events: none; z-index: 10;
    }}
    .title {{
      font-size: clamp(1.6rem, 5vw, 2.8rem);
      font-weight: 300; letter-spacing: 0.35em;
      color: rgba(255, 200, 220, 0.95);
      text-shadow: 0 0 30px rgba(255, 100, 150, 0.6);
      animation: glow 2.4s ease-in-out infinite;
      margin-bottom: 0.5rem;
    }}
    .subtitle {{
      font-size: clamp(0.85rem, 2.5vw, 1.1rem);
      color: rgba(255, 180, 200, 0.55);
      letter-spacing: 0.2em;
      animation: fade 3s ease-in-out infinite;
    }}
    .hint {{
      position: fixed; bottom: 2rem; left: 50%;
      transform: translateX(-50%);
      font-size: 0.75rem;
      color: rgba(255, 160, 180, 0.35);
      letter-spacing: 0.15em;
      pointer-events: none;
      animation: fade 2s ease-in-out infinite;
    }}
    @keyframes glow {{
      0%, 100% {{ opacity: 0.85; transform: scale(1); }}
      50% {{ opacity: 1; transform: scale(1.02); }}
    }}
    @keyframes fade {{
      0%, 100% {{ opacity: 0.4; }}
      50% {{ opacity: 0.85; }}
    }}
  </style>
</head>
<body>
  <canvas id="c"></canvas>
  <div class="overlay">
    <div class="title">{title}</div>
    <div class="subtitle">{subtitle}</div>
  </div>
  <div class="hint">点击屏幕 · 释放更多爱心</div>
  <script>
    const canvas = document.getElementById("c");
    const ctx = canvas.getContext("2d");
    const HEART = "{heart_color}";
    const GLOW = "{glow_color}";
    let W, H, cx, cy, beat = 0;
    const particles = [], floatHearts = [], bursts = [], stars = [];

    function resize() {{
      W = canvas.width = window.innerWidth;
      H = canvas.height = window.innerHeight;
      cx = W / 2; cy = H / 2 - H * 0.06;
    }}

    function heartPoint(t, scale) {{
      const x = 16 * Math.pow(Math.sin(t), 3);
      const y = -(13 * Math.cos(t) - 5 * Math.cos(2*t) - 2 * Math.cos(3*t) - Math.cos(4*t));
      return {{ x: x * scale, y: y * scale }};
    }}

    function initParticles() {{
      particles.length = 0;
      const scale = Math.min(W, H) * 0.018;
      for (let t = 0; t < Math.PI * 2; t += 0.04) {{
        const p = heartPoint(t, scale);
        particles.push({{ bx: p.x, by: p.y, x: p.x, y: p.y,
          size: 1.5 + Math.random() * 2, phase: Math.random() * 6.28, speed: 0.02 + Math.random() * 0.03 }});
      }}
      for (let i = 0; i < 120; i++) {{
        const t = Math.random() * Math.PI * 2, r = Math.random() * 0.85;
        const p = heartPoint(t, scale * r);
        particles.push({{ bx: p.x, by: p.y, x: p.x, y: p.y,
          size: 1 + Math.random() * 1.5, phase: Math.random() * 6.28, speed: 0.015 + Math.random() * 0.025 }});
      }}
    }}

    function initStars() {{
      stars.length = 0;
      for (let i = 0; i < 80; i++) {{
        stars.push({{ x: Math.random()*W, y: Math.random()*H,
          size: Math.random()*1.5+0.3, twinkle: Math.random()*6.28 }});
      }}
    }}

    function spawnFloatHeart() {{
      floatHearts.push({{
        x: Math.random()*W, y: H+20,
        size: 8+Math.random()*14, speed: 0.4+Math.random()*1.2,
        drift: (Math.random()-0.5)*0.6, rot: Math.random()*6.28,
        rotSpeed: (Math.random()-0.5)*0.02,
        alpha: 0.3+Math.random()*0.5, hue: 330+Math.random()*30
      }});
    }}

    function burst(x, y) {{
      for (let i = 0; i < 18; i++) {{
        const angle = (Math.PI*2*i)/18 + Math.random()*0.3;
        const speed = 2+Math.random()*4;
        bursts.push({{ x, y, vx: Math.cos(angle)*speed, vy: Math.sin(angle)*speed-1,
          size: 4+Math.random()*6, life: 1, decay: 0.012+Math.random()*0.008,
          hue: 330+Math.random()*40 }});
      }}
    }}

    function drawMiniHeart(x, y, size, alpha, hue) {{
      ctx.save(); ctx.translate(x, y); ctx.globalAlpha = alpha;
      ctx.fillStyle = "hsl("+hue+",85%,65%)";
      ctx.beginPath();
      const s = size/16;
      ctx.moveTo(0, s*4);
      ctx.bezierCurveTo(-s*16,-s*8,-s*16,s*8,0,s*16);
      ctx.bezierCurveTo(s*16,s*8,s*16,-s*8,0,s*4);
      ctx.fill(); ctx.restore();
    }}

    function draw() {{
      ctx.clearRect(0,0,W,H);
      const grd = ctx.createRadialGradient(cx,cy,0,cx,cy,Math.min(W,H)*0.5);
      grd.addColorStop(0,"rgba(255,60,100,0.08)");
      grd.addColorStop(1,"rgba(0,0,0,0)");
      ctx.fillStyle = grd; ctx.fillRect(0,0,W,H);

      for (const s of stars) {{
        s.twinkle += 0.03;
        ctx.fillStyle = "rgba(255,220,230,"+(0.2+Math.sin(s.twinkle)*0.15)+")";
        ctx.beginPath(); ctx.arc(s.x,s.y,s.size,0,6.28); ctx.fill();
      }}

      beat += 0.06;
      const pulse = 1 + Math.sin(beat)*0.06 + Math.sin(beat*2.1)*0.02;

      for (const p of particles) {{
        p.phase += p.speed;
        const w = Math.sin(p.phase)*1.5;
        p.x = p.bx*pulse + w*0.3; p.y = p.by*pulse + w*0.3;
        ctx.beginPath(); ctx.arc(cx+p.x,cy+p.y,p.size*pulse,0,6.28);
        ctx.fillStyle = HEART; ctx.globalAlpha = 0.6+Math.sin(beat)*0.2; ctx.fill();
      }}

      ctx.globalAlpha = 0.15+Math.sin(beat)*0.08;
      ctx.shadowColor = GLOW; ctx.shadowBlur = 40+Math.sin(beat)*15;
      ctx.fillStyle = HEART; ctx.beginPath();
      const gs = Math.min(W,H)*0.018*pulse;
      for (let t = 0; t <= 6.28; t += 0.05) {{
        const p = heartPoint(t, gs);
        t === 0 ? ctx.moveTo(cx+p.x,cy+p.y) : ctx.lineTo(cx+p.x,cy+p.y);
      }}
      ctx.closePath(); ctx.fill(); ctx.shadowBlur = 0; ctx.globalAlpha = 1;

      for (let i = floatHearts.length-1; i >= 0; i--) {{
        const h = floatHearts[i]; h.y -= h.speed; h.x += h.drift; h.rot += h.rotSpeed;
        ctx.save(); ctx.translate(h.x,h.y); ctx.rotate(h.rot);
        drawMiniHeart(0,0,h.size,h.alpha,h.hue); ctx.restore();
        if (h.y < -30) floatHearts.splice(i,1);
      }}

      for (let i = bursts.length-1; i >= 0; i--) {{
        const b = bursts[i]; b.x += b.vx; b.y += b.vy; b.vy += 0.05; b.life -= b.decay;
        if (b.life <= 0) {{ bursts.splice(i,1); continue; }}
        drawMiniHeart(b.x,b.y,b.size*b.life,b.life*0.8,b.hue);
      }}
      requestAnimationFrame(draw);
    }}

    resize(); initParticles(); initStars(); draw();
    window.addEventListener("resize", () => {{ resize(); initParticles(); initStars(); }});
    setInterval(spawnFloatHeart, 600);
    function tap(e) {{
      const x = e.clientX ?? e.touches?.[0]?.clientX;
      const y = e.clientY ?? e.touches?.[0]?.clientY;
      if (x != null) burst(x, y);
    }}
    canvas.addEventListener("click", tap);
    canvas.addEventListener("touchstart", (e) => {{ e.preventDefault(); tap(e); }}, {{ passive: false }});
  </script>
</body>
</html>
"""


def get_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def generate_html(
    title: str = "永远爱你",
    subtitle: str = "每一颗心，都是我想你的证明",
    page_title: str = "给你的一颗心",
    heart_color: str = "#ff4d7a",
    glow_color: str = "#ff8fab",
) -> str:
    return HTML_TEMPLATE.format(
        title=html.escape(title),
        subtitle=html.escape(subtitle),
        page_title=html.escape(page_title),
        heart_color=html.escape(heart_color),
        glow_color=html.escape(glow_color),
    )


def write_output(content: str, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    return output_path.resolve()


def start_http_server(directory: Path, port: int) -> socketserver.TCPServer:
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(directory), **kwargs)

        def log_message(self, format, *args):
            pass

    class ReuseServer(socketserver.TCPServer):
        allow_reuse_address = True

    httpd = ReuseServer(("0.0.0.0", port), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


def ensure_cloudflared() -> Path:
    if CLOUDFLARED_PATH.exists():
        return CLOUDFLARED_PATH

    CLOUDFLARED_PATH.parent.mkdir(parents=True, exist_ok=True)
    print("正在下载分享工具 cloudflared（仅首次需要）...")
    urllib.request.urlretrieve(CLOUDFLARED_URL, CLOUDFLARED_PATH)
    print(f"已保存: {CLOUDFLARED_PATH}")
    return CLOUDFLARED_PATH


def extract_tunnel_url(text: str) -> str | None:
    match = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", text)
    return match.group(0) if match else None


def share_online(file_path: Path, port: int) -> None:
    directory = file_path.parent
    filename = file_path.name
    httpd = start_http_server(directory, port)
    local_ip = get_local_ip()
    lan_url = f"http://{local_ip}:{port}/{filename}"

    print("\n" + "=" * 52, flush=True)
    print("  正在创建微信可打开的链接...", flush=True)
    print("=" * 52, flush=True)

    try:
        cloudflared = ensure_cloudflared()
    except Exception as exc:
        print(f"\n下载分享工具失败: {exc}", flush=True)
        print(f"\n备用方案 — 手机和电脑连同一 WiFi，发这条链接:", flush=True)
        print(f"  {lan_url}", flush=True)
        print("\n按 Ctrl+C 停止\n", flush=True)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            pass
        finally:
            httpd.shutdown()
        return

    proc = subprocess.Popen(
        [str(cloudflared), "tunnel", "--url", f"http://127.0.0.1:{port}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    public_url: str | None = None
    url_ready = threading.Event()

    def read_tunnel_output() -> None:
        nonlocal public_url
        assert proc.stdout is not None
        for line in proc.stdout:
            found = extract_tunnel_url(line)
            if found:
                public_url = found
                url_ready.set()
                return

    reader = threading.Thread(target=read_tunnel_output, daemon=True)
    reader.start()
    url_ready.wait(timeout=60)

    print("\n" + "=" * 52, flush=True)
    print("  微信分享链接（复制发给女朋友，点开即可）", flush=True)
    print("=" * 52, flush=True)
    if public_url:
        share_url = public_url if filename == "index.html" else f"{public_url}/{filename}"
        print(f"\n  {share_url}\n", flush=True)
        print("操作步骤:", flush=True)
        print("  1. 复制上面整行链接", flush=True)
        print("  2. 打开微信 → 粘贴到聊天框 → 发送", flush=True)
        print("  3. 她直接点击链接就能看动画", flush=True)
        print("\n注意: 关闭本窗口后链接失效；分享期间请保持电脑联网。", flush=True)
    else:
        print("\n公网链接创建失败，请用同 WiFi 链接:", flush=True)
        print(f"  {lan_url}", flush=True)

    print("\n按 Ctrl+C 停止分享\n", flush=True)
    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
    finally:
        httpd.shutdown()


def run_cmd(cmd: list[str], *, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=check,
    )


def gh_authenticated() -> bool:
    return run_cmd(["gh", "auth", "status"], check=False).returncode == 0


def gh_username() -> str:
    result = run_cmd(["gh", "api", "user", "-q", ".login"])
    return result.stdout.strip()


def repo_exists(username: str, repo_name: str) -> bool:
    result = run_cmd(
        ["gh", "api", f"repos/{username}/{repo_name}", "-q", ".name"],
        check=False,
    )
    return result.returncode == 0


def enable_github_pages(username: str, repo_name: str) -> None:
    run_cmd(
        [
            "gh", "api", f"repos/{username}/{repo_name}/pages",
            "-X", "POST",
            "-f", "build_type=legacy",
            "-f", "source[branch]=main",
            "-f", "source[path]=/",
        ],
        check=False,
    )


def prepare_deploy_repo(html_path: Path) -> None:
    shutil.copy(html_path, PROJECT_ROOT / "index.html")

    if not (PROJECT_ROOT / ".git").exists():
        run_cmd(["git", "init"], cwd=PROJECT_ROOT)
        run_cmd(["git", "branch", "-M", "main"], cwd=PROJECT_ROOT)

    run_cmd(["git", "add", "-A"], cwd=PROJECT_ROOT)
    status = run_cmd(["git", "status", "--porcelain"], cwd=PROJECT_ROOT, check=False)
    if not status.stdout.strip():
        print("没有新变化，跳过提交。", flush=True)
        return

    run_cmd(
        ["git", "-c", "user.name=love-bot", "-c", "user.email=love@local", "commit", "-m", "update love page and scripts"],
        cwd=PROJECT_ROOT,
    )


def push_deploy_repo(repo_name: str) -> None:
    username = gh_username()
    remote_url = f"https://github.com/{username}/{repo_name}.git"

    if run_cmd(["git", "remote", "get-url", "origin"], cwd=PROJECT_ROOT, check=False).returncode != 0:
        run_cmd(["git", "remote", "add", "origin", remote_url], cwd=PROJECT_ROOT)

    if repo_exists(username, repo_name):
        result = run_cmd(["git", "push", "-u", "origin", "main"], cwd=PROJECT_ROOT, check=False)
        if result.returncode != 0:
            print("远程历史不一致，正在同步完整项目...", flush=True)
            run_cmd(["git", "push", "-u", "origin", "main", "--force"], cwd=PROJECT_ROOT)
    else:
        run_cmd(
            ["gh", "repo", "create", repo_name, "--public", "--source", str(PROJECT_ROOT), "--remote", "origin", "--push"],
        )


def deploy_permanent(html_path: Path, repo_name: str) -> str | None:
    if not gh_authenticated():
        print("\n" + "=" * 52, flush=True)
        print("  首次发布需要先登录 GitHub（只需一次）", flush=True)
        print("=" * 52, flush=True)
        print("\n请在终端运行:", flush=True)
        print("  gh auth login", flush=True)
        print("\n按提示选择 GitHub.com → HTTPS → 浏览器登录。", flush=True)
        print("登录完成后，重新双击「永久发布.bat」。", flush=True)
        return None

    print("\n正在上传到 GitHub Pages...", flush=True)
    prepare_deploy_repo(html_path)
    push_deploy_repo(repo_name)

    username = gh_username()
    enable_github_pages(username, repo_name)

    url = f"https://{username}.github.io/{repo_name}/"
    LINK_FILE.parent.mkdir(parents=True, exist_ok=True)
    LINK_FILE.write_text(
        f"永久链接: {url}\n"
        f"仓库地址: https://github.com/{username}/{repo_name}\n",
        encoding="utf-8",
    )

    print("\n" + "=" * 52, flush=True)
    print("  永久链接已发布（关掉电脑也能打开）", flush=True)
    print("=" * 52, flush=True)
    print(f"\n  {url}\n", flush=True)
    print("微信发送:", flush=True)
    print("  复制上面链接 → 粘贴到微信 → 发送 → 她点开即可", flush=True)
    print("\n说明:", flush=True)
    print("  · 首次发布约 1~2 分钟后生效", flush=True)
    print("  · 链接已保存到 output/永久链接.txt", flush=True)
    print("  · 修改文案后重新运行「永久发布.bat」即可更新", flush=True)
    return url


def serve_file(file_path: Path, port: int) -> None:
    directory = file_path.parent
    filename = file_path.name
    httpd = start_http_server(directory, port)
    local_ip = get_local_ip()
    url = f"http://{local_ip}:{port}/{filename}"

    print("\n" + "=" * 50)
    print("  局域网预览已启动")
    print("=" * 50)
    print(f"  电脑: http://127.0.0.1:{port}/{filename}")
    print(f"  手机同 WiFi: {url}")
    print("\n  微信里发链接比发文件更好打开，推荐用 --share")
    print("\n  按 Ctrl+C 停止\n")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        httpd.shutdown()


def main() -> int:
    parser = argparse.ArgumentParser(description="生成微信可分享的爱心动画 HTML")
    parser.add_argument("-t", "--title", default="永远爱你", help="主标题，如：小宝贝")
    parser.add_argument("-s", "--subtitle", default="每一颗心，都是我想你的证明", help="副标题")
    parser.add_argument("--page-title", default="给你的一颗心", help="浏览器标签页标题")
    parser.add_argument("-o", "--output", default="index.html", help="输出文件名")
    parser.add_argument("--share", action="store_true", help="临时公网链接（需保持窗口打开）")
    parser.add_argument("--deploy", action="store_true", help="发布永久链接到 GitHub Pages（推荐）")
    parser.add_argument("--repo-name", default=DEFAULT_REPO_NAME, help=f"GitHub 仓库名（默认 {DEFAULT_REPO_NAME}）")
    parser.add_argument("--serve", action="store_true", help="同 WiFi 局域网预览")
    parser.add_argument("--port", type=int, default=8765, help="本地服务端口（默认 8765）")
    parser.add_argument("--open", action="store_true", help="生成后在浏览器中打开")
    args = parser.parse_args()

    out_path = Path(args.output)
    if not out_path.is_absolute() and out_path.parent == Path("."):
        out_path = Path(__file__).parent / "output" / args.output

    content = generate_html(
        title=args.title,
        subtitle=args.subtitle,
        page_title=args.page_title,
    )
    saved = write_output(content, out_path)

    print(f"已生成: {saved}")
    print(f"  标题: {args.title}")
    print(f"  副标题: {args.subtitle}")

    if args.deploy:
        deploy_permanent(saved, args.repo_name)
    elif args.share:
        share_online(saved, args.port)
    elif args.serve:
        serve_file(saved, args.port)
    else:
        print("\n微信推荐发链接，不要发 HTML 文件（手机很难打开）")
        print("  永久链接: 双击「永久发布.bat」（推荐）")
        print("  临时链接: 双击「微信分享.bat」")

    if args.open and not args.share:
        webbrowser.open(saved.as_uri())

    return 0


if __name__ == "__main__":
    sys.exit(main())
