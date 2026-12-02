# FDE Journey

**6 个月目标**：具备独立交付企业级 LLM 应用的能力 —— 终点是一个在内网可跑、可评测、可交接的
「铁路调度命令识别与结构化校对系统（端云协同）」，不是课程结业证书，也不是简历项目。

**主线业务**：Android 端 OCR 识别铁路调度命令照片 → 离线兜底 / 服务端 Ollama+LLM 增强 →
规则校验 → 结构化回填 → 人工复核。现场约束：弱网/断网、敏感数据不出内网、专用版式固定字段。

完整 26 周逐日计划见 `../../doc/fde-6month-plan.html`（含**工程底座并行轨道**：8 个能力域 / 26 周逐周任务，嵌在每日 20 min 学习时段与周六 30–45 min，不挤占主线 156 个任务日）。

---

## 当前进度

| 阶段 | 状态 | 证据 |
|---|---|---|
| Day1 建仓库 + 首次提交 | 已完成 | `git log` 第 1 次提交 |
| Day2 API 调用 + 测试 | 已完成（缺陷已修） | 第 2 次提交 + 修复后 5 条打桩测试 |
| Day3 真实业务数据清洗与规则校验 | 本次新增 | `day3_dispatch_order.py` + 12 条测试 |

### 本次修复的三处实测缺陷

1. `requirements.txt` 是 UTF-16 LE（BOM `\xff\xfe`），UTF-8 读取抛 `UnicodeDecodeError`，
   `pip install -r` 会失败。根因是 PowerShell `pip freeze >` 默认 UTF-16。已改为 UTF-8 手写直接依赖。
2. `test_day2.py` 原写法 `if temp is not None: assert ...`，断网时零断言仍显示 PASSED（假绿）。
   已改为 `unittest.mock` 打桩覆盖成功 / HTTP 错误 / 网络异常 / 脏数据 / 超时透传，全程不联网。
3. `day2_api_call.py` 顶层 print 与重复 Started 输出、响应结构未防御。已清理并补 `isinstance` 保护。

---

## 环境（Windows）

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

> 依赖清单保持**纯 ASCII、UTF-8 无 BOM**（本仓库做法，最省心）。
> 不要用 PowerShell 的 `pip freeze > requirements.txt`，它写 UTF-16 LE；
> `Out-File -Encoding utf8` 在 Windows PowerShell 5.1 会带 BOM，也可能干扰解析。
> 生成后一律用 `pip install -r requirements.txt` 实测一次再提交。

## 运行与验证

```powershell
.\.venv\Scripts\python.exe -m pytest -v          # 全部测试
.\.venv\Scripts\python.exe day2_api_call.py      # 联网取温度（失败应走降级分支）
.\.venv\Scripts\python.exe day3_dispatch_order.py
```

`day3` 预期输出：

```
可用 2 条，待复核 5 条
- 2026-001：命令编号重复：2026-001
- 2026-003：issue_time 时间格式不合法：25:70
- 2026-004：生效时间早于发令时间
- 2026-005：缺少必填字段 train_no；缺少必填字段 issue_time；缺少必填字段 effective_time
- 2026-006：车次格式不合法：X999
```

## Day3 案例说明（第一个真实业务练习）

`data/dispatch_orders_sample.json` 是**脱敏样例，字段与规则均为示例**，请按真实调度规程替换。
它替代了原教程里的 catfact 类玩具 API：客户现场的数据就是脏的，先定数据契约、做清洗、
再用确定性规则校验，最后才轮到模型。

**能力边界**：编号 / 车次 / 时间这类精确校验必须交给规则引擎；大模型只做非结构化文字的
理解与抽取。端云切换（离线兜底 / 在线增强）也必须是显式状态机，不交给模型自主决定。

## 目录

```
fde-journey/
├── README.md
├── requirements.txt          # UTF-8 直接依赖
├── .gitignore
├── day2_api_call.py          # 外部调用：超时 / 异常分层 / 降级
├── test_day2.py              # 打桩测试，不依赖公网
├── day3_dispatch_order.py    # 真实业务：清洗 + 确定性规则校验
├── test_day3_dispatch_order.py
└── data/dispatch_orders_sample.json
```

> 代码提交由本人执行；本文档与代码改动仅为待提交内容。
