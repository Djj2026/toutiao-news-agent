import os
import json
import urllib.request

from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class ImageToolInput(BaseModel):
    keyword: str = Field(..., description="配图搜索关键词，一个简短短语，尽量用稿件里的具体人名、作品名或事件名")
    index: int = Field(1, description="第几张图，用于命名文件，1 到 3")


def image_ext(content: bytes) -> str | None:
    """按文件头判断是不是真图片，返回后缀；不是图片返回 None。"""
    if content[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if content[:3] == b"\xff\xd8\xff":
        return "jpg"
    if content[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "webp"
    return None


def relevance(keyword: str, title: str) -> float:
    """关键词与图片标题的字面重合度，用来在几条候选里挑更贴题的一张。"""
    a, b = set(keyword), set(title)
    return len(a & b) / max(len(a), 1)


class ImageTool(BaseTool):
    name: str = "Article Image Finder"
    description: str = (
        "根据关键词搜索一张与文案相关的配图，下载到 output/images/ 目录，"
        "返回本地图片相对路径和图片标题，供排版时插入文章。"
    )
    args_schema: type[BaseModel] = ImageToolInput

    def _run(self, keyword: str, index: int = 1) -> str:
        api_key = os.getenv("SERPER_API_KEY", "")
        if not api_key:
            return "错误：.env 里没有 SERPER_API_KEY"

        out_dir = os.path.join("output", "images")
        os.makedirs(out_dir, exist_ok=True)

        req = urllib.request.Request(
            "https://google.serper.dev/images",
            data=json.dumps({"q": keyword, "num": 5}).encode("utf-8"),
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            return f"图片搜索失败（{keyword}）：{e}"

        candidates = data.get("images", [])
        if not candidates:
            return f"没找到与「{keyword}」相关的图片"

        # 先按「标题与关键词的字面重合度」排序，再逐条尝试下载
        candidates = sorted(
            candidates,
            key=lambda x: relevance(keyword, x.get("title", "")),
            reverse=True,
        )

        problems = []
        for item in candidates[:5]:
            url = item.get("imageUrl") or item.get("thumbnailUrl") or ""
            if not url:
                continue
            try:
                img_req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(img_req, timeout=20) as r:
                    ctype = r.headers.get("Content-Type", "")
                    content = r.read()
            except Exception as e:
                problems.append(f"下载失败 {type(e).__name__}")
                continue

            # 关键：很多图片站会返回反爬页面/验证码页，内容是 HTML。
            # 以前会把这个 HTML 当成图片存成 .jpg，网页里第一张图就永远打不开。
            ext = image_ext(content)
            if ext is None or (ctype and not ctype.startswith("image/")):
                problems.append(f"非图片内容({ctype or '未知'})")
                continue

            filename = f"img_{index}.{ext}"
            with open(os.path.join(out_dir, filename), "wb") as f:
                f.write(content)

            title = item.get("title", "")
            return (
                f"关键词：{keyword}\n"
                f"本地图片路径：images/{filename}\n"
                f"图片标题（仅供你判断相关性，不要写进稿件）：{title}\n"
                f"说明：图片已保存到 output/images/，排版时直接引用该相对路径。"
            )

        return f"「{keyword}」的候选都不是可用图片（{'；'.join(problems[:3])}），跳过该组配图"


image_tool = ImageTool()
