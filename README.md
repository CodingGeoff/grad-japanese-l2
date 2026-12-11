# grad-japanese-l2

研究生（大学院）公共日语 / 第二外语（L2）学习资料合集 · 私有仓库

> 适用对象：研究生阶段将日语作为第一外语 / 第二外语修读的同学  
> 整理人：CodingGeoff

---

## 📚 目录结构

```
.
├── README.md
├── DEPLOY.md                          # 部署指南（Netlify / GitHub Pages）
├── .gitignore
├── netlify.toml                       # Netlify 构建配置
├── deploy/pages-workflow.yml          # GitHub Pages 流水线（需复制进 .github/workflows/）
├── scripts/
│   ├── build-site.sh                  # 组装可发布的静态站点
│   ├── deploy-netlify.sh              # Netlify CLI 一键部署
│   └── install-pages-workflow.sh      # 把上面的流水线复制到 .github/workflows/
├── site-static/                       # 发布附加文件（robots.txt / _headers / .nojekyll）
├── netlify/edge-functions/gate.js     # 可选：访问密码门
└── textbooks/                         # 教材内容
    └── 日语泛读教程1/                 # 《日语泛读教程 1》（第一册）完整整理
        ├── 00_総目次.md               # 全册目录
        ├── 第1课_合併版.md … 第6课_合併版.md        # 各课合并版（原文 + 解析）
        ├── 第1课_完整解析/ … 第6课_完整解析/         # 逐课完整解析包
        │   ├── 第N课_课文原文.md
        │   ├── 第N课_＊＊＊_完全解析.md
        │   └── 课文逐句语法精讲/      # 逐句精读讲义
        ├── 日语泛读教程1_全一册_合訂版.md            # 全六课合订 Markdown（848KB 单文件）
        ├── 日语泛读教程1_読書ビューア.html           # 和風网页读书视图（含侧边栏 TOC / 主题切换 / 打印按钮）
        └── 日语泛读教程1_読書ビューア.pdf            # A4 排版 PDF（离线打印/批注用）
```

## 🎯 当前包含

### 《日语泛读教程 1》（第一册）

| 课次 | 主题 | 阅读 1 | 阅读 2 | 阅读 3 |
| :--: | :-- | :-- | :-- | :-- |
| 第1课 | 人生与选择 | 賢明な選択 | 高校恩師への手紙 | 日本からのメール |
| 第2课 | 色彩文化 | 衣服と色 | 部屋と色 | 信号と色 |
| 第3课 | 习惯与礼仪 | 習慣とマナー | 透明な殻 | 規則通りに行動する |
| 第4课 | 生命伦理 | 臓器移植 | — | — |
| 第5课 | 社会与家庭 | 日本の夫のジレンマ | SOHO | DINKS |
| 第6课 | 饮食文化 | ジャージャン面と餃子 | 寿司と天ぷら | 料理と酒の勧め方 |

每课包含：
- **课文原文**（原文 / 語注 / 外来語 / 语法 / 読解・表現 / 漢字の練習 / 訳文）
- **单词表**（6 列格式：序号 / 单词 / 读音 / 词性 / 教材释义 / 深度解析）
- **语法・句型深度解析**（接续 / 用法 / 例句 / 易混辨析）
- **逐句语法精讲**（R1 / R2 / R3 逐段拆解）

## 🖥️ 读书视图使用

打开 `textbooks/日语泛读教程1/日语泛读教程1_読書ビューア.html`：

- ☀️ / 🌙 主题切换（米黄紙 / 暗色），状态自动保存
- 📑 左侧目录可快速跳转，滚动时自动高亮当前章节
- 📶 顶部阅读进度条
- 🖨️ 右上角「PDF で印刷」按钮直接生成 A4 打印稿
- 📱 移动端自动收起为抽屉式目录

## 🚀 部署成网址

想用手机/平板打开一个网址而不是本地文件？仓库里已经备好全套脚手架：

```bash
bash scripts/build-site.sh site     # 生成发布目录 site/index.html
bash scripts/deploy-netlify.sh      # 一条命令发到 Netlify（免费版即可）
```

| 文件 | 作用 |
| :-- | :-- |
| `scripts/build-site.sh` | 组装静态站点（Netlify / GitHub Pages 共用，源 HTML 不复制进 Git） |
| `scripts/deploy-netlify.sh` | Netlify CLI 一键部署 |
| `netlify.toml` | Netlify 构建配置 |
| `deploy/pages-workflow.yml` | GitHub Pages 流水线（用 `scripts/install-pages-workflow.sh` 复制到位） |
| `site-static/` | `robots.txt` / `_headers`，默认禁止搜索引擎收录 |
| `netlify/edge-functions/gate.js` | 可选的访问密码门（免费版可用） |

四种方案（Netlify 拖拽 / CLI / Git 集成 / GitHub Pages）的完整步骤、隐私与版权注意事项、
加密码做法、常见问题，全部写在 **[DEPLOY.md](DEPLOY.md)**。

> ⚠️ 本仓库为 private，且教材原文有版权。部署到公网得到的是「不被搜索引擎收录的链接」，
> 而非加密的私有空间 —— 详见 DEPLOY.md 开头的隐私说明。

## 🌐 在线复习站（GitHub Pages）

**https://codinggeoff.github.io/grad-japanese-l2/** — 2026 期末冲刺「24天艾宾浩斯复习计划」每日学习页（侧栏 / 日历 / 知识搜索 / 打印）。

**2026-11-24 新增「课文全文 · 注音汇总」栏目**：侧栏总览按钮下方，与总览同级。共 3 个 tab：
- **📚 课文全文**：8 篇课文全文 + 汉字假名标注（ruby），共 191 行，逐篇可单独查看、🎧 单篇收听（`docs/audio/`，与复习计划同源）、👁 隐藏注音、键盘 ← → 切换、打印友好；深链 `#lesson/L01-R1` … `#lesson/L03-R2`、`#lessons`
- **✍ 必背句 15 句**：第四题「中译日」官方母本（3篇リーディング1「表現と文型」×每项第一句），句型标签 + ruby + 中文意译；🙈 隐藏日文（先译后看）/ 👁 隐藏注音双自测，单卡点按揭晓；深链 `#memorize`
- **🀄 会考汉字 174 词**：第1题汉字选读音 + 第2题读音写汉字（同一字宙）；《全考点深度解读》§1.2 总表 ＋ §2.2 反向表去重合并；按八篇分组、★107 高频／◎59 次高频／△8、级别・课文双筛选、关键词搜索、⚠ 陷阱方向、隐藏读音反向自测、多篇「亦见」标注；深链 `#kanji`
- 注音规范参考 [kanji-tool](https://kanji-tool.onrender.com/)（双引擎校验注音），必背句读音由 pykakasi 生成并人工复核；会考词按权威读音整词标注
- 数据文件 `docs/lessons.js`（`window.PLAN.lessons` / `.memorize` / `.examHanzi`，手工维护，`build_site.py` 重新生成 `data.js` 不会覆盖它）

## 📝 计划 / 待补

- [ ] 《日语泛读教程 2》
- [ ] 历年真题 / 研究生学位日语考试资料
- [ ] 语法树 / N1-N2 核心语法索引
- [ ] 假名与汉字词源小词典

## ⚠️ 版权声明

本仓库内所有教材原文版权归原教材出版方所有，整理稿为个人学习笔记，仅作私人学习备份，请勿外传或商用。
