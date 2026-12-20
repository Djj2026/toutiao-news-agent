"""把 output/toutiao_final.md 变成一个能双击打开、能看见配图的网页。

用法（在项目根目录敲）：
    .venv/bin/python tools/make_preview.py
生成 output/预览.html，用浏览器打开即可。

注意：每次跑完 crewai run 都必须再跑一次这个脚本，预览才会跟上新成稿。
"""
import datetime
import html
import os
import re

SRC = os.path.join("output", "toutiao_final.md")
DST = os.path.join("output", "预览.html")


def is_real_image(path: str) -> bool:
    """确认引用到的文件确实是图片，不是反爬页面或空文件。"""
    try:
        with open(path, "rb") as f:
            head = f.read(12)
    except OSError:
        return False
    return (
        head[:8] == b"\x89PNG\r\n\x1a\n"
        or head[:3] == b"\xff\xd8\xff"
        or head[:6] in (b"GIF87a", b"GIF89a")
        or (head[:4] == b"RIFF" and head[8:12] == b"WEBP")
    )


def inline(text: str) -> str:
    text = html.escape(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)


def to_html(md: str) -> tuple[str, str]:
    out = []
    title = "头条成稿预览"
    for line in md.split("\n"):
        line = line.rstrip()
        if not line:
            continue
        m = re.match(r"^!\[(.*?)\]\((.*?)\)$", line)
        if m:
            src = m.group(2)
            full = os.path.join("output", src)
            if is_real_image(full):
                out.append(
                    f'<figure><img src="{html.escape(src)}" '
                    f'alt="{html.escape(m.group(1))}"></figure>'
                )
            else:
                out.append(
                    f'<figure class="warn">配图缺失或不是有效图片：{html.escape(src)}'
                    f'（重跑一次，或检查 output/images/）</figure>'
                )
        elif line.startswith("## "):
            out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("# "):
            title = line[2:].strip()
            out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("- "):
            out.append(f"<li>{inline(line[2:])}</li>")
        else:
            out.append(f"<p>{inline(line)}</p>")
    return "\n".join(out), title


CSS = """
:root { color-scheme: light; }
body { margin:0; padding:40px 20px 80px; background:#f5f6f8;
       font-family:-apple-system,"PingFang SC","Helvetica Neue",sans-serif; }
.article { max-width:760px; margin:0 auto; background:#fff; padding:48px 56px 64px;
           border-radius:12px; box-shadow:0 4px 24px rgba(0,0,0,.06); }
h1 { font-size:30px; line-height:1.4; color:#1a1a1a; margin:0 0 26px; }
h2 { font-size:21px; color:#1a1a1a; margin:38px 0 16px; padding-left:12px;
     border-left:4px solid #e8453c; }
p { font-size:17px; line-height:1.95; color:#333; margin:0 0 18px; }
strong { color:#111; }
figure { margin:26px 0; text-align:center; }
img { max-width:100%; border-radius:8px; box-shadow:0 2px 12px rgba(0,0,0,.10); }
.warn { font-size:13px; color:#b45309; background:#fffbeb; padding:14px;
        border-radius:8px; text-align:left; }
"""


def main() -> None:
    if not os.path.exists(SRC):
        raise SystemExit(f"找不到 {SRC}，先跑一次 crewai run")
    body, title = to_html(open(SRC, encoding="utf-8").read())
    page = (
        "<!DOCTYPE html>\n<html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        f"<title>{html.escape(title)}</title><style>" + CSS + "</style></head><body>"
        "<div class=\"article\">" + body + "</div></body></html>"
    )
    os.makedirs("output", exist_ok=True)
    with open(DST, "w", encoding="utf-8") as f:
        f.write(page)
    src_time = datetime.datetime.fromtimestamp(os.path.getmtime(SRC)).strftime("%H:%M:%S")
    print(f"已生成 {DST}")
    print(f"对应成稿：{title}（文件修改时间 {src_time}）")
    print("在终端敲： open output/预览.html   就能在浏览器里看到图文成稿")


if __name__ == "__main__":
    main()
