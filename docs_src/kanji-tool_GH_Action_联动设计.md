# kanji-tool × grad-japanese-l2 · GitHub Actions 联动设计

> **一句话**：`grad-japanese-l2` 只负责"内容与词池"（真源），`kanji-tool` 只负责"生成与发布"（无状态工具）。
> 两者用一次 `repository_dispatch` 握手，用一份**版本化的 `words.json` 契约**交换数据，
> 任何一侧挂了都**不会把线上打坏**，也不会互相触发成死循环。

| 项目 | 内容 |
| :-- | :-- |
| 文档性质 | 设计交付（不是代码提交） |
| 适用仓库 | `CodingGeoff/grad-japanese-l2`（内容仓库，private）· `CodingGeoff/kanji-tool`（工具仓库） |
| 关键约束 | 内容仓库 private、含教材版权内容（不可外泄）；词池 74 项随时更新；线上站点不可被半成品覆盖 |
| 结论 | 采用 **App 令牌 + 两层握手（artifact 传数据、dispatch 传信号）+ vendor 快照兜底** 的方案 |

---

## 0. 先给结论：六条硬规则

1. **数据不塞进 dispatch**。dispatch 只带"信号"（`content_sha` + `artifact_run_id` + `schema_version`），
   词池本体走 **artifact**。理由：payload 上限 64 KB、日志会脱敏但 URL 不会、私库内容不应出现在对方的 workflow 文件里。

2. **工具仓库自己存一份 `vendor/words.json`**。没有网络、没有令牌、上游挂了，工具照样能构建出上一次的好结果——
   这是"稳健"两字的主要来源。

3. **发布是原子的**：先构建 → 校验 → 用 `actions/deploy-pages`（或 `peaceiris/actions-gh-pages` 的 `keep_files: false` 全量替换），
   失败就**停在上一版**，绝不出现"文件删了一半"的中间态。

4. **防循环靠"触发面收窄"**，不靠人工纪律：内容仓库只在 `push to main` 且路径命中 `考试/**` / `docs_src/**` 时发信号；
   工具仓库回写内容仓库**只提 PR**（PR 不触发 dispatch），再加 `[skip-sync]` 与 actor 双重保险。

5. **令牌用 GitHub App installation token**，不用 classic PAT。权限逐项点到 `contents:read` / `actions:read`（内容侧）、
   `contents:write` / `pages:write` / `id-token:write`（工具侧），有效期 1 小时，自动轮换。

6. **对账靠定时器**：即便某次 dispatch 丢了（GitHub 偶发 5xx），每小时一次的 reconcile job 会比对
   "内容仓库 main 的 sha" 与 "工具仓库 vendor 里记录的 sha"，不一致就补跑。**信号可以丢，状态不会丢。**

---

## 1. 两个仓库的分工（边界写死）

| | `grad-japanese-l2` | `kanji-tool` |
| :-- | :-- | :-- |
| 定位 | **真源（source of truth）**：课文、单词表、考点、发音、词池 74 项 | **纯函数式工具**：读 `words.json` → 出练习卷 / 汉字卡 / 读音校验报告 |
| 状态 | 有状态（内容会变） | 无状态（同样的 `words.json` + 同样的工具版本 ⇒ 同样的产物） |
| 触发者 | 人（提交内容） | 机器（dispatch / schedule / 手动） |
| 发布 | GitHub Pages（`docs/`） | GitHub Pages（`gh-pages` 分支或 Pages artifact） |
| 谁的失败影响谁 | 内容导出失败 ⇒ 只影响"新词池没送到"，工具继续用 vendor | 工具构建失败 ⇒ 只影响"这次的产物没发布"，线上保持旧版 |

> **反模式（明确不做）**：
> ① 用 `git submodule` 把 kanji-tool 塞进内容仓库——内容仓库 316 MB 音频已经够重，submodule 会让 clone 更痛，且 CI 里还要二次 checkout。
> ② 工具仓库直接 `git clone` 内容仓库（private，需要长期高权限令牌，且每次都拉 300 MB+）。
> ③ 让工具仓库 commit 回内容仓库的 `docs/`（会把内容仓库变成构建产物仓库，历史膨胀）。

---

## 2. 数据契约：`words.json`（v1）

**契约是这套联动的地基。** 契约不稳，后面所有重试、对账、降级都是白搭。

```jsonc
{
  "schema_version": "1.0",
  "content_sha": "523acdd8f0e...",        // 生成此文件的 commit sha（40 位）
  "generated_by": "grad-japanese-l2/scripts/export_words.py",
  "count": 74,
  "items": [
    {
      "id": "1-1-008",                     // 稳定主键：课程-表-序号，永不复用
      "lemma": "事情",                      // 词形（NFC 规范化）
      "reading": "じじょう",                 // 假名读音（平假名）
      "kanji": ["事", "情"],                 // 逐字拆分，供写字练习排格
      "pos": "名詞",                        // 词性
      "tags": ["一题", "二题"],              // 用途标签
      "flags": {                            // 与 gen_words.py 的 ✔/✘ 四分类一一对应
        "has_kanji": true,
        "need_kanji": false,               // 须补汉字（✘）
        "katakana": false,
        "affix": false
      },
      "source": { "lesson": 3, "table": "1-1", "printed_page": 8 },
      "note": "老师复习课点名：一题只考汉字词"
    }
  ]
}
```

### 2.1 契约的七条规矩

| # | 规矩 | 为什么 |
| :-- | :-- | :-- |
| 1 | **字段只加不改**：新增字段一律带默认值语义；删除字段要升 `schema_version` 主版本 | 工具旧版本读到新文件不会崩 |
| 2 | **不含时间戳、不含随机 id、数组按 `id` 排序** | 同样的输入必须产出字节级相同的文件，artifact 哈希才有意义 |
| 3 | **文本 UTF-8 + NFC** | 日文「は」的 NFD/NFC 混用会让"看起来一样"的两个词对不上，diff 天天炸 |
| 4 | **`id` 永久不复用**；删词只打 `"deprecated": true` | 写字练习卷的题号要能跨学期对上；直接删会让历史对照断掉 |
| 5 | **一个文件一个 `count`**，且 `count == len(items)` | 一眼能看出"导出少了一半" |
| 6 | 工具侧**遇到未知字段忽略、遇到必需字段缺失立刻 fail**，报错要带 JSON Pointer（`/items/37/reading`） | 排障时不用猜 |
| 7 | `schema_version` 主版本不匹配时**拒绝构建并提示升级工具** | 比"静默渲染出错版"好一万倍 |

### 2.2 导出脚本（内容侧，唯一的产出点）

```bash

# grad-japanese-l2/scripts/export_words.py
python3 scripts/export_words.py \
  --src 考试/_final/words_table.md \
  --out dist/words.json \
  --content-sha "$GITHUB_SHA"

# 自检：count==74、无重复 id、reading 必须全平假名、kanji 拼起来等于 lemma 过滤后的汉字
```

> 导出脚本要**自带断言**，不要指望下游发现脏数据。上游一声不响导出 73 项，下游渲染出一张少一格的练习卷，
> 这种事故在考前一天发现了也来不及。

---

## 3. 联动拓扑（三层）

```
 ┌──────────────────────────┐   ①push to main（路径命中 考试/**）
 │ grad-japanese-l2        │
 │  export_words.py        │──→ dist/words.json ──→ [artifact: words-<sha>]
 │  notify job             │
 └───────────┬──────────────┘   ②repository_dispatch: content-updated
             │                     {content_sha, artifact_run_id, schema_version}
             ▼
 ┌──────────────────────────┐   ③gh run download -R content/repo <run_id>
 │ kanji-tool               │←──── words.json（覆盖 vendor/words.json）
 │  validate → build → test │
 │  → publish → report      │
 └───────────┬──────────────┘
             │ ④Pages 原子发布（两次成功才切换）
             ▼
      https://codinggeoff.github.io/kanji-tool/

 ⑤每小时 reconcile：比对 content main sha ⇄ vendor/content_sha.txt，不一致 ⇒ 补发 dispatch（最多 3 次/天）
```

**为什么"信号 + 产物"两层，而不是直接把文件推进工具仓库？**
把文件推进去意味着工具仓库每次内容更新都要多一个 commit（内容是教材原文，会污染工具仓库历史，
也让"工具版本"和"内容版本"在同一个 `git log` 里纠缠）。artifact 是 90 天过期的临时介质，正好符合"数据是流动的、契约是持久的"。

---

## 4. 工作流设计（逐条给出）

### 4.1 内容仓库：导出 + 发货

```yaml

# grad-japanese-l2/.github/workflows/export-words.yml
name: export-words
on:
  push:
    branches: [main]
    paths:

      - '考试/_final/words_table.md'
      - '考试/第*次课_*.md'
      - 'scripts/export_words.py'
  workflow_dispatch:

permissions:
  contents: read
  actions: read

concurrency:
  group: export-words
  cancel-in-progress: true      # 导出是幂等的，后来的覆盖先来的，安全

jobs:
  export:
    runs-on: ubuntu-latest
    outputs:
      sha: ${{ steps.v.outputs.sha }}
      count: ${{ steps.v.outputs.count }}
    steps:

      - uses: actions/checkout@v4
        with: { fetch-depth: 1 }

      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }

      - id: v
        run: |
          set -euo pipefail
          python3 scripts/export_words.py --src 考试/_final/words_table.md \
            --out dist/words.json --content-sha "$GITHUB_SHA"
          python3 - <<'PY'
          import json, os
          d = json.load(open('dist/words.json'))
          n = d['count']
          assert n == len(d['items']), 'count 不一致'
          assert len({i['id'] for i in d['items']}) == n, 'id 重复'
          print(f'count={n}')
          with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
              f.write(f'count={n}\nsha={d["content_sha"]}\n')
          PY

      - uses: actions/upload-artifact@v4
        with:
          name: words-${{ steps.v.outputs.sha }}
          path: dist/words.json
          retention-days: 90
          if-no-files-found: error

  dispatch:
    needs: export
    runs-on: ubuntu-latest
    steps:

      # App 令牌：只对 kanji-tool 有 contents:write（发 dispatch 需要）

      - uses: actions/create-github-app-token@v1
        id: app
        with:
          app-id: ${{ vars.KANJI_BOT_APP_ID }}
          private-key: ${{ secrets.KANJI_BOT_PRIVATE_KEY }}
          owner: ${{ github.repository_owner }}
          repositories: kanji-tool

      - name: Fire repository_dispatch
        env:
          GH_TOKEN: ${{ steps.app.outputs.token }}
          SHA: ${{ needs.export.outputs.sha }}
          COUNT: ${{ needs.export.outputs.count }}
        run: |
          set -euo pipefail
          gh api -X POST repos/${{ github.repository_owner }}/kanji-tool/dispatches \
            -f event_type=content-updated \
            -F client_payload[content_sha]="$SHA" \
            -F client_payload[artifact_run_id]="$GITHUB_RUN_ID" \
            -F client_payload[artifact_name]=words-$SHA \
            -F client_payload[schema_version]=1.0 \
            -F client_payload[count]="$COUNT" \
            -F client_payload[source_repo]="$GITHUB_REPOSITORY"
```

要点：

- `concurrency.cancel-in-progress: true` 只对**导出**成立（幂等）；**不要**在发布链路上这么写（见 4.2）。
- dispatch 失败**重试 3 次**（指数退避 2s/6s/18s）；三次都失败就**不阻塞内容仓库的 CI**（`continue-on-error: true`），
  因为 4.4 的 reconcile 会兜底。

- `artifact_run_id` 用 `$GITHUB_RUN_ID` 而不是"上一次 run"，避免拿到别人的产物。

### 4.2 工具仓库：接货 + 构建 + 发布

```yaml

# kanji-tool/.github/workflows/build-from-content.yml
name: build-from-content
on:
  repository_dispatch:
    types: [content-updated]
  workflow_dispatch:
    inputs:
      content_sha:        { required: false, description: '留空则用 vendor 里的快照' }
      artifact_run_id:    { required: false }
      dry_run:            { type: boolean, default: false }

permissions:
  contents: read

concurrency:
  group: kanji-build          # 同一时刻只允许一个构建在跑
  cancel-in-progress: false   # 关键：不取消正在进行的发布，后来的排队等

env:
  MIN_SCHEMA: '1.0'
  SCHEMA_MAJOR: '1'

jobs:
  fetch:
    runs-on: ubuntu-latest
    outputs:
      sha: ${{ steps.pick.outputs.sha }}
      source: ${{ steps.pick.outputs.source }}
    steps:

      - uses: actions/checkout@v4
      - name: 取词池（三档降级：artifact → vendor → 失败）
        id: pick
        env:
          GH_TOKEN: ${{ secrets.CONTENT_READ_TOKEN }}   # App 令牌（actions:read + contents:read）
          RUN_ID: ${{ github.event.client_payload.artifact_run_id || inputs.artifact_run_id }}
          SHA: ${{ github.event.client_payload.content_sha || inputs.content_sha }}
          SRC: ${{ github.event.client_payload.source_repo || 'CodingGeoff/grad-japanese-l2' }}
        run: |
          set -euo pipefail
          mkdir -p dist
          if [ -n "${RUN_ID:-}" ] && gh run download "$RUN_ID" -R "$SRC" -n "words-$SHA" -D dist; then
            echo "source=artifact" >> $GITHUB_OUTPUT
          elif [ -f vendor/words.json ]; then
            cp vendor/words.json dist/words.json
            echo "source=vendor" >> $GITHUB_OUTPUT
            echo "::warning::上流产物不可用，改用 vendor 快照"
          else
            echo "::error::既没有 artifact 也没有 vendor/words.json"; exit 1
          fi
          echo "sha=$(python3 -c 'import json;print(json.load(open("dist/words.json"))["content_sha"])')" >> $GITHUB_OUTPUT

      - uses: actions/upload-artifact@v4
        with: { name: words-input, path: dist/words.json, retention-days: 14 }

  validate:
    needs: fetch
    runs-on: ubuntu-latest
    steps:

      - uses: actions/checkout@v4
      - uses: actions/download-artifact@v4
        with: { name: words-input, path: dist }

      - name: JSON Schema + 业务断言
        run: |
          set -euo pipefail
          python3 scripts/validate_words.py dist/words.json --min-schema "$MIN_SCHEMA"

          # 业务断言：74 项、reading 全平假名、kanji 非空当且仅当 has_kanji
          python3 scripts/assert_words.py dist/words.json

      - name: 与 vendor 做 diff（写进 job summary）
        run: python3 scripts/diff_words.py vendor/words.json dist/words.json >> $GITHUB_STEP_SUMMARY

  build:
    needs: [fetch, validate]
    runs-on: ubuntu-latest
    steps:

      - uses: actions/checkout@v4
      - uses: actions/download-artifact@v4
        with: { name: words-input, path: dist }

      - uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'

      - run: npm ci --prefer-offline --no-audit
      - run: npm run build -- --words dist/words.json --out out/
      - name: 产物自检（大小、必备文件、无外链）
        run: |
          set -euo pipefail
          test -f out/index.html
          test "$(find out -type f | wc -l)" -ge 3
          ! grep -RIl 'http://\|https://cdn\|googleapis' out/ || (echo "::error::产物含外部依赖"; exit 1)
          du -sh out/

      - uses: actions/upload-pages-artifact@v3
        with: { path: out }

  publish:
    needs: [build, validate]
    if: ${{ !inputs.dry_run }}
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deploy.outputs.page_url }}
    permissions:
      pages: write
      id-token: write
    steps:

      - id: deploy
        uses: actions/deploy-pages@v4      # 原子发布：只有这一步成功才切换线上

  commit-snapshot:
    needs: [fetch, validate, publish]
    if: ${{ !inputs.dry_run && needs.fetch.outputs.source == 'artifact' }}
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:

      - uses: actions/checkout@v4
      - run: |
          set -euo pipefail
          cp dist/words.json vendor/words.json
          echo "${{ needs.fetch.outputs.sha }}" > vendor/content_sha.txt
          git config user.name  'kanji-bot[bot]'
          git config user.email 'kanji-bot@users.noreply.github.com'
          git add vendor/
          git diff --cached --quiet && exit 0
          git commit -m "chore(vendor): sync words.json @ ${{ needs.fetch.outputs.sha }} [skip-sync]"
          git push
```

```yaml

# kanji-tool/.github/workflows/reconcile.yml —— 对账（信号丢了也能自愈）
name: reconcile
on:
  schedule: [{ cron: '17 * * * *' }]     # 每小时 17 分
  workflow_dispatch:

jobs:
  check:
    runs-on: ubuntu-latest
    steps:

      - uses: actions/checkout@v4
      - name: 比对上游 head 与 vendor 记录
        env:
          GH_TOKEN: ${{ secrets.CONTENT_READ_TOKEN }}
        run: |
          set -euo pipefail
          UP=$(gh api repos/CodingGeoff/grad-japanese-l2/commits/main --jq .sha)
          LOCAL=$(cat vendor/content_sha.txt 2>/dev/null || echo none)

          # 判"内容是否变化"要比对词池文件本身，不是整个仓库的 sha（否则音频一提交就重跑）
          UP_WORDS=$(gh api repos/CodingGeoff/grad-japanese-l2/commits?path=考试/_final/words_table.md\&per_page=1 --jq '.[0].sha')
          ...

          # 若不一致 → 触发本仓库 workflow_dispatch（content_sha 留空 ⇒ 走 artifact 或 vendor）
```

> 对账的判据用**词池文件的 last-commit** 而不是仓库 head，否则一提交音频就触发重建，纯浪费。

### 4.3 每日快照（可选，成本 0）

`schedule: '0 20 * * *'`（JST 05:00）跑一次 `dry_run=true` 的完整构建，
**只写 job summary 不发布**——它的作用是"如果今天内容坏了，早上就能知道"，而不是每晚重发一版。

### 4.4 触发面收窄表（防死循环）

| 事件 | 会不会发 dispatch | 会不会发布 | 备注 |
| :-- | :--: | :--: | :-- |
| 内容仓库 push main（命中词池路径） | ✅ | — | 唯一正常入口 |
| 内容仓库 push main（只改 `docs/`、音频） | ❌ | — | `paths` 不命中 |
| 工具仓库 push main（改代码） | — | ✅（路径命中 `src/**`） | 自建自发的常规 CI |
| 工具仓库 bot 提交 `vendor/` | — | ❌ | `if: github.actor != 'kanji-bot[bot]'` + commit 带 `[skip-sync]` |
| 工具仓库提 PR 回内容仓库 | ❌ | ❌ | PR 不触发 dispatch（只有 push to main 才触发） |
| reconcile 补发 | ✅（最多 3 次/天） | ✅ | 幂等：同 sha 已发布则 skip |

---

## 5. 幂等、并发与"同一版只发一次"

1. **幂等键 = `content_sha`**。发布前检查 `vendor/content_sha.txt` 与本次 `sha`：
   相同且 `out/` 的 manifest 哈希也相同 ⇒ **直接 skip**（打印 `::notice::already published`）。

2. **产物 manifest**：构建时生成 `out/.manifest.json`（`{文件: sha256}`），发布时作为 artifact 一起上传。
   两次构建的 manifest 不同 ⇒ 不是"工具抖动"就是"内容变了"，都值得看一眼。

3. **`concurrency.cancel-in-progress: false`**：发布链路绝不取消，宁可排队。
   取消一个正在 `deploy-pages` 的 job，会出现"artifact 传上去了、Pages 还是旧的、工具以为发了"的三方不一致。

4. **重试策略**：网络类失败（`gh run download` 502/超时）重试 3 次；schema 类失败**不重试**（重试只会浪费 30 分钟）。
5. **发布后校验**：`publish` 之后加一步 `smoke`，用 `curl -sSf https://codinggeoff.github.io/kanji-tool/` 检查 200 + 关键字，
   失败则**记录并告警**（Pages 生效有 20–60 s 延迟，这一步要 `retry 5 次 × 15 s`，避免假警报）。

---

## 6. 失败降级矩阵（这张表是本设计的核心）

| 故障点 | 现象 | 自动降级 | 用户看到 | 恢复 |
| :-- | :-- | :-- | :-- | :-- |
| `export_words.py` 断言失败 | 导出 job 红 | **不发 dispatch** | 线上旧版 | 修内容；工具侧无感 |
| 导出成功、dispatch 丢失 | 内容仓库绿、工具没动静 | reconcile 每小时补发（≤3 次/天） | 线上旧版（最多滞后 1 小时） | 自动 |
| dispatch 到货、`gh run download` 失败（artifact 过期/权限） | fetch 降级 | **改用 `vendor/words.json`** + `::warning::` | 线上旧版，但构建/测试全绿 | 修令牌或重跑导出 |
| artifact 与 vendor 都没有 | fetch 红 | 直接失败、不发布 | 线上旧版 | 手工 `workflow_dispatch` |
| schema 主版本不兼容 | validate 红 | 不构建、不发布，报 JSON Pointer | 线上旧版 | 升级工具后重跑 |
| 构建成功、页面自检失败（外链/缺文件） | build 红 | 不发布 | 线上旧版 | 修模板 |
| `deploy-pages` 失败 | publish 红 | **线上仍是上一版**（原子切换） | 旧版可用 | 重跑 publish（可只重跑失败 job） |
| 发布后 smoke 5xx | 告警 | 不自动回滚（Pages 生效延迟易误判），但**写 summary 标记** | 可能短时旧版 | 人工确认后重跑 |
| 工具仓库 push 到 vendor 失败（分支保护） | commit-snapshot 红 | **不影响已发布的线上** | 正常 | 人工合并 |
| 内容仓库私有 + 工具令牌过期 | fetch 降级到 vendor | 仍能构建 | 旧词池，页面照常 | 轮换令牌（见 §7） |

**设计原则**：任何一条链路断掉，线上都必须"至少和上一版一样好"。**降级优先于失败，失败优先于脏发布。**

---

## 7. 认证与权限（最小可用集）

| 主体 | 令牌 | 权限 | 存放 | 轮换 |
| :-- | :-- | :-- | :-- | :-- |
| 内容仓库 → 发 dispatch | **GitHub App** `kanji-bot` installation token | `kanji-tool: contents:write`（发 dispatch 只需这个） | `secrets.KANJI_BOT_PRIVATE_KEY` + `vars.KANJI_BOT_APP_ID` | 私钥 12 个月轮换 |
| 工具仓库 → 读内容仓库 artifact | 同上 App 的另一份令牌 | `grad-japanese-l2: contents:read, actions:read` | `secrets.CONTENT_READ_TOKEN`（job 内用 `create-github-app-token` 现取，不预存） | 1 小时自动过期 |
| 工具仓库 → 发布 Pages | `actions/deploy-pages` | `pages:write`, `id-token:write` | 内置 `GITHUB_TOKEN` | — |
| 工具仓库 → commit vendor | 内置 `GITHUB_TOKEN` | `contents:write` | 无 | — |

**为什么不用 classic PAT**：classic PAT 是全账号权限、静态、不可审计到仓库级、泄露后要全站排查。
GitHub App 可以装到指定两个仓库、权限逐项、令牌 1 小时、有 `X-GitHub-Actor` 审计。

**分支保护与环境保护**：

- `kanji-tool` main：required checks = `validate` / `build` / `smoke`；禁用 force push。
- `github-pages` environment：先不加审批（自动化会卡住），**但**首版上线后如遇"错误内容被发布"，改为 required reviewer（人工卡一次），
  这是"可用性 vs 安全性"的显式取舍，写在 ADR 里。

- 内容仓库的 `KANJI_BOT_PRIVATE_KEY` 放在 **environment secret**（`name: kanji-dispatch`）而不是仓库 secret，
  这样只有 `dispatch` job 能读到。

**安全红线**：任何 workflow 里**禁止** `run: echo ${{ secrets.* }}`、禁止把 token 拼进 URL（会进日志）、
`pull_request_target` 一律不用（本设计不需要）。

---

## 8. 版本与兼容

| 维度 | 策略 |
| :-- | :-- |
| 契约 `schema_version` | `1.0` 起步；**加字段不改主版本**；删/改语义 ⇒ `2.0` 并保留 v1 读取器一个学期 |
| 工具版本 | `package.json` 语义化版本 + tag `v1.x`；产物页脚打印 `tool@1.4.2 · content@523acdd` |
| 依赖 | `npm ci` + `package-lock.json` 提交；Renovate 每周一 PR，CI 必过 |
| actions | 全部 **pin 到 SHA**（`uses: actions/checkout@<sha>`），Renovate 负责升级 |
| 教材内容 | 只进 artifact / 页面，**不进工具仓库**；工具仓库的 `vendor/words.json` 是唯一例外（已含内容，需仓库保持 private） |

> 注意：`vendor/words.json` 会把教材词表带进 `kanji-tool`。**`kanji-tool` 必须 private**。这条写进 README 与 ADR，不要靠记忆。

---

## 9. 可观测性

`$GITHUB_STEP_SUMMARY` 每次构建写一页：

```

## 词池同步报告

- content_sha: 523acdd (grad-japanese-l2 main)
- 来源: artifact words-523acdd（run 1234567）
- 条目: 74（+1 新增 / -0 删除 / 2 改写）
   + 1-1-041 賢明 けんめい（新增）
   ~ 1-1-008 事情 じじょう → じじょう（读音标注修正）

- 产物: out/ 12 文件 · manifest sha256 3f2a…
- 发布: https://codinggeoff.github.io/kanji-tool/ ✅
```

加两枚徽章：`build-from-content`（最近一次）与 `reconcile`（对账是否落后）。
**告警**：失败时可选 webhook（Discord/Slack）`continue-on-error: true`——通知失败绝不能拖垮主链路。

---

## 10. 测试矩阵（上线前必须跑通）

| 层次 | 用例 | 期望 |
| :-- | :-- | :-- |
| 契约 | 74 项标准词池 | validate 绿、count 一致 |
| 契约 | 缺 `reading` 一项 | 红，报 `/items/37/reading` |
| 契约 | `schema_version: 2.0` | 红，提示"请升级工具"，**不发布** |
| 契约 | `id` 重复 | 红 |
| 契约 | 词池 0 项（空文件） | 红（业务断言：≥70 项） |
| 渲染 | golden 快照（3 个词 × 3 种 flags） | 字节级一致 |
| 渲染 | 片假名 / 词缀 / 须补汉字 三类 | 分栏正确、不串栏 |
| 页面 | Playwright 打开 `out/index.html` | 关键元素存在、无 404、无外链请求 |
| 发布 | `dry_run=true` | 构建全绿、**线上不变** |
| 降级 | 故意让 `gh run download` 失败 | 走 vendor、`::warning::`、页面仍正常 |
| 降级 | 故意改坏模板 | build 红、**线上仍是上一版**（用 curl 前/后哈希对比验证） |
| 幂等 | 同一 sha 连跑两次 | 第二次 skip，Pages 无新部署 |
| 并发 | 同时触发两次 | 串行执行，最终只发布一版 |

**回滚演练**：`workflow_dispatch` 带 `content_sha=<旧 sha>` + `artifact_run_id=<旧 run>` ⇒ 重发旧版，
验证"能否在 5 分钟内退回昨天"。**没有演练过的回滚等于没有回滚。**

---

## 11. 上线步骤（第一次落地）

1. 在 `kanji-tool` 建 GitHub App `kanji-bot`，装到两个仓库；下载私钥 → 存 secret。
2. `kanji-tool` 加 `scripts/{validate,assert,diff}_words.py` 与 `vendor/words.json`（初始快照，来源=当前 main）。
3. 先在工具仓库用 `workflow_dispatch` + `dry_run=true` 跑通（**不碰线上**）。
4. 在内容仓库加 `scripts/export_words.py`（带断言）与 `export-words.yml`，`dispatch` job 先 `if: false` 干跑。
5. 手动 `gh api` 发一次 dispatch，验证工具侧 `fetch` 能拉到 artifact。
6. 开 `publish`（真发布），确认 Pages 切换、smoke 绿。
7. 开 `reconcile` 定时；观察 24 小时无异常循环。
8. 做一次"故障演练"：临时把 `words_table.md` 改坏 → 预期内容仓库红、工具不发布、线上不变 → 还原。

---

## 12. 决策记录（ADR 摘要）

| # | 决策 | 备选 | 理由 |
| :-- | :-- | :-- | :-- |
| 1 | 用 `repository_dispatch` 而非 `workflow_call` | 可复用工作流 | `workflow_call` 只能在同一仓库内调用，跨仓库不可行 |
| 2 | 数据走 artifact，不走 dispatch payload | 直接把 JSON 塞 payload | payload ≤64 KB、日志留痕、内容仓 private |
| 3 | 工具仓库保留 `vendor/words.json` | 完全依赖上游 | 断网/令牌过期时仍可构建；也是 reconcile 的比对基准 |
| 4 | 不用 submodule / 不用工具仓库 clone 内容仓库 | — | 300 MB+ 音频、private 高权限令牌、CI 时间 |
| 5 | 发布链路 `cancel-in-progress: false` | 一律取消 | 避免"artifact 已传、Pages 没切"的三方不一致 |
| 6 | 用 App 令牌 | classic PAT | 仓库级最小权限、1 小时过期、可审计 |
| 7 | reconcile 用"词池文件 last-commit" | 仓库 head | 否则提交音频就重建，纯浪费 |
| 8 | 对账最多 3 次/天 | 无限 | 防止上游故障时把 Actions 分钟数烧光 |

---

## 13. 风险表

| 风险 | 概率 | 影响 | 缓解 |
| :-- | :--: | :--: | :-- |
| 教材内容经 `kanji-tool` 泄露 | 低 | **高** | 两仓库均 private；`vendor/` 含内容写进 README 警告；Pages 站点 `robots.txt` 全禁 + `noindex` |
| 令牌泄露 | 低 | 高 | App + 1 小时令牌 + 不落日志；GitHub secret scanning 开启 |
| dispatch 静默丢失 | 中 | 低 | reconcile 兜底（≤1 小时滞后） |
| 词池脏数据导致的错页 | 中 | 中 | 导出侧断言 + 工具侧 validate + 空/少项即 fail |
| Actions 分钟数超支 | 中 | 低 | 定时只跑 dry_run；reconcile 限次；缓存 npm |
| 两仓库版本漂移（工具旧读新契约） | 中 | 中 | `MIN_SCHEMA` 校验 + 主版本拒绝 |
| Pages 生效延迟造成假报警 | 高 | 低 | smoke 重试 5×15s 再判失败 |

---

## 14. 与现有站点的关系

- 内容站点（`grad-japanese-l2`）：`docs/index.html` → `final.html` / `lessons.html` / `kaochang.html`，**单文件、无外部依赖**，继续保持。
- 工具站点（`kanji-tool`）：练习卷 / 汉字卡产物，独立 Pages，两站互加一行链接即可，**不做跨站 iframe**（沙箱无网络、也避免耦合）。
- 联动只交换 `words.json`，**不交换 HTML**——站点样式各管各的，谁改版都不牵连对方。
