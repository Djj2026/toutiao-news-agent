"""跑新题目之前：把上一轮的产物归档，并清空旧配图。

用法（在项目根目录敲）：
    .venv/bin/python tools/prepare_run.py "上一轮的题目"
    .venv/bin/python tools/prepare_run.py "上一轮的题目" --no-clean   # 只归档不清空

归档到 runs/<时间戳>/，包含 5 个 md、预览.html、images/ 和 meta.json。
清空是为了避免不同批次图片后缀不同时留下旧文件，导致成稿串图或引用到坏图。
"""
import datetime
import json
import pathlib
import shutil
import sys

OUT = pathlib.Path("output")
RUNS = pathlib.Path("runs")


def main() -> None:
    topic = sys.argv[1] if len(sys.argv) > 1 else ""
    no_clean = "--no-clean" in sys.argv

    if not OUT.exists():
        print("没有 output/，跳过归档")
        return

    files = [p for p in OUT.iterdir() if p.is_file() and p.suffix in (".md", ".html")]
    img_dir = OUT / "images"
    imgs = sorted(img_dir.glob("img_*")) if img_dir.exists() else []

    if not files and not imgs:
        print("没有上一轮产物，跳过归档")
        return

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = RUNS / stamp
    (dest / "images").mkdir(parents=True, exist_ok=True)
    for p in files:
        shutil.copy2(p, dest / p.name)
    for p in imgs:
        shutil.copy2(p, dest / "images" / p.name)
    (dest / "meta.json").write_text(
        json.dumps({"topic": topic, "archived_at": stamp}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"上一轮已归档到 {dest}/（题目：{topic or '未记录'}）")

    if no_clean:
        print("--no-clean：保留当前 output/images/，不清空")
        return

    for p in imgs:
        p.unlink()
    print(f"已清空 {len(imgs)} 张旧配图，避免和这一轮串图")


if __name__ == "__main__":
    main()
