"""The page a phone can open, see phone.py. It loads nothing from the internet."""

import html
import json

from . import phrases

FORM = "https://github.com/BryanPuckettGH/remappy-buttons/issues/new?template=handheld-report.yml"

# The same drawing as RemappyLogo in src/logo.tsx.
LOGO = """<svg class="logo" viewBox="0 0 64 64" aria-hidden="true"><defs>
<linearGradient id="t" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#17402f"/><stop offset="1" stop-color="#0a1712"/></linearGradient><linearGradient id="r" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7cf0b0"/><stop offset="1" stop-color="#22b8a0"/></linearGradient><radialGradient id="g"><stop offset=".3" stop-color="#5fe0a8" stop-opacity=".5"/><stop offset="1" stop-color="#34d399" stop-opacity="0"/></radialGradient></defs>
<rect x="1" y="1" width="62" height="62" rx="15" fill="url(#t)" stroke="#62dfa0" stroke-opacity=".5" stroke-width="1.5"/><circle cx="32" cy="38" r="25" fill="url(#g)"/>
<path d="M20 9.5 H42 M37.6 5.2 L42.4 9.5 L37.6 13.8 M44 18.5 H22 M26.4 14.2 L21.6 18.5 L26.4 22.8" stroke="#d6fbe6" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
<path d="M19 27 H45 C52 27 56 36 56 44 C56 51 49 53 45 47 L43 44.5 H21 L19 47 C15 53 8 51 8 44 C8 36 12 27 19 27 Z" fill="url(#r)"/>
<g fill="#0a2318"><path d="M19.4 31.5h3.6v3h3v3.6h-3v3h-3.6v-3h-3v-3.6h3z"/><circle cx="42.5" cy="33" r="2.4"/><circle cx="46.8" cy="37.6" r="2.4"/></g></svg>"""

FRAME = """<!doctype html><html lang="LANGUAGE"><meta charset="utf-8"><title>Remappy Buttons</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#09120e;color:#fff;
font:17px/1.45 system-ui,sans-serif}main{width:min(420px,92vw);text-align:center;padding:28px 0}
h1{font-size:26px;margin:18px 0 6px}p{color:#b3c9be;margin:0 0 22px}
.logo{width:92px;height:92px;border-radius:22px;box-shadow:0 0 44px #34d39966}
button{display:block;width:100%;padding:18px;border:0;border-radius:14px;background:linear-gradient(90deg,#7cf0b0,#22b8a0);color:#0a2318;
font:700 19px/1.3 system-ui,sans-serif}button:focus-visible{outline:3px solid #fff}
#say{min-height:3em;color:#fff}
ol{text-align:left;color:#d3e6dc;padding-left:22px;margin:0 0 22px}li{margin:6px 0}
textarea{width:100%;height:38vh;margin-top:22px;padding:12px;border-radius:12px;border:1px solid #ffffff2a;background:#0e1b15;color:#c4d9ce;
font:12px/1.45 ui-monospace,monospace;white-space:pre}
</style><main>LOGO BODY</html>"""

# [name] is a phrase, and SAY holds those that the script needs.
REPORT = """<h1>[thanks]</h1>
<p>[sees]</p>
<ol><li>[step1]</li><li>[step2]</li><li>[step3]</li></ol>
<button id="b">[copy]</button><div id="say" role="status"></div>
<textarea id="report" readonly aria-label="[report]">TEXT</textarea></main><script>
const $=i=>document.getElementById(i),words=SAY;
$("b").onclick=()=>{const t=$("report");t.focus();t.select();t.setSelectionRange(0,t.value.length);let ok=false;
try{ok=document.execCommand("copy")}catch{}
$("say").textContent=ok?words.copied:words.by_hand;
if(ok)setTimeout(()=>window.open("FORM","_blank")||(location.href="FORM"),700)};
</script>"""


def _page(body, language, device, *say):
    """`say`: the phrases for the script."""
    words = phrases.speak(language, device)
    page = FRAME.replace("LOGO", LOGO).replace("LANGUAGE", language).replace("BODY", body)
    script = json.dumps({k: words[k] for k in say}).replace("<", "\\u003c")      # nothing in it can end the script
    for k, v in words.items():
        page = page.replace(f"[{k}]", html.escape(v))
    return page.replace("SAY", script)


def report(device, text, language="en"):
    # The report goes in last, so that nothing in it is taken for a place to fill in.
    return _page(REPORT.replace("FORM", FORM), language, device, "copied", "by_hand").replace("TEXT", html.escape(text))
