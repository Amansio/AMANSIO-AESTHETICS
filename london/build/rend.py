"""Chromium rasterizer: one persistent page, SVG in, JPEG/PNG out. Layer PNGs preloaded once as <image> defs (cached static layers)."""
import base64, os
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = base64.b64encode(open(f"{HERE}/Poppins-Bold.ttf", "rb").read()).decode()
def page_html(w, h, layers):
    imgs = "".join(f'<image id="{k}" width="{iw}" height="{ih}" href="data:image/png;base64,{base64.b64encode(open(p,"rb").read()).decode()}"/>'
                   for k, (p, iw, ih) in (layers or {}).items())
    return (f'<html><head><style>@font-face{{font-family:Poppins;font-weight:700;src:url(data:font/ttf;base64,{FONT})}}'
            f'html,body{{margin:0;background:#000;overflow:hidden}}#s{{width:{w}px;height:{h}px}}</style></head><body>'
            f'<svg width="0" height="0" style="position:absolute"><defs>{imgs}</defs></svg><div id="s"></div></body></html>')
class R:
    def __init__(self, w=1080, h=1920, layers=None, scale=1):
        self.pw = sync_playwright().start()
        self.b = self.pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--disable-gpu"])
        self.p = self.b.new_page(viewport=dict(width=w, height=h), device_scale_factor=scale)
        self.p.set_content(page_html(w, h, layers)); self.p.wait_for_timeout(400)
    def shot(self, svg, out, q=None, transparent=False):
        self.p.evaluate("s=>{document.getElementById('s').innerHTML=s}", svg)
        if transparent:
            self.p.evaluate("()=>{document.body.style.background='transparent';document.documentElement.style.background='transparent'}")
            self.p.locator('#s').screenshot(path=out, omit_background=True)
        elif q: self.p.screenshot(path=out, type="jpeg", quality=q)
        else: self.p.screenshot(path=out)
    def close(self): self.b.close(); self.pw.stop()
