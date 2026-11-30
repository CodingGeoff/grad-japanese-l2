# 部署指南 · 《日语泛读教程1》読書ビューア

把 `textbooks/日语泛读教程1/日语泛读教程1_読書ビューア.html`（全 6 课，1.07MB 单文件，
无任何外部依赖）发布成一个可以在手机/平板上打开的网址。

仓库里已经准备好了全部脚手架，**你不需要手写任何配置文件**：

| 文件 | 作用 |
| :-- | :-- |
| `scripts/build-site.sh` | 把源 HTML 组装成 `site/index.html`（Netlify 和 GitHub Pages 共用） |
| `scripts/deploy-netlify.sh` | 一条命令部署到 Netlify |
| `netlify.toml` | Netlify 构建配置 |
| `site-static/robots.txt` `_headers` | 防搜索引擎收录 |
| `netlify/edge-functions/gate.js` | 可选的访问密码门（免费版可用） |
| `deploy/pages-workflow.yml` | GitHub Pages 自动部署流水线（需复制进 `.github/workflows/`，见方案 D） |
| `scripts/install-pages-workflow.sh` | 帮你完成上面那次复制 |

> `site/` 是构建产物，已加进 `.gitignore`，不会污染仓库。源 HTML 始终只有一份，
> 构建时现取，改了教材内容重新构建即可。

---

## ⚠️ 先看这段：隐私与版权

README 里写明了「教材原文版权归出版方所有，仅作私人学习备份，**请勿外传或商用**」。
而本仓库是 **private** 的。部署到公网意味着性质变了，请先想清楚：

- **免费方案给的是「不公开的链接」，不是「加密的私有空间」**。
  Netlify 免费版 / GitHub Pages 的 URL 只要被人拿到就能打开，无法验证身份。
- 已默认做的防护：`robots.txt` 全禁 + `X-Robots-Tag: noindex` → **搜索引擎不会收录**，
  不会被 Google 搜到。
- 想要真正的密码保护，见下面 [隐私保护](#-隐私保护三种做法) 一节。

**结论建议**：只在「自己和几个同学知道链接」的范围内使用；不要发到公开社群/论坛。
如果只是想自己手机上看，其实 [方案 0](#方案-0其实你可能不需要部署) 更省事。

---

## 方案对比

| | 需要付费? | 私有仓库能用? | 能加密码? | 上手时间 |
| :-- | :-- | :-- | :-- | :-- |
| **A. Netlify 拖拽** | 免费 | ✅ 能 | ❌（需 Pro） | **2 分钟** |
| **B. Netlify CLI** | 免费 | ✅ 能 | ⚠️ 用 Edge Function 可自制 | 5 分钟 |
| **C. Netlify Git 集成** | 免费 | ✅ 能 | ⚠️ 同上 | 8 分钟，之后 push 自动更新 |
| **D. GitHub Pages** | 私有仓库需 **Pro**（$4/月） | ❌ 免费版必须把仓库转公开 | ❌ | 10 分钟 |

> 📌 **D 的坑**：GitHub Pages 在免费套餐下**只支持公开仓库**。要用 Pages 又不想公开教材，
> 必须升级 GitHub Pro。否则就得把整个 private 仓库（含全部教材 md）转成 public —— 不建议。
>
> 📌 **本仓库的现实情况**：Arena 的 GitHub App 既没有 Pages 权限、也没有 `workflows`
> 权限（推不了 `.github/workflows/**`），所以方案 D 有两处必须你亲自动手：
> ① 跑一次 `scripts/install-pages-workflow.sh` 把流水线复制到位；② 在 Settings 里点两下开关。
> 具体位置下面都写了。**方案 A/B/C 完全不受影响，命令我已经全部备好。**

**推荐：先用 A 快速验证效果，满意了再换成 C 做长期自动部署。**

---

## 方案 0：其实你可能不需要部署

只想在手机上看 → 不用部署：

1. GitHub 手机 App 打开仓库 → 找到那个 `.html` → 右上 `···` → **Download**
2. 用 Safari/Chrome 打开下载的文件，加到主屏幕

想要一个真正的网址再往下看。

---

## 方案 A：Netlify 拖拽上传（最快，零命令行）

适合：想马上看到结果，不介意以后手动更新。

1. 在本仓库根目录执行，生成发布目录：

   ```bash
   bash scripts/build-site.sh site
   ```

   完成后会得到 `site/`，里面有 `index.html` `robots.txt` `_headers` `.nojekyll`。

2. 打开 <https://app.netlify.com/signup>，用 GitHub 账号登录（免费，不用绑卡）。

3. 进 <https://app.netlify.com/drop> —— 把整个 **`site` 文件夹**拖进那个虚线框。
   ⚠️ 拖文件夹，不是拖 `index.html` 单个文件。

4. 等 10 秒左右，会跳到一个随机名字的站点，形如
   `https://sparkling-tanuki-3f8a21.netlify.app`，点开就是你的読書ビューア。

5. 改网址（可选）：**Site configuration → Change site name** → 例如 `nihongo-dokusho`
   → 地址变成 `https://nihongo-dokusho.netlify.app`。

6. 以后教材更新了：重跑第 1 步，然后在 **Deploys** 页把新的 `site` 文件夹再拖一次。

---

## 方案 B：Netlify CLI（一条命令）

适合：不想每次开浏览器拖文件。

```bash
bash scripts/deploy-netlify.sh          # 发正式版
bash scripts/deploy-netlify.sh --draft  # 发一个临时预览 URL，不动正式站
```

首次运行会：自动装 `netlify-cli` → 打开浏览器登录 → 问你站点名字 → 上传。
之后再跑就直接复用了，一条命令 20 秒搞定。

> 没有 Node？装一下 <https://nodejs.org>，或者退回方案 A。

---

## 方案 C：Netlify Git 集成（push 自动部署，推荐长期使用）

适合：以后还会补《日语泛读教程2》、想改完 `git push` 就自动更新网站。

1. 把本分支的改动合并进 `main` 并推到 GitHub（`netlify.toml` 和构建脚本必须在 `main` 上）。

2. 打开 <https://app.netlify.com/start> → 选 **Deploy to Netlify** 旁边的
   **Import an existing project** → **GitHub** → 授权 Netlify 访问你的仓库。
   > 授权页面记得勾选 **Only select repositories** → 选 `grad-japanese-l2`，
   > 别给整个账号的仓库权限。

3. 站点配置页面什么都不用改，`netlify.toml` 会自动被读取：
   - Build command: `bash scripts/build-site.sh site`
   - Publish directory: `site`

   直接点 **Deploy site**。

4. 一两分钟后拿到网址。以后 `git push` 到 `main`，Netlify 自动重新构建部署，
   还会保留每次部署的历史版本可一键回滚。

5. 私有仓库说明：Netlify 免费版**支持**从 private repo 构建，仓库继续保持 private 即可，
   不需要转公开。

---

## 方案 D：GitHub Pages

> 前提：GitHub **Pro/Team** 套餐 + 仓库 private；或者免费套餐 + 仓库转 public（不建议，
> 会把全部教材 md 一起公开）。

### 步骤

1. **把流水线装到位**（Arena 的 App 没有 `workflows` 权限，推不了这个目录，只能你本机复制）：

   ```bash
   bash scripts/install-pages-workflow.sh
   git add .github/workflows/pages.yml
   git commit -m "ci: 启用 GitHub Pages 自动部署"
   git push
   ```

   > 也可以在 GitHub 网页上做：**Add file → Create new file**，文件名填
   > `.github/workflows/pages.yml`，把 `deploy/pages-workflow.yml` 的内容（去掉开头那段
   > 说明注释）粘进去，Commit。网页提交走的是你自己的账号，不受 App 权限限制。

2. **打开 Pages 开关**（同样只能你手动做）：

   仓库 → **Settings** → 左侧 **Pages** → **Build and deployment** →
   Source 选 **GitHub Actions**。

   > 如果这个下拉框是灰的、或提示需要升级 → 说明你在免费套餐 + 私有仓库，Pages 用不了，
   > 请改用方案 A/B/C。

3. **给 Actions 写权限**（默认可能是只读，会导致部署失败）：

   **Settings** → **Actions** → **General** → 拉到 **Workflow permissions** →
   选 **Read and write permissions** → Save。

4. **触发部署**：把本分支合并进 `main` 后 push，`.github/workflows/pages.yml` 会自动跑；
   或者到仓库 **Actions** 标签页 → 选 `Deploy 読書ビューア to GitHub Pages` →
   **Run workflow** 手动触发。

5. 跑完后网址是 `https://codinggeoff.github.io/grad-japanese-l2/`
   （Actions 运行记录里也会直接显示这个链接）。

### 另一种不走 Actions 的做法：`/docs` 目录

如果你不想用 Actions，Pages 也支持直接发布某个分支的 `/docs` 目录：

```bash
bash scripts/build-site.sh docs          # 生成 docs/ 而不是 site/
git add docs                             # docs/ 没有被 ignore，正常 add 即可
git commit -m "site: publish 読書ビューア via /docs"
git push
```

然后 Settings → Pages → Source 选 **Deploy from a branch** →
Branch 选 `main` + `/docs` → Save。

> 缺点：1MB 的 HTML 会在 Git 里存一份副本，每次更新都增加仓库体积。所以更推荐 Actions 方式。

---

## 🔒 隐私保护（三种做法）

### 1. 什么都不做（当前默认）
`robots.txt` + `noindex` 已经保证不被搜索引擎收录。链接不外传就等于私有。
**成本：0。适合：只给自己和身边几个人用。**

### 2. Netlify Edge Function 自制密码门（免费，推荐）
仓库里已经写好了 `netlify/edge-functions/gate.js`，启用只要三步：

1. 打开 `netlify.toml`，把末尾 `[[edge_functions]]` 那三行的 `#` 去掉：

   ```toml
   [[edge_functions]]
     function = "gate"
     path    = "/*"
   ```

2. Netlify 后台 → **Site configuration → Environment variables** →
   Add variable → Key `SITE_PASSWORD`，Value 填你想要的密码 → 保存。

3. 重新部署（`bash scripts/deploy-netlify.sh`）。

之后访问站点会先看到一个和風密码框，输对了才放行，并记 7 天 cookie。
**没设 `SITE_PASSWORD` 时函数自动放行，不会影响正常访问**，所以可以放心先提交配置。

> 安全级别：挡路人足够。密码走 HTTPS POST，cookie 存 SHA-256 而非明文。

### 3. 官方付费方案
- **Netlify Pro**（约 $19/月）：Site configuration → Access & security →
  Visitor access → Password protection，一行搞定。
- **GitHub Pro**（$4/月）：私有仓库直接开 Pages，URL 只有仓库协作者登录 GitHub 后能看，
  是目前**最省心也最贴合「请勿外传」**的做法 —— 如果你已经在用 GitHub Pro，直接选方案 D。

---

## 自定义域名（可选）

Netlify：**Domain management → Add custom domain** → 按提示在你的 DNS 服务商加
`CNAME` 指向 `你的站点名.netlify.app`。Netlify 自动签发并续期 HTTPS 证书。

---

## 常见问题

**Q：URL 里为什么没有日文文件名？**
A：故意的。构建脚本把它改名成 `index.html` 了 —— 日文文件名在 URL 里会变成
`%E6%97%A5%E6%9C%AC...` 一长串，难分享，而且在 Windows / 部分 CDN 上会出编码问题。

**Q：手机上看排版正常吗？**
A：正常。源 HTML 自带 `viewport` 声明和响应式 CSS，移动端目录会自动收成抽屉式。

**Q：那个「PDF で印刷」按钮在线上还能用吗？**
A：能。它是纯前端的 `window.print()`，不依赖服务器。

**Q：1MB 的单页加载慢吗？**
A：Netlify / Pages 都默认开 gzip/brotli，实际传输约 250–350KB，4G 下 1 秒内。

**Q：想把那个 3.6MB 的 PDF 也挂上去？**
A：编辑 `scripts/build-site.sh`，取消 `reader.pdf` 那一行的注释即可，网址是 `/reader.pdf`。
> 注意：GitHub Pages 单文件上限 100MB、仓库建议 <1GB；Netlify 免费版带宽 100GB/月。
> 3.6MB 的 PDF 完全没压力。

**Q：改了教材内容，网站怎么更新？**
A：方案 C / D 是 `git push` 自动更新。方案 A / B 重跑一次构建再上传。
源文件只有 `textbooks/` 下那一份，改它就对了，不用去动 `site/`。

**Q：怎么彻底下线？**
A：Netlify → **Site configuration → Danger zone → Delete this site**。
GitHub Pages → Settings → Pages → 把 Source 改回 None。
