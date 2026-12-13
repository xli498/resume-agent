# Resume Agent

![简历工作台，左侧输入基础简历，右侧对照岗位描述](docs/workbench.png)

[原版演示视频（20 秒）](docs/demo-20s.mp4) · [启动工作台](#本地工作台)

一个以真实性门禁为核心的简历与岗位匹配 Agent：读取候选人简历和岗位 JD，生成匹配分析、定向简历草稿、证据映射报告，并可选渲染带照片的简历图片。

> 当前定位：可审计的个人项目 / Demo。它不会替候选人核实事实，也不保证 ATS 评分、面试结果或录用结果。投递前必须由本人复核所有时间、数字、职责和成果。

## 特性

- 纯 Python 默认工作流；不依赖 LangGraph 即可运行
- 可选 `--workflow langgraph` 编排路径
- `sales` 商务销售稳重模板与 `ats` 单栏模板
- JD 动态关键词抽取、中英文词边界匹配和通用噪声过滤
- 复杂 JD 仅抽取可审计的已知能力概念与英文工具/证书名，不把标题、连接词或残句生成要求
- 岗位要求按硬性条件、优先条件和岗位职责分类，并映射到事实编号
- 对证据不足的要求生成待确认问题，确认前不会写入简历
- 逐条改写差异报告展示建议、证据及采纳或拒绝结果
- 禁止把 JD 要求、模型建议或推测直接写成候选人事实
- 数字、日期、强断言真实性门禁
- 最终简历逐条证据映射：直接命中、部分命中、需人工核对
- 原始简历事实账本（`F001...`）与模型改写 `evidence_ids` 强制绑定
- LangGraph 真实节点：事实提取、岗位分析、改写证据校验、定稿、真实性校验
- 图片动态高度、超长英文拆行、照片碰撞与边界检查
- 可同步生成 ATS Markdown、单页 A4 PDF、PNG 预览和 QA 报告
- 参考简历交付版式：白底单栏、右上竖版照片、模块标题下浅灰横线、宽边距
- 正文不低于约 10.5pt；一页放不下时明确要求精简低相关内容，不靠极小字号硬塞
- `--job-title` 可精确覆盖顶部“求职方向”；原始求职意向、工作职位或奖项中的真实“实习生”文本仍按事实保留
- 照片保持原比例，并自动裁掉证件照右侧近乎纯黑的附加画布
- 项目改写优先呈现技术/架构、核心实现、安全边界和验证结果；缺证据的维度自动省略
- 交付包写入版本化快照目录，并通过 `current-release.json` 单文件切换权威版本
- 每次运行清理本轮运行产物并生成 `run-manifest.json` 与外置校验文件 `run-manifest.sha256`
- LLM 接口错误脱敏；不输出响应正文、提示词或密钥
- 运行时不落盘完整提示词；调用日志仅记录请求状态，不记录模型名、端点或正文
- 输出目录拒绝符号链接，防止产物覆盖到非预期位置

## 快速开始

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python3 main.py --resume examples/resume.txt --jd examples/jd.txt --mock-llm
```

### 本地工作台

运行 `python3 web_app.py`，在浏览器打开 <http://127.0.0.1:8765/>。首次使用可以点「填入示例」，用虚构经历走完整个流程。

1. **填写材料**。粘贴简历和岗位描述，或拖入 UTF-8 的 TXT、Markdown 文件（每份最多 800 KB）。金融词典默认自动识别，也可手动打开。
2. **核对事实**。展开岗位要求查看引用的原文，核对待确认问题、ATS 检查和面试追问。面试回答只补充面试材料，要写入简历请返回修改原文。加权覆盖率按提取到的要求逐项计算，强匹配和已满足的任选项计 1，部分匹配计 0.65，待补证据或弱匹配计 0.3，缺口计 0。
3. **导出简历**。确认后可预览、复制正文、下载 Markdown 或中文 PDF。修改材料会使上一次结果失效，请先保存需要保留的内容。

标准库工作台仅监听本机回环地址，使用本地规则，页面不加载第三方资源。任务暂存在服务进程内存中（最多 32 个，有效期 1 小时），刷新后需重新填写。FastAPI 演示版在其根路径提供相同界面，另有 SQLite 持久化，使用前请脱敏。

### 命令行输出

默认输出到 `output/sales/`。不加 `--mock-llm` 或 `--call-llm` 时，程序只运行本地规则分析，不联网，也不会生成 `llm-analysis.json` 和定向草稿。需要完整演示输出时使用 `--mock-llm`；ATS 版本：

```bash
python3 main.py --resume examples/resume.txt --jd examples/jd.txt \
  --mock-llm --workflow langgraph --template ats --export-package \
  --job-title "大模型应用研发" --photo /path/to/photo.jpg
```

自定义输出目录：

```bash
python3 main.py --resume examples/resume.txt --jd examples/jd.txt \
  --mock-llm --output-dir /tmp/resume-agent-output
```

### 下载后使用自己的材料

1. 准备两个 UTF-8 文本文件：一份简历、一份岗位 JD。
2. 使用 `--resume` 和 `--jd` 指向它们；不要把真实材料提交到公开仓库。
3. 先用 `--mock-llm` 本地验证，再决定是否使用 `--call-llm`。

```bash
python3 main.py \
  --resume /path/to/my-resume.txt \
  --jd /path/to/job-description.txt \
  --mock-llm --template sales
```

程序默认只在本机读取文件；只有显式使用 `--call-llm` 时，才会把简历和 JD 发送到你配置的 OpenAI-compatible 接口。

生成图片时，使用你自己的照片路径；照片不会被提交到仓库：

```bash
python3 main.py --resume examples/resume.txt --jd examples/jd.txt \
  --mock-llm --render-image --photo /path/to/photo.jpg
```

## 真实模型调用（可选）

接口需要兼容 OpenAI 的 `/chat/completions`。只从环境变量读取：

```bash
export API_BASE_URL="https://your-endpoint/v1"
export API_KEY="your-key"
export MODEL="your-model"
python3 main.py --resume examples/resume.txt --jd examples/jd.txt --call-llm
```

不要把 API Key 写入代码、输入文件、日志或 Git。`.env.example` 仅是变量名示例，程序不会自动加载 `.env`。

LangGraph 是可选依赖：

```bash
pip install -e '.[langgraph]'
python3 main.py --workflow langgraph --resume examples/resume.txt --jd examples/jd.txt
```

未安装时，默认 Python 工作流仍可运行；显式选择 LangGraph 会明确报错，不会偷偷切换。

## 输出文件

每个模板使用独立目录：

- `final-resume.md`：最终简历
- `analysis.json`：结构化匹配结果
- `match-report.md`：岗位匹配报告
- `confirmation-questions.md`：当前缺少证据的岗位要求及确认问题
- `revision-diff-report.md`：模型改写的逐条证据与处理结果（仅模型模式）
- `evidence-mapping-report.md`：最终稿逐条证据映射
- `llm-analysis.json`：模型结构化结果（仅在 `--mock-llm` / `--call-llm` 时生成）
- `targeted-resume-draft.md`：定向候选草稿
- `final-resume-with-photo.png`：可选图片
- `run-manifest.json`：本轮产物清单
- `run-manifest.sha256`：运行清单的外置 SHA-256 校验值
- `final-resume-ats.md`：与最终稿同步的 ATS Markdown
- `final-resume.pdf`：单页 A4 PDF；默认正文不低于约 10.5pt，内容过多时明确失败并要求删减低相关内容
- `final-resume.png`：PDF 同源预览图
- `qa-report.json`：页数、文字提取、孤立标点、越界、分辨率和文件哈希检查
- `releases/<release_id>/`：包含 ATS/PDF/PNG 三件套和版本 manifest 的快照；同一运行账户仍可修改，完整性依赖 manifest 哈希复核
- `current-release.json`：当前权威版本指针；普通异常和已覆盖的进程中断会恢复旧指针

根目录的 ATS/PDF/PNG 是向后兼容副本，权威版本应从 `current-release.json` 解析。
`run-manifest.json`、`run-manifest.sha256` 和 `qa-report.json` 属于本次运行元数据，
不包含在三件套 release 快照内。目录与文件 `fsync` 可降低进程中断风险，但不能承诺
覆盖断电、内核崩溃或存储设备故障下的跨文件事务一致性。

模型返回的每条 `resume_revisions` 必须带 `evidence_ids`，并且只能引用
`analysis.json` 中事实账本的 `fact_id`。缺证据、引用无效证据、引入原文不存在的
数字或触发强断言门禁的改写不会进入最终简历。

## 测试

```bash
python3 -m py_compile main.py workflow.py llm_client.py finance_keywords.py test_resume_agent.py
python3 -m unittest -q
```

## 🏦 金融岗位模式

投递银行 / 证券 / 基金 / 保险 / 财务 / 审计 / 风控等岗位时，可启用金融岗位模式，让匹配分析"懂金融"：

- **自动检测**：JD 中出现"银行、证券、基金、保险、财务、审计、风控"等词时自动开启；也可在 Web 界面勾选"🏦 金融岗位模式"强制开启，或用 CLI `--finance` / `--no-finance` 手动控制。
- **金融能力词典**（`finance_keywords.py`）：财务分析、估值建模（DCF/WACC）、风险管理（VaR）、年报解读、行业研究、量化策略、Python 金融数据分析（pandas/Tushare/Wind）、审计税务、投行资管等 16 类能力概念，JD 解析时优先识别。
- **金融视角重述**：改写简历时优先用金融视角重述已有经历（例如把"用 Python 处理 3.4 万条文本"表述为"用 Python 对 3.4 万条年报文本做结构化处理与实证分析"）。**只重述已有事实，绝不编造**——没有证据的证书（CPA/CFA 等）一律进缺口清单。
- **示例**：`examples/jd_finance.txt`（银行风控岗 JD）+ `examples/resume_finance.txt`，运行 `python3 main.py --resume examples/resume_finance.txt --jd examples/jd_finance.txt` 即可看到金融模式的匹配报告。

## 隐私与安全

仓库中的 `examples/` 只使用脱敏示例。真实简历、JD、照片、模型输出和日志均属于个人/运行时数据，不应提交到公开仓库。项目不上传输入文件；真实模型调用会把简历和 JD 发送到你配置的第三方模型接口，使用前请确认服务商的数据处理政策。

公开前请同时检查当前工作树、暂存区和 Git 历史；`.gitignore` 只能阻止未跟踪文件进入后续提交，不能从既有提交历史中删除已经提交过的内容。

## Demo：FastAPI 接口层（demo/fastapi 分支，寒假 Demo 主作品）

标准库 `web_app.py` 不动；本层是新增的 `api_fastapi.py`，端点与原服务一一对应，
另加健康检查、Agent 拷打与落盘查询。核心判定（主张账本 / ATS 三档评分 / PDF）
全部调用原函数；安全机制（loopback 绑定、Content-Type 校验、任务查询剥离原文）
与 PR #4 原样一致。

| 端点 | 作用 |
|---|---|
| `GET /api/health` | 健康检查 |
| `POST /api/analyze` | 分析简历 + JD，建事实账本与 Claim Ledger（落盘会话 + 账本） |
| `POST /api/dig` | 提交深挖回答，转新 Claim（落盘拷打记录）；question_id 不在任务问题池时返回 400 且不入库、不生成 Claim（问题池为空的任务提交任何 ID 也返回 400） |
| `POST /api/generate` | 确认事实并生成（单次状态迁移，二次调用 409） |
| `POST /api/pdf` / `GET /api/pdf?task_id=` | 导出 PDF（渲染依赖字体目录，本机用 `scripts/setup_local_fonts.py` 补齐，见下） |
| `GET /api/tasks/{task_id}` | 查任务（不返回简历/JD 原文） |
| `POST /api/agent_dig` | LangChain 多轮 Agent 拷打：Thought→Action→Observation，轮次日志可查；未匹配回答列入 ignored，停止原因见 stopped_reason（问题池每快照最多 max_q=3 个不同问题，max_rounds>3 也可能提前停止） |
| `GET /api/store/{task_id}` | 查 SQLite 落盘的剥离视图：会话元数据 + claim_id + 结构化 risk_flags + 轮次元数据与计数（claim 全文与问答原文只存库内，接口不返回） |

本地启动（venv 在 `~/workspace/venvs/demo-resume`，不往系统装包）：

```bash
~/workspace/venvs/demo-resume/bin/python -m pip install "Pillow>=10,<12" "reportlab>=4,<5" "PyMuPDF>=1.24,<2" fonttools fastapi uvicorn httpx langchain-core
cd ~/workspace/repos/resume-agent
python3 scripts/setup_local_fonts.py  # 本机补齐 /opt/demo/resume/fonts（见下，VM 换机后重跑即可恢复）
~/workspace/venvs/demo-resume/bin/python api_fastapi.py  # http://127.0.0.1:8771
```

curl 示例（虚构数据）：

```bash
curl -s localhost:8771/api/health
curl -s -X POST localhost:8771/api/analyze -H 'Content-Type: application/json' \
  -d '{"resume": "张三\n工作经历\n某公司", "jd": "岗位要求：数据分析"}'
```

持久化：SQLite（标准库 `store.py`），默认 `output/resume_agent.db`，
可用 `RESUME_AGENT_DB` 环境变量改路径；`*.db` 已入 `.gitignore`。
拷打记录库内存全文（question/answer 全文保真），接口查询时剥离原文；
账本查询返回的 `risk_flags` 为结构化列表（库内原串为 JSON 文本）。
Agent 循环：无 `API_BASE_URL` / `API_KEY` / `MODEL` 时走规则回退，
响应里 `llm_used=false`、`mode=rule_fallback`，不假装调过模型；
轮次日志路径可用 `RESUME_AGENT_DIG_LOG` 覆盖，默认 `output/agent_dig.jsonl`
（只记 question_id/mode/answered/added，不记原文与回答）。
请求体校验与原服务一致：Content-Type 必须为 application/json、体不能为空、
不得超过 2MB、必须是 JSON 对象，畸形 JSON 统一返回 400（不用 FastAPI 默认 422）。

本轮已修（P1 全修轮）：2MB 上限与畸形 JSON 400、store 接口剥离原文、
拷打记录库内保真、未匹配回答明列 ignored 与 stopped_reason、测试日志走临时路径、
risk_flags 结构化返回、连续分析→深挖不丢账本（均有测试覆盖）。

本轮已修（池外 ID 关闭）：`/api/dig` 拒绝任务问题池外的 question_id，
返回 400 与明确错误信息，不入库、不生成 Claim；与 `agent_dig` 的 ignored
语义不同（后者是“回答的 ID 未被本轮问出”，仍返回 200 明列）。

工作台的 PDF 优先使用 `/opt/demo/resume/fonts` 下的 Noto Sans SC。没有该目录时自动使用 PyMuPDF 内置中文字体，无需另外安装。需要指定字体时可参考 `scripts/setup_local_fonts.py`，可选安装 fonttools 做字体子集化。命令行交付包另用 ReportLab，需要系统中文字体。

## 许可证

MIT License，见 `LICENSE`。
