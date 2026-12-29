"""python3 make_reel.py scripts/xxx.json → out/xxx.mp4（1080x1920, 30fps, 無音トラック付き）
必要なもの: playwright(chromium), ffmpeg, Noto Sans CJK JP
同じJSONからは毎回同じ映像になる（時刻tだけで絵が決まり、乱数や実時間を使わない）。"""
import json, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from rules import features
FPS = 30
def check(s):
    """分析結果にもとづく台本チェック。直すべき点を返す。"""
    e, t, f = [], s["title"], features(s["title"])
    if not s.get("pattern"): e.append("patternがない（references/patterns.mdの型番号を書く）")
    if not any(f[k] for k in ("お金", "2条件の掛け合わせ", "働きやすさ")): e.append("タイトルに、お金・働きやすさ・意外な掛け合わせのどれもない")
    if t.startswith("【") or "必見" in t: e.append("呼びかけで始まっている")
    if f["やり方・締切"]: e.append("やり方・締切型のタイトル")
    if len(t) > 24: e.append(f"タイトルが長い（{len(t)}字）")
    if s["scenes"][0]["type"] != "hook" or s["scenes"][0]["sec"] > 3: e.append("最初の場面はhookで3秒以内にする")
    n = sum(x["sec"] for x in s["scenes"])
    if not 15 <= n <= 35: e.append(f"長さが{n:.0f}秒（15〜35秒が目安）")
    if not s.get("source"): e.append("出典がない")
    return e
HTML = """<meta charset=utf8><style>
*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;overflow:hidden;background:var(--bg);color:var(--fg);font-family:'Noto Sans CJK JP';font-weight:900;word-break:keep-all}
#s{position:absolute;left:120px;width:768px;top:290px;transform-origin:top left}
.h{font-size:168px;line-height:1.22;white-space:nowrap;width:max-content;transform-origin:left}.a,.on b,.on span{color:var(--ac)}
.sub{display:inline-block;margin-top:44px;font-size:66px;background:var(--fg);color:var(--bg);padding:12px 30px;white-space:nowrap}
.t{font-size:76px;line-height:1.3;margin-bottom:44px;white-space:nowrap;width:max-content;transform-origin:left}
.l{display:flex;justify-content:space-between;align-items:baseline;font-size:52px;white-space:nowrap}.l b{font-size:74px}.l small{font-size:40px}
.b{height:46px;margin:8px 0 36px;background:var(--mu)}.on .b{background:var(--ac)}
.n{font-size:140px;color:var(--ac);white-space:nowrap;width:max-content;margin-bottom:56px;transform-origin:left}
.f{border-top:5px solid var(--mu);padding:28px 0 34px}.f p{font-size:48px}.f div{display:flex;justify-content:space-between;align-items:baseline;white-space:nowrap}.f b{font-size:96px}.f i{font-style:normal;font-size:76px;color:var(--ac)}
.v{padding:34px 36px 38px;margin-bottom:28px;background:var(--mu);color:var(--bg)}.v.w{background:var(--ac)}.v p{font-size:60px}.v div{display:flex;justify-content:space-between;font-size:52px;align-items:baseline;white-space:nowrap}.v b{font-size:84px}
.q{font-size:96px;line-height:1.35;position:relative;width:max-content;white-space:nowrap}.q u{position:absolute;left:0;top:50%;height:14px;background:var(--ac);text-decoration:none}
.k{font-size:300px;line-height:1.1;color:var(--ac)}.kn{font-size:128px;line-height:1.3;white-space:nowrap;width:max-content}.kv{font-size:96px}
#p{position:absolute;left:0;top:0;height:14px;background:var(--ac)}#src{position:absolute;left:120px;top:1204px;width:768px;font-size:28px;font-weight:500;opacity:.75}
</style><div id=p></div><div id=s></div><div id=src></div><script>
const TH={navy:['#10233F','#FFFFFF','#FF7A5F','#8FA3B8'],yellow:['#FFD91A','#16130A','#D3200F','#3A3210'],white:['#F4F4F1','#15171A','#0B57D0','#8D949E'],green:['#0E3B2E','#FFFFFF','#FFD23F','#8DB5A4']};
const E=x=>1-Math.pow(1-Math.min(1,Math.max(0,x)),3),fmt=(v,d)=>v.toLocaleString('ja',{minimumFractionDigits:d,maximumFractionDigits:d});let D,T;
function init(d){D=d;T=d.scenes.reduce((a,s)=>a+s.sec,0);src.textContent='出典：'+d.source;const c=TH[d.theme||'navy'];['bg','fg','ac','mu'].forEach((k,i)=>document.body.style.setProperty('--'+k,c[i]))}
const V={
hook:(s,u,i)=>s.lines.map((x,j)=>`<div class="h fit ${j==s.accent?'a':''}" style="opacity:${i==0?1:E((u-j*.12)/.2)}">${x}</div>`).join('')+`<div class=sub style="opacity:${i==0?1:E((u-.6)/.25)}">${s.sub}</div>`,
bars:(s,u)=>{const m=Math.max(...s.items.map(x=>x[1])),n=s.items.length,g=s.gap??(n>3?.12:.75);return `<div class="t fit">${s.title}</div>`+s.items.map((x,j)=>{const k=E((u-.15-j*g)/.5),d=String(x[1]).includes('.')?1:0;
 return `<div class="${j==(s.hide??s.top)?'on':''}" style="opacity:${Math.min(1,k*3)}"><div class=l><span>${n<=3?(j+1)+'位 ':''}${x[0]}</span><span><b>${s.prefix||''}${fmt(x[1]*k,d)}</b><small>${s.unit}</small></span></div><div class=b style="width:${x[1]/m*100*k}%"></div></div>`}).join('')},
reveal:(s,u)=>`<div class="n fit">${s.name}</div>`+s.facts.map((x,j)=>`<div class=f style="opacity:${E((u-.4-j*.7)/.25)}"><p>${x[0]}</p><div><b>${x[1]}</b><i>${x[2]||''}</i></div></div>`).join(''),
versus:(s,u)=>`<div class="t fit">${s.title}</div>`+s.sides.map((x,j)=>`<div class="v ${u>(s.winAt??99)&&j==s.win?'w':''}" style="transform:translateX(${(j?1:-1)*(1-E((u-.05-j*.35)/.3))*900}px)"><p>${x.name}</p>`+x.rows.map((r,q)=>`<div style="opacity:${E((u-1-q*.8)/.2)}"><span>${r[0]}</span><b>${r[1]}</b></div>`).join('')+`</div>`).join(''),
strike:(s,u)=>`<div class="t fit">${s.title}</div>`+s.items.map((x,j)=>`<div style="opacity:${E((u-j*s.gap)/.2)};margin-bottom:50px"><div class="q fit">${x[0]}<u style="width:${E((u-j*s.gap-.8)/.25)*100}%"></u></div><div class="q fit a" style="opacity:${E((u-j*s.gap-1.15)/.2)}">${x[1]}</div></div>`).join(''),
count:(s,u)=>{const j=Math.min(s.items.length-1,Math.floor(u/s.each)),w=u-j*s.each,x=s.items[j];return `<div class="t fit">${s.title}</div><div class=k>${x[0]}</div><div class="kn fit">${x[1]}</div><div class=kv style="opacity:${E((w-.25)/.15)}">${x[2]}</div>`}};
function draw(t){let u=t,i=0;while(i<D.scenes.length-1&&u>=D.scenes[i].sec){u-=D.scenes[i].sec;i++}
p.style.width=t/T*100+'%';const el=document.getElementById('s');el.style.transform='';el.innerHTML=V[D.scenes[i].type](D.scenes[i],u,i);
el.querySelectorAll('.fit').forEach(e=>{const w=e.offsetWidth;if(w>768)e.style.fontSize=parseFloat(getComputedStyle(e).fontSize)*768/w+'px'});// 1行に収める
const h=el.offsetHeight;if(h>890)el.style.transform=`scale(${890/h})`}
</script>"""
def main(path):
    s = json.loads(Path(path).read_text(encoding="utf-8"))
    if (e := check(s)): sys.exit("台本を直してください:\n- " + "\n- ".join(e))
    out = Path("out") / (Path(path).stem + ".mp4"); out.parent.mkdir(exist_ok=True)
    n = round(sum(x["sec"] for x in s["scenes"]) * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-",
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest", "-c:a", "aac", "-b:a", "128k",   # 無音の音声トラック
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", "-use_editlist", "0", "-bf", "0", str(out)], stdin=subprocess.PIPE)
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(viewport={"width": 1080, "height": 1920}); g.set_content(HTML)
        g.evaluate("d=>init(d)", s); g.evaluate("document.fonts.ready")
        for i in range(n):
            g.evaluate("t=>draw(t)", i / FPS); ff.stdin.write(g.screenshot(type="jpeg", quality=95))
        b.close()
    ff.stdin.close(); assert ff.wait() == 0
    print(out, f"{n/FPS:.1f}秒")
if __name__ == "__main__": main(sys.argv[1])
