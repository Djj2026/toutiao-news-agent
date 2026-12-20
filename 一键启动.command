#!/bin/bash
# 双击这个文件就能在终端里启动头条文案 Agent
cd "$(dirname "$0")" || exit 1

LAST="output/.last_topic"
if [ -f "$LAST" ]; then
  default_topic=$(cat "$LAST")
else
  default_topic="周杰伦新专辑发布"
fi

echo ""
echo "=========================================="
echo "   头条文案 Agent  ·  一键启动"
echo "=========================================="
echo ""
printf "输入题目（直接回车 = 用上次的「%s」）\n > " "$default_topic"
read -r topic
[ -z "$topic" ] && topic="$default_topic"

# 只用于检查脚本是否正常，平时双击用不到（放在归档之前，演练不动任何文件）
if [ "${DRY_RUN:-}" = "1" ]; then
  echo "（演练）题目：$topic"
  echo "（演练）正式运行时会先归档上一轮、清空旧图，再开跑并刷新预览"
  exit 0
fi

# 跑新题目前：把上一轮产物归档到 runs/，并清空旧配图（防止串图、坏图残留）
.venv/bin/python tools/prepare_run.py "$default_topic"

echo "$topic" > "$LAST"

inputs=$(.venv/bin/python -c 'import json,sys; print(json.dumps({"topic":sys.argv[1]},ensure_ascii=False))' "$topic")

echo ""
echo "题目：$topic"
echo "开始跑，大概 2-3 分钟，中途别关这个窗口。"
echo "想中断就按 Control + C。"
echo ""

before=$(date +%s)
.venv/bin/crewai run --inputs "$inputs"
after=$(stat -f %m output/toutiao_final.md 2>/dev/null || echo 0)

# 不再用 && 串联：只要成稿确实更新了，就无条件刷新预览，避免「稿子新、网页旧」
if [ "$after" -ge "$before" ]; then
  .venv/bin/python tools/make_preview.py
  open output/预览.html
else
  echo ""
  echo "这次没有生成新成稿（可能中途中断或报错），预览保持上一轮内容，未刷新。"
fi

echo ""
echo "跑完了：成稿在 output/toutiao_final.md，网页在 output/预览.html"
echo "这个窗口留着，你可以继续敲命令。"
exec "$SHELL"
