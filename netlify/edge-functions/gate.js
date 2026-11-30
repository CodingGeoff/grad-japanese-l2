// 可选的访问密码门 —— Netlify Edge Function（免费版即可用）
//
// 为什么需要它：Netlify 官方的「Password protection」是 Pro 套餐（约 $19/月）功能。
// 但 Edge Functions 免费版就能跑，所以这里用 20 行代码自己实现一道门：
//   · 没设 SITE_PASSWORD 环境变量 → 函数直接放行，等于不存在
//   · 设了 → 首次访问弹一个极简密码框，通过后写 7 天有效的 cookie
//
// 启用步骤见 DEPLOY.md「隐私保护」一节。
// 注意：这是「挡住路人」级别的保护，不是军事级安全 —— 密码通过 HTTPS POST 提交，
//       cookie 存的是密码的 SHA-256，不是明文。对私人学习资料完全够用。

async function sha256(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(buf))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

// 读环境变量：新版 Netlify 用 Netlify.env，旧运行时用 Deno.env
function readPassword() {
  try {
    if (typeof Netlify !== "undefined" && Netlify?.env?.get) {
      return Netlify.env.get("SITE_PASSWORD") || "";
    }
  } catch (_) {}
  try {
    return Deno.env.get("SITE_PASSWORD") || "";
  } catch (_) {
    return "";
  }
}

const PAGE = (error) => `<!DOCTYPE html>
<html lang="zh"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>需要密码</title>
<style>
  body{margin:0;min-height:100vh;display:grid;place-items:center;background:#f5efe4;
       color:#3a2f24;font-family:"Noto Serif JP","Songti SC",Georgia,serif}
  form{background:#fffdf7;padding:2.5rem 2rem;border-radius:10px;
       box-shadow:0 2px 14px rgba(60,40,20,.12);text-align:center;max-width:22rem}
  h1{font-size:1.1rem;margin:0 0 .4rem;color:#a6341b;letter-spacing:.08em}
  p{font-size:.85rem;margin:0 0 1.4rem;color:#6b5a48}
  input{width:100%;padding:.6rem .8rem;border:1px solid #d9c9b1;border-radius:6px;
        font-size:1rem;background:#fffaf2;color:#3a2f24}
  button{margin-top:1rem;width:100%;padding:.65rem;border:0;border-radius:6px;
         background:#a6341b;color:#fffdf7;font-size:.95rem;cursor:pointer;letter-spacing:.06em}
  button:hover{background:#c5713e}
  .err{color:#a6341b;font-size:.8rem;margin-top:.9rem}
</style></head>
<body><form method="POST">
  <h1>読書ビューア</h1>
  <p>本页面为私人学习资料，请输入访问密码</p>
  <input type="password" name="password" autofocus required>
  <button type="submit">进入</button>
  ${error ? '<div class="err">密码不对，再试一次</div>' : ""}
</form></body></html>`;

export default async (request, context) => {
  const password = readPassword();
  if (!password) return; // 未设密码 → 完全不拦截

  const token = await sha256(password);

  // 已验证过的访客：直接放行
  if (request.cookies.get("reader_ok") === token) return;

  if (request.method === "POST") {
    const body = await request.formData().catch(() => null);
    if (body && (await sha256(String(body.get("password") || ""))) === token) {
      // 通过 → 种 cookie 并回到原页面
      context.cookies.set({
        name: "reader_ok",
        value: token,
        httpOnly: true,
        sameSite: "Lax",
        secure: true,
        path: "/",
        maxAge: 60 * 60 * 24 * 7,
      });
      return context.rewrite(new URL(request.url));
    }
    return new Response(PAGE(true), {
      status: 401,
      headers: { "content-type": "text/html; charset=utf-8", "x-robots-tag": "noindex, nofollow" },
    });
  }

  return new Response(PAGE(false), {
    status: 401,
    headers: { "content-type": "text/html; charset=utf-8", "x-robots-tag": "noindex, nofollow" },
  });
};

export const config = { path: "/*" };
