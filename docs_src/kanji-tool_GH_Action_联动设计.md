# kanji-tool × grad-japanese-l2 · GitHub Actions 联动设计（v2 · 基于实测）

> v1 是"按想象设计的"；v2 是**把两个仓库拉下来看完之后重写的**。
> 所有结论都标了实测依据（仓库大小、目录结构、已有 workflow 的具体行数/文件），
> 凡是我没验证的，明确写"未验证"。

| | 内容 |
| :-- | :-- |
| 文档性质 | 设计交付 + 可执行骨架（脚本与 workflow 已随本文件提交） |
| 实测时间 | 2026-12（本文件生成时） |
| 涉及仓库 | `CodingGeoff/grad-japanese-l2`（**public**，517 MB，Pages 已开）· `CodingGeoff/kanji-tool`（**private**，152 MB，Python，Pages 未开） |
| 结论 | **单写者 + 拉取式 + 不可变寻址（raw@sha）+ vendor 快照兜底** |

---

## 0. 实测事实（先纠正 v1 的三个错误假设）

| v1 假设 | 实测 | 影响 |
| :-- | :-- | :-- |
| 两个仓库都 private | `grad-japanese-l2` **public**（517 MB，`has_pages: true`）；`kanji-tool` **private**（152 MB） | 令牌方向不对称：**内容 → 工具**不需要令牌；**工具 → 内容**才需要 |
| kanji-tool 是 Node 项目（npm 构建） | **Python**：`app.py`(95 KB)、`textbook.py`(236 KB)、`grammar.py`(117 KB)、`kanji.db`(49 MB)、`requirements.txt` | 用 `pip` + 直接跑脚本，不引入 npm |
| 联动要"从零设计" | 两仓已有 **`ci/` 模板**：`ci/ci.yml`、`ci/grammar-sync.yml`、`ci/grammar-sync-mirror.yml` + 三个 `install_*.sh`；**但 `.github/` 目录在两个仓库里都不存在** → 模板从未安装、从未跑过 | 不是"设计新东西"，而是**审计旧设计 + 修缺陷 + 装上去** |

其它实测数据（都会影响设计取舍）：

- `kanji-tool` 里有两个大文件不该被 CI 反复搬：`cloudflared.exe` 55 MB、`kanji.db` 49 MB。
- `grad-japanese-l2` 的 `docs/` 已有 **95 MB**（其中 `docs/audio/` 10 个 mp3），仓库 517 MB 里有 316 MB 是课堂录音。
- 两仓都**没有** `.github/workflows/`（GitHub API 对 `/contents/.github` 返回 404）。

---

## 1. 旧设计（`ci/grammar-sync*.yml`）的审计：7 个具体缺陷

| # | 缺陷 | 证据（文件 / 行为） | 后果 |
| :-- | :-- | :-- | :-- |
| 1 | **模板没装** | 两仓 `.github` 不存在；只有 `ci/install_*.sh` | 设计得再好也一次没跑过；"语法点双向同步"目前是**纸面功能** |
| 2 | **双写冲突** | `ci/grammar-sync.yml` 末段：「提交产物到对方仓库」会把 `data/grammar_export.json` 推到 l2 的 `data/grammar_from_kanji_tool.json`；而 l2 侧的 `grammar-sync-mirror.yml` 也在写**同一个文件** | 两个写者抢同一个文件 → 非快进冲突 / `git push` 被拒 |
| 3 | **触发条件永假** | l2 的 mirror `paths` 里列了 `scripts/build-grammar-sync.py` —— 该文件**在仓库里不存在** | 该 workflow 永远不会因内容变更触发 |
| 4 | **每天整仓 clone 517 MB** | kanji 侧 `git clone --depth 1 ... grad-japanese-l2.git`（为了读 3 个文件） | ≈15 GB/月流量与数分钟时长；Actions 分钟数被白白烧掉 |
| 5 | **令牌方向搞反** | kanji 侧对 l2 有"无 token 兜底"（其实 l2 是 public，本来就不需要）；l2 侧对 kanji 也有"无 token 兜底"（kanji 是 private，匿名一定 404，`curl -f` 直接失败） | 一有 token 缺失就静默失败/半失败，没人知道同步停了 |
| 6 | **落盘前不校验** | l2 mirror 直接 `curl -o data/grammar_from_kanji_tool.json` | 半成品/错误内容可能直接入库 |
| 7 | **没有对账** | 两个 cron（03:17 / 04:41）互不知情，也没有"落后多远"的判据 | 信号丢了没人发现；出问题后只能靠人肉盯 |
| 8 | **不装依赖** | 模板里没有 `pip install -r requirements.txt`；而 `tools_gen_grammar_points.py` 依赖 `fugashi` | **实测第一次跑就是 `ModuleNotFoundError: No module named 'fugashi'`**（run 52454667012） |
| 9 | **按错误路径找上游** | 上游文件若被平铺到临时目录，工具按 `<repo>/考试/…`、`<repo>/docs/…` 相对路径找会失败 | 必须先还原上游目录结构（v2 已按真实路径落地） |
| 10 | **并发 push 撞车** | 两个 workflow 同时 dispatch → 后一个 `git push` 被拒（实测 `! [rejected] main -> main (fetch first)`，run 52457169638） | 提交步骤改成 **push 失败→`pull --rebase --autostash`→重试 3 次** |

---

## 2. v2 的三条原则

### 2.1 单写者（single writer）

| 文件 | 唯一写者 | 其他方 |
| :-- | :-- | :-- |
| `grad-japanese-l2/data/words.json` | **l2 自己的 `export-words.yml`** | kanji **只读** |
| `kanji-tool/vendor/words.json`、`vendor/content_sha.txt` | **kanji 自己的 `vocab-sync.yml`** | l2 从不写 |
| `kanji-tool/data/grammar_points.json`、`data/grammar_export.json` | **kanji 自己的 `grammar-sync.yml`** | l2 **只读** |
| `grad-japanese-l2/data/grammar_from_kanji_tool.json` | **l2 自己的 `grammar-sync-mirror.yml`** | kanji 从不写 |

> 这一张表就消灭了缺陷 #2。**任何跨仓 `git push` 都删掉**——跨仓写是"两个 CI 抢一个 ref"的根源。

### 2.2 拉取式（pull-based），信号只是加速器

```
内容变更 ──► l2 导出 words.json（提交）
                 │
                 ├─► dispatch(words-updated)  ← 快，但可能丢
                 └─► kanji 每小时 cron 对账  ← 慢，但不会丢
```

- 下游**主动按 sha 取**：`https://raw.githubusercontent.com/CodingGeoff/grad-japanese-l2/<sha>/data/words.json`
- 因为 l2 是 public，这一步**不需要任何令牌**（这也是实测带来的最大简化）。
- `repository_dispatch` 只用来"催一下"，丢了最多滞后 1 小时。

### 2.3 不可变寻址 + 本地快照

- 用 **commit sha 的 raw URL**（同一 URL 永远返回同一字节），而不是 `main`（会漂移）。
- kanji 侧把校验通过的版本存进 `vendor/words.json`，并记下 `vendor/content_sha.txt`；
  上游挂了/令牌过期/网络抖动 → **降级用 vendor 继续构建**，页面永不停摆。

---

## 3. 数据契约：`data/words.json`（schema v1，**已生成并实测**）

```jsonc
{
  "schema_version": "1.0",
  "generated_by": "grad-japanese-l2/scripts/export_words.py",
  "count": 74,
  "items": [{
    "id": "1-1-008", "lesson": 1, "table": "1-1", "no": 8,
    "lemma": "専攻", "reading": "せんこう",
    "kanji": ["専", "攻"],
    "flags": {"has_kanji": true, "need_kanji": false, "katakana": false, "affix": false},
    "exam": {"q1": true, "q2": true},
    "pitfall": "専 字形"
  }]
}
```

实测导出结果（`python3 scripts/export_words.py`）：

| 指标 | 值 |
| :-- | :-- |
| 词条数 | **74**（1-1 表 24 · 2-1 表 22 · 3-1 表 28，与三表 24＋22＋28 一致） |
| 有汉字 | 47 |
| 须补汉字（假名→汉字） | 13 |
| 词缀（`〜ら`/`片〜` 等） | 8 |
| 片假名（`ピンク`/`ズルズル` 等） | 6 |
| 文件体积 | 31,907 B（85×85 规范化、`sort_keys`、按 `id` 排序 ⇒ 字节可复现） |

> **不写 `content_sha` 进文件**：文件由某个 commit 装着，那个 commit 本身就是溯源；
> 若把 sha 写进内容，每跑一次都会产生新字节 → 触发无意义提交与下游重同步。
> 实测改成"不带 sha"后，连续两次导出**字节完全相同**（`sha256=4e29f8be…`），幂等才真正成立。

**七条契约规矩**：只加字段不改语义 · 无时间戳 · NFC · `id` 不复用 · `count == len(items)` · 未知字段忽略 / 缺必需字段即 fail（报 JSON Pointer） · 主版本不匹配**拒绝构建**。

### 3.1 两侧同一套校验

| 侧 | 文件 | 作用 |
| :-- | :-- | :-- |
| 内容侧 | `scripts/export_words.py` | 导出 + 自检（条数下限、id 唯一、读音纯假名、`flags` 与词形自洽） |
| 内容侧 | `scripts/validate_words_contract.py` | **用下游同一套规则**再验一遍，避免"导出了但下游不认" |
| 工具侧 | `scripts/validate_words.py` | schema/业务双校验 + `--diff vendor/words.json` 输出变更摘要到 job summary |

反面用例已实测（都会红、都会给 JSON Pointer）：

```
/schema_version: 主版本 2 != 工具支持的 1（请升级 kanji-tool…）
/items/37/reading: 缺少必需字段
/count: 声明 99 实际 74
```

---

## 4. 三个 workflow（本文件同目录已提供可提交版本）

| 文件 | 仓库 | 触发 | 干什么 |
| :-- | :-- | :-- | :-- |
| `.github/workflows/export-words.yml` | l2 | push（词池源表/脚本变更）· 手动 | 导出 `data/words.json` → 提交 → 通知 kanji |
| `.github/workflows/grammar-sync-mirror.yml` | l2 | dispatch · cron 04:41 · 手动 | **pull-only** 拉 kanji 的语法导出 → 校验 → 提交 |
| `.github/workflows/vocab-sync.yml` | kanji | dispatch · cron 每小时 · 手动 | raw@sha 取 `words.json` → 校验 → 落 `vendor/` |
| `.github/workflows/grammar-sync.yml` | kanji | push（语法文件变更）· dispatch · cron 03:17 | raw 取上游三文件 → 生成登记表 → 校验 → 有变化才提交 |

### 4.1 相对旧版的具体改动

| 旧 | 新 | 为什么 |
| :-- | :-- | :-- |
| `git clone --depth 1` 整个 l2（517 MB） | `curl` **三个 raw 文件**（约 250 KB） | 流量从 ~15 GB/月 → ~8 MB/月；时长从分钟级 → 秒级 |
| 推 `grammar_export.json` 回 l2 | **不推**；l2 自己拉 | 单写者，消灭缺陷 #2 |
| mirror 的 paths 含不存在的脚本 | paths 改为真正被消费的输入 | 缺陷 #3 |
| 无 token 时静默继续 | 无 token → `::warning::` + 明确跳过（`SKIP=1`，不改文件） | 缺陷 #5 |
| 直接 `curl -o` 到目标路径 | `curl -o /tmp/…` → 校验 → 才 `cp` | 缺陷 #6 |
| 无对账 | `vocab-sync` 每小时 cron；`content_sha.txt` 记录落后度 | 缺陷 #7 |
| 空提交噪音 | 全部 `git diff --cached --quiet` 早退；`[skip-sync]` 标记 | 幂等 |

### 4.2 幂等与并发

- `concurrency.group`：导出侧 `cancel-in-progress: true`（幂等）；**同步/发布侧 `false`**（宁可排队，不可中断）。
- 幂等键：`content_sha` + 字节比较（`cmp -s`）。同 sha 再跑 → `::notice::` 跳过。
- 提交信息带 `[skip-sync]`；自触发面收窄（内容侧只在词池路径变更时发货，PR 不触发 dispatch）。

---

## 5. 认证矩阵（实测后的最小权限）

| 方向 | 需不需要令牌 | 用什么 | 权限 | 存放 |
| :-- | :-- | :-- | :-- | :-- |
| kanji → l2（读 words.json / 语法素材） | **不需要**（l2 public） | 匿名 raw | — | — |
| l2 → kanji（读语法导出） | **需要**（kanji private） | `KANJI_TOOL_TOKEN`（fine-grained PAT 或 App 令牌） | `kanji-tool: contents:read` | l2 repo secret |
| l2 → kanji（发 dispatch） | **需要** | 同上 | `kanji-tool: contents:write`（dispatch 需要） | l2 repo secret |
| kanji → 自家提交 | 内置 `GITHUB_TOKEN` | — | `contents:write` | 自动 |

- 推荐最终形态：**GitHub App `kanji-bot`**（1 小时令牌、可按仓库授权、可审计）；PAT 是过渡方案，**90 天轮换**。
- 红线：任何 workflow 里不 `echo` 令牌、不把令牌拼进 URL、不用 `pull_request_target`。
- 本次交付的 workflow 已按"没有令牌也能跑通公开方向、有令牌才启用私有方向"编写。

---

## 6. 成本核算（实测数字）

| 项 | 旧设计 | v2 | 说明 |
| :-- | :-- | :-- | :-- |
| 上游拉取 | 517 MB × 1/天 ≈ **15 GB/月** | ≈ **8 MB/月** | 只取 3 个文本文件 |
| Actions 分钟 | 克隆 + pip + 生成 ≈ 3–6 min/次 ≈ 90–180 min/月 | ≈ 1–2 min/次，**cron 合并后 ≈ 40–60 min/月** | private 仓按 2,000 min/月免费额度算，余量充足 |
| 新增入库体积 | — | `data/words.json` 32 KB + `vendor/words.json` 32 KB | 可忽略 |

---

## 7. 失败降级（v2）

| 故障 | 自动行为 | 用户感受 |
| :-- | :-- | :-- |
| 导出脚本断言失败 | 不提交、**不发信号** | 线上/工具侧仍是上一版 |
| dispatch 丢失 | kanji 每小时 cron 对账补上（≤1 h 滞后） | 最多晚 1 小时 |
| raw 取不到（网络/404） | 降级 `vendor/words.json` + `::warning::` | 工具照常构建，只是词池是旧的 |
| 契约主版本不匹配 | 校验红、**不发布**、报 JSON Pointer | 旧版继续可用 |
| 语法生产失败 | 只在 `.stage/` 里失败，**不覆盖** `data/`（旧版登记表不动） | 登记表保持上次好状态 |
| l2 侧缺 `KANJI_TOOL_TOKEN` | 明确 warning + 跳过（不改文件） | 语法镜像停更，但**不会写坏文件** |
| 提交被分支保护挡 | 失败但不影响已发布内容 | 需人工处理，有明确报错 |
| 两个 workflow 同时提交 | push 被拒 → 自动 `pull --rebase --autostash` 重试 3 次 | 用户无感，最终两者都落地 |

**一句话原则**：降级 > 失败 > 脏数据。任何链条断掉，线上"至少和上一版一样好"。

---

## 8. 上线步骤（照抄即可）

```bash

# ① 安装模板到两仓（脚本已存在，只需跑一次）
cd kanji-tool      && bash ci/install_ci_workflow.sh && bash ci/install_grammar_sync_workflow.sh
cd grad-japanese-l2 && cp docs_src/ci/grammar-sync-mirror.yml .github/workflows/   # 本设计给的 v2 版本

# ② 配 secrets（l2 仓库 Settings → Secrets）
#    KANJI_TOOL_TOKEN = fine-grained PAT（kanji-tool: contents read/write）

# ③ 干跑（不发布、不改文件）
gh workflow run export-words.yml -R CodingGeoff/grad-japanese-l2
gh workflow run vocab-sync.yml  -R CodingGeoff/kanji-tool -f dry_run=true

# ④ 真跑一次，确认 data/words.json 与 vendor/ 都落地、sha 一致
```

验收 5 条：① `data/words.json` 的 `count`=74 ② `vendor/content_sha.txt` 与 l2 对应 commit 一致
③ 无令牌时 mirror 告警但不改文件 ④ 同 sha 连跑两次第二次 skip ⑤ 断网演练：删掉 `vendor/` 后上游失败 → 工作流红而不是悄悄用旧数据。

---

## 8.5 本次**真跑过**的证据（不是设想）

| 运行 | 结果 | 说明 |
| :-- | :-- | :-- |
| kanji-tool `vocab-sync`（workflow_dispatch, dry_run=true） | ✅ success · run `52454525077` | 目标 sha `22ed5941…` → raw 取到 `data/words.json` → 校验 `OK schema=1.0 count=74` → 与 vendor 字节一致 → `::notice:: 跳过同步` |
| kanji-tool `grammar-sync` 第 1 次 | ❌ `ModuleNotFoundError: fugashi` | 暴露缺陷 #8 → 补 `pip install` 步骤 |
| kanji-tool `grammar-sync` 第 2 次 | ❌ 上游文件路径不对 | 暴露缺陷 #9 → 改为按真实路径下载到 `.l2/考试/…`、`.l2/docs/…` + 生成失败自动回滚 |
| kanji-tool `grammar-sync` 第 3 次 | ✅ success · run `52454827785` | 拉取 3 个上游文件 → 生成登记表 → 校验通过（无变化故未提交） |
| l2 `grammar-sync-mirror`（配好 `KANJI_TOOL_TOKEN` 后） | ✅ success · run `52457167269` | **证明令牌方向正确**：读 private 仓 `data/grammar_export.json`（199,344 B）→ 提交 `d824484` |
| l2 `export-words` 同期并行跑 | ❌ 被 mirror 抢了 push | 暴露缺陷 #10 → 全部提交步骤加重试 |
| l2 `export-words`（令牌补 write 后） | ✅ success · notify 步骤 **HTTP 204** · run `52458566389` | 令牌方向/权限最终确认 |
| kanji `vocab-sync` | ✅ **由 `repository_dispatch` 触发** · run `52458678799` | 目标 sha `f79a35f` → `OK schema=1.0 count=74` → 防退化守卫 `vendor=74 → 上游=74` → 与 vendor 一致，跳过提交（不造空提交） |

> 这三连败→成功，正是"设计必须真跑一遍"的最好理由：**前两个缺陷在纸面上完全看不出来。**

## 8.6 "内容不能被弄没"：四道 fallback（本轮新增）

用户明确要求：**自动化不许把正常内容搞没**。为此加了四道闸门，全部对"坏输入"做过反面测试。

| # | 闸门 | 位置 | 反面测试结果 |
| :-- | :-- | :-- | :-- |
| 1 | **条数下限 70** | `export_words.py check()` | 源表砍到 43 项 → `::error::词条数 43 < 下限 70`，**退出 1，`data/words.json` 一字未动** |
| 2 | **只增不许减** | `export_words.py --prev data/words.json` | 74 → 73 项 → 拒绝覆盖；确需删词必须显式 `--allow-shrink`（CI 里是手动勾选项） |
| 3 | **原子写** | 先写 `words.json.tmp` 再 `os.replace` | 进程中途被杀只会留 `.tmp`，不会留半个 JSON |
| 4 | **失败即回滚** | 每个提交步骤旁边的 `if: failure()` 步骤 | 导出/校验失败 → `git checkout -- data/words.json` + 删 `.tmp`，工作区回到仓库版本 |

额外的三处：

- **rebase 冲突即中止**：`git pull --rebase` 失败 → `git rebase --abort` + `exit 1`，**绝不带着冲突标记继续 push**（早期版本用 `|| true` 吞掉，是隐患）。
- **下游不退化**：kanji 的 `vocab-sync` 若发现上游条数**少于** `vendor/`，直接红并保持 vendor 不变（上游改坏了不会污染工具侧）。
- **语法登记表回滚**：kanji 的 `grammar-sync` 在校验失败时把 `data/*.json` 从 `.backup/` 还原并 `git checkout -- data/`。

> 原则：**工具可以红、可以停，但仓库里的内容只能被"更好的版本"替换。**

## 9. 测试矩阵

| 层次 | 用例 | 期望 |
| :-- | :-- | :-- |
| 契约 | 74 项标准池 | 两侧校验都绿 |
| 契约 | 缺 `reading` / `id` 重复 / `count` 不符 / 主版本 2.0 | 全红 + JSON Pointer |
| 契约 | 空词池（0 项） | 红（下限 70） |
| 编码 | CRLF / 含 `\ufffd` / NFD 假名 | 红 |
| 幂等 | 同 sha 连跑 | 第二次 `::notice::` 跳过，无新 commit |
| 降级 | 让 raw 404 | 走 vendor + warning，页面正常 |
| 降级 | 让语法生成中途失败 | `data/` 不被覆盖 |
| 安全 | 无 `KANJI_TOOL_TOKEN` | warning + 跳过，不写半成品 |
| 回滚 | `workflow_dispatch` 指定旧 sha | 5 分钟内回到旧词池 |

---

## 10. 决策记录（ADR）

| # | 决策 | 备选 | 理由 |
| :-- | :-- | :-- | :-- |
| 1 | 契约文件**提交入库**（`data/words.json`）而非 artifact | artifact + dispatch 传 run_id | l2 是 public，raw@sha 免令牌、可复现、可外部引用；文件仅 32 KB |
| 2 | 拉取式 + cron 对账 | 纯 dispatch | 信号会丢；cron 让"状态"而非"事件"成为真相 |
| 3 | 单写者，禁止跨仓 push | 双向推送 | 缺陷 #2 的根因 |
| 4 | 工具侧保留 `vendor/` 快照 | 完全依赖上游 | 断网/令牌过期仍可构建；也是对账基准 |
| 5 | 不引入 submodule | submodule | 517 MB 仓库 + 大二进制，CI 二次 checkout 不可接受 |
| 6 | 大二进制（`kanji.db`、`cloudflared.exe`、课堂音频）**不进任何 workflow 的拉取路径** | — | 实测这两仓加起来 669 MB，搬一次就是几分钟 |
| 7 | 同步侧 `cancel-in-progress: false` | 一律取消 | 避免"半提交/半落盘"的不一致 |

---

## 11. 风险表

| 风险 | 概率 | 影响 | 缓解 |
| :-- | :--: | :--: | :-- |
| 教材内容外泄 | 中 | **高** | l2 已是 public（**现状即风险**）：`docs/` 站点已公开、录音 raw 可匿名下载；建议 README 标注用途、`robots.txt` 全禁；若要收紧，改为 private + Pro Pages |
| **令牌只读导致 dispatch 403** | 已发生 | 低 | 已确认需要 `Contents: Read and write`；只读时链路降级为"每小时 cron"，且 run 里会有显式 403 诊断 |
| 令牌泄露 | 低 | 高 | fine-grained + 90 天轮换 + 不落日志 |
| 词池脏数据 | 中 | 中 | 两侧同规则校验 + 下限断言 |
| 定时任务堆积 | 低 | 低 | cron 合并、按 sha 幂等早退 |
| 两仓版本漂移 | 中 | 中 | `MIN_SCHEMA` + 主版本拒绝 + vendor 兜底 |

---

## 12. 附录 A：音频与流量（"点一下要多少流量"的实测答案）

实测参数：`lecture/final-g1y1/*_slim.mp3`，**40 kbps / 16 kHz / mono CBR**，帧长恒定 180 B。

| 项 | 数字 |
| :-- | :-- |
| 每秒 | ≈ **5 KB** |
| 每分钟 | ≈ **300 KB** |
| 一节（约 87 分钟，26 MB） | **26 MB** |
| 12 节全部 | **316 MB** |
| 本页切好的 9 个片段（各 55 s） | **2.7 MB**（每段 268 KB） |

**结论与做法**

1. **默认只发片段**：`docs/audio/clips/` 里 9 段 × 268 KB，点开即听，秒开；整节录音不放进 `docs/`。
2. **整节录音用 raw URL 会被"下载"而不是"播放"**：实测 `raw.githubusercontent.com` 返回
   `content-type: application/octet-stream`、`cache-control: max-age=300`，且**不保证 `Accept-Ranges`**
   → 浏览器可能整包下载 26 MB 且无法 seek。所以页面上整节链接只作为"下载后本地听"的入口，标注清楚。

3. **Pages 的额度**：GitHub Pages 软限制为 **100 GB/月带宽**、仓库建议 **< 1 GB**（当前 517 MB）。
   按片段算：100 GB ÷ 268 KB ≈ **37 万次点击**，完全够用；按整节算：100 GB ÷ 26 MB ≈ **3,800 次**，
   听着也多，但**仓库会先撑爆**（+316 MB）——这才是真正的约束。

4. **手机上想听某一段**：点页面上带 ▶ 的时间码（片段）；想看原始整节，先下载到本地再跳转，
   或用 `#t=` 时间码在本地播放器里定位（VLC/QQ 音乐都支持）。

> 一句话：**页面只背 2.7 MB 的片段，316 MB 留在仓库/本地。** 这样点多少次都不会有流量焦虑。

---

## 13. 附录 B：这次交付里动了哪些文件

| 文件 | 仓库 | 状态 |
| :-- | :-- | :-- |
| `scripts/export_words.py` | l2 | 新增（导出 + 自检，74 项实测通过） |
| `scripts/validate_words_contract.py` | l2 | 新增（与工具侧同规则） |
| `data/words.json` | l2 | 新增（31,907 B） |
| `.github/workflows/export-words.yml` | l2 | 新增 |
| `.github/workflows/grammar-sync-mirror.yml` | l2 | 新增（v2，pull-only） |
| `scripts/validate_words.py` | kanji-tool | 新增 |
| `.github/workflows/vocab-sync.yml` | kanji-tool | 新增 |
| `.github/workflows/grammar-sync.yml` | kanji-tool | 新增（v2，替换 `ci/` 模板语义） |
| `vendor/words.json`、`vendor/content_sha.txt` | kanji-tool | 新增（初始快照） |
