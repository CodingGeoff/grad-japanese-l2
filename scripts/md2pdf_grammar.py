#!/usr/bin/env python3
"""把 Markdown 深度精讲稿转成排版良好的 A4 PDF（Chromium 打印）。
用法: python3 scripts/md2pdf_grammar.py 输入.md 输出.pdf
"""
import sys, pathlib, re
import markdown
from playwright.sync_api import sync_playwright

CSS = """
@page { size: A4; margin: 15mm 14mm 16mm 14mm; }
* { box-sizing: border-box; }
body {
  font-family: "Noto Serif CJK JP", "Noto Serif CJK SC", serif;
  font-size: 10.2pt; line-height: 1.72; color: #1b1b1b; margin: 0;
  -webkit-font-feature-settings: "palt"; text-align: justify;
}
h1 {
  font-size: 21pt; text-align: center; margin: 0 0 6mm; padding: 6mm 3mm;
  border-top: 2.4pt solid #1b3a5c; border-bottom: 2.4pt solid #1b3a5c;
  background: #f4f7fa; color: #12283d; letter-spacing: .04em;
  page-break-after: avoid; page-break-before: always;
}
h1:first-of-type { page-break-before: avoid; }
h2 {
  font-size: 15pt; color: #fff; background: #1b3a5c; padding: 2.4mm 3mm;
  margin: 9mm 0 4mm; border-radius: 1.2mm; page-break-before: always;
  page-break-after: avoid; letter-spacing: .03em;
}
h2:first-of-type { page-break-before: avoid; }
h3 {
  font-size: 11.6pt; color: #12283d; margin: 6mm 0 2.4mm; padding-left: 2.6mm;
  border-left: 3.4pt solid #c8a45c; page-break-after: avoid;
}
p { margin: 0 0 2.1mm; }
ul, ol { margin: 0 0 2.4mm; padding-left: 5.5mm; }
li { margin: 0 0 1.1mm; }
blockquote {
  margin: 2.4mm 0; padding: 2mm 3mm; background: #f4f7fa;
  border-left: 3pt solid #7fa6c8; color: #223; page-break-inside: avoid;
}
blockquote p { margin: 0 0 1mm; }
blockquote p:last-child { margin-bottom: 0; }
strong { color: #8a1f11; font-weight: 700; }
code {
  font-family: "Noto Sans Mono CJK JP", monospace; font-size: 9.2pt;
  background: #eef1f4; padding: .3mm 1mm; border-radius: .8mm; color: #16324f;
}
hr { border: 0; border-top: .8pt solid #cfd6dd; margin: 5mm 0; }
table {
  width: 100%; border-collapse: collapse; margin: 2.6mm 0 3.4mm;
  font-size: 8.5pt; line-height: 1.45; page-break-inside: auto;
}
thead { display: table-header-group; }
tr { page-break-inside: avoid; }
th, td { border: .5pt solid #b9c2cb; padding: 1.2mm 1.6mm; vertical-align: top; text-align: left; }
th { background: #e3ebf2; color: #12283d; font-weight: 700; }
tbody tr:nth-child(even) { background: #fafbfc; }
td:first-child, th:first-child { white-space: nowrap; }
a { color: #1b3a5c; text-decoration: none; }
"""


def build(md_path: pathlib.Path, pdf_path: pathlib.Path, header: str = "老师圈画语法 · 两万字深度精讲"):
    text = md_path.read_text(encoding="utf-8")
    html_body = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "sane_lists", "attr_list", "md_in_html"],
        output_format="html5",
    )
    html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>{md_path.stem}</title><style>{CSS}</style></head><body>{html_body}</body></html>"""
    pdf_path = pdf_path.resolve()
    tmp = pdf_path.with_suffix(".print.html")
    tmp.write_text(html, encoding="utf-8")

    header_html = ('<div style="font-size:7pt;color:#98a4b0;width:100%;text-align:center;'
                   'font-family:serif;">' + header + '</div>')
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        page.goto(tmp.as_uri(), wait_until="load")
        page.emulate_media(media="print")
        page.pdf(
            path=str(pdf_path),
            format="A4",
            print_background=True,
            margin={"top": "15mm", "bottom": "16mm", "left": "14mm", "right": "14mm"},
            display_header_footer=True,
            header_template=header_html,
            footer_template='<div style="font-size:7.5pt;color:#6b7784;width:100%;text-align:center;font-family:serif;">— <span class="pageNumber"></span> / <span class="totalPages"></span> —</div>',
        )
        b.close()
    tmp.unlink(missing_ok=True)
    print("PDF ->", pdf_path, pdf_path.stat().st_size, "bytes")


if __name__ == "__main__":
    argv = sys.argv[1:]
    build(pathlib.Path(argv[0]), pathlib.Path(argv[1]), argv[2] if len(argv) > 2 else "期末日语满分全书 · 语法 ＋ 日译中")
