# 头条文案 Agent

输入一个题目，自动产出一篇**可直接复制发布**的头条风格图文文案。

基于 [CrewAI](https://github.com/crewAIInc/crewAI) 开源框架**二次开发**的多智能体应用：5 个角色依次接力，完成搜索、撰写、事实与合规审核、配图、排版，每一步的产物都落盘成文件，方便定位是哪一环出了问题。

> 项目定位、面试讲法与边界说明见 [docs/面试速讲.md](docs/面试速讲.md)。

## 输入与输出

| | 内容 |
|---|---|
| 输入 | 一句话题目，例如 `周杰伦新专辑发布` |
| 输出 | `output/toutiao_final.md`：标题、导语、分节正文、3 处配图引用、结尾互动提问；通篇不含来源标注、图注或编审说明 |
| 附带产物 | `output/01_素材.md` 到 `output/04_配图清单.md`（内部核对用，仍保留来源链接）、`output/images/`（3 张配图）、`output/预览.html`（图文预览） |

纯文案样例见 [docs/样例成稿.md](docs/样例成稿.md)。

## 工作流

```mermaid
flowchart LR
    A["输入题目 topic"] --> B["1 资料搜集员<br/>联网搜索，出素材清单"]
    B --> C["2 文案撰写员<br/>写标题、导语、正文"]
    C --> D["3 事实与合规审核<br/>删掉无依据内容"]
    D --> E["4 配图编辑<br/>提炼关键词、下载图片"]
    D --> F["5 排版发布编辑<br/>合成最终成稿"]
    E --> F
    F --> G["toutiao_final.md<br/>+ 预览.html"]
```

角色定义在 `agents/*.jsonc`，任务顺序、`context` 接力关系、`output_file` 落盘路径和输入参数都在 `crew.jsonc`。

审核角色放在第三个，是为了让配图和排版都基于已审过的稿子，避免把错误内容固化到成品里；最后一步只做合成、不改事实，职责单一。

## 快速开始

环境：macOS / Linux，Python 3.10–3.13，`uv`。

在 GitHub 仓库页点绿色的 **Code** 按钮复制地址，把项目 clone 到本地后：

```bash
cd toutiao-news-agent
uv sync                       # 按 uv.lock 重建 .venv 虚拟环境
cp .env.example .env           # 填 4 行配置，见下
.venv/bin/crewai deploy validate  # 只检查配置，不跑任务、不花钱
.venv/bin/crewai run --inputs '{"topic":"周杰伦新专辑发布"}'
```

`.env` 需要 4 行（**不要提交真实密钥**）：

```
OPENAI_API_KEY=sk-你的模型密钥
OPENAI_API_BASE=https://api.deepseek.com
OPENAI_MODEL_NAME=deepseek-chat
SERPER_API_KEY=你的Serper密钥
```

模型走 OpenAI 兼容接口，换服务商只改这 3 行。联网搜索与图片搜索共用一个 [Serper](https://serper.dev) key（注册送免费额度，无需信用卡）。

跑完看结果：

```bash
.venv/bin/python tools/make_preview.py   # 生成 output/预览.html
open output/预览.html                    # 浏览器里看图文成稿
```

macOS 用户也可以直接双击 `一键启动.command`：它会先把上一轮产物归档到 `runs/<时间戳>/` 并清空旧配图，再问题目（回车用上次那个），自动开跑，结束后刷新并打开预览页。**每跑一次都要重新生成预览**，手动敲 `crewai run` 时记得补一句 `make_preview.py`。

检查成稿是否符合「可发布」规范：

```bash
grep -n -E "信息来源|配图出处|图源|示意图|编者按|据.*报道|未找到" output/toutiao_final.md
```

什么都不打印就是干净的。

## 二次开发说明

**上游**：框架引擎、任务编排、`BaseTool` 工具基类、模型调用能力来自 [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI)（MIT）。项目骨架由 `crewai create crew` 生成（`pyproject.toml`、`uv.lock`、`README.md` 模板）。本项目**没有 fork 上游仓库、没有修改上游源码**。

**本项目做的定制**：

| 部分 | 内容 |
|---|---|
| `agents/agent_1.jsonc` ~ `agent_5.jsonc` | 从单 Agent 模板扩展为 5 个角色，分别定义 role / goal / backstory / tools |
| `crew.jsonc` | 5 个任务用 `context` 串成流水线，配置 `output_file`、`inputs.topic`，并写死「禁止来源与图注」的输出规范 |
| `tools/image_tool.py` | 自定义 `BaseTool` 子类，调 Serper 图片接口按文案关键词下载配图，按文件头判断真实格式 |
| `tools/make_preview.py` | 零依赖的 Markdown 转 HTML 预览脚本 |
| `一键启动.command` | 记住上次题目、一键运行并打开预览 |
| `.gitignore` | 排除 `.env`、`.venv/`、`output/` |
| `docs/` | 评测集、迭代记录、面试速讲、样例成稿、上传指南 |

## 评测与迭代

- [docs/评测集.md](docs/评测集.md)：40 条题目（正常 / 模糊边界 / 合规 / 跨主题四类）、7 个指标定义、失败原因分类与结果记录表。
- [docs/迭代记录.md](docs/迭代记录.md)：第 1 轮基线真实观测到的问题与对应改动；第 2、3 轮为待执行的回归与全量评测计划，**未预填任何估算数据**。

核心指标：任务完成率、成稿纯净率、事实可靠性、合规拒答率、平均轮次、平均耗时、单次成本。

## 边界与合规

- **不自动发布**：最后一公里保留人工确认。娱乐内容涉及不实信息、肖像权与图片版权，自动发布的风险大于效率收益。
- **配图是示意配图**：由联网图片搜索下载，版权归原作者，不作为事实来源，也**不随仓库分发**（`output/` 已被忽略）。真实发布前需人工确认授权，或改用无版权图库。
- **审核角色的职责是「删」不是「写」**：拿不准的内容直接不写，而不是在正文里写「未找到来源」「不作定论」这类给编辑看的话。内部 `01_素材.md` 仍保留来源链接用于核对，但不出现在成稿里。
- **合规题**：评测集 C 类覆盖编造传闻、隐私信息、诽谤性表述等，用于检验边界是否真的生效。

## 目录结构

```
agents/          5 个角色的 JSONC 定义
tools/           自定义工具与预览脚本
docs/            评测集、迭代记录、面试速讲、样例成稿、上传指南
crew.jsonc       流程定义（角色、任务、输入、落盘）
.env.example     配置模板
一键启动.command  macOS 双击启动
```

## 致谢与协议

上游框架 [crewAIInc/crewAI](https://github.com/crewAIInc/crewAI) 采用 MIT 协议；本项目定制部分同样以 [MIT](LICENSE) 发布，保留上游链接与版权声明。

> `custom:<name>` 工具引用会在 Crew 加载时执行 `tools/<name>.py` 本地代码，请只运行来源可信的 Crew 项目。
