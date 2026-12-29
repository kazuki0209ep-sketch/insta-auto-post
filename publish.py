"""投稿の本体。
  python3 publish.py next                 次に投稿する台本を選ぶ
  python3 publish.py post 台本 動画URL    Instagramへ投稿する
  python3 publish.py check                トークンとアカウントを確認する
  python3 publish.py refresh              トークンを60日延長し、新しい値をファイルに書く
トークンは環境変数 IG_TOKEN から読み、画面には出さない。"""
import json, os, sys, time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
HOST = os.environ.get("IG_HOST", "https://graph.instagram.com")
VER = os.environ.get("IG_API_VERSION") or "v25.0"
WAIT = float(os.environ.get("IG_WAIT", "60"))
STATE = Path("posted.json")
class IGError(Exception): pass
def api(method, path, versioned=True, **q):
    url, data = f"{HOST}/{VER + '/' if versioned else ''}{path}", None
    if path != "refresh_access_token": head = {"Authorization": "Bearer " + os.environ["IG_TOKEN"]}
    else: head = {}; q["access_token"] = os.environ["IG_TOKEN"]
    if method == "GET": url += "?" + urlencode(q)
    else: data = urlencode(q).encode()
    try: return json.load(urlopen(Request(url, data=data, headers=head, method=method), timeout=60))
    except HTTPError as e:
        try: m = json.loads(e.read())["error"]; m = f"{m.get('message')} (code {m.get('code')})"
        except Exception: m = "応答を読めません"
        raise IGError(f"{path.split('/')[-1]}: HTTP {e.code} {m}") from None
def state(): return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
def save(d, media, note=""):
    s = state(); s[d["id"]] = {"media_id": media, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pattern": d.get("pattern"), **({"note": note} if note else {})}
    STATE.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
def pick():
    done = state()
    for f in sorted(Path("queue").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("approved") is True and d["id"] not in done: return f
def post(path, url):
    d = json.loads(Path(path).read_text(encoding="utf-8")); cap = d["caption"]
    if d.get("approved") is not True: raise IGError("未承認の台本です")
    if d["id"] in state(): print("投稿済みなので何もしません"); return
    if len(cap) > 2200 or cap.count("#") > 30: raise IGError("投稿文が上限を超えています（2,200字・ハッシュタグ30個）")
    me = api("GET", "me", fields="user_id,username"); uid = me["user_id"]
    # 前回、投稿は成功したが記録に失敗した場合の二重投稿を防ぐ
    for m in api("GET", f"{uid}/media", fields="id,caption", limit=25).get("data", []):
        if (m.get("caption") or "").strip() == cap.strip():
            save(d, m["id"], "既存の投稿を検出"); print("同じ投稿文が既にあるため、投稿しません"); return
    c = api("POST", f"{uid}/media", media_type="REELS", video_url=url, caption=cap, share_to_feed="true")["id"]
    for _ in range(10):
        time.sleep(WAIT); s = api("GET", c, fields="status_code,status")
        if s["status_code"] == "FINISHED": break
        if s["status_code"] in ("ERROR", "EXPIRED"): raise IGError(f"動画の処理に失敗: {s.get('status')}")
    else: raise IGError("動画の処理が時間内に終わりませんでした")
    mid = api("POST", f"{uid}/media_publish", creation_id=c)["id"]   # 自動で再試行しない
    save(d, mid); print("投稿しました:", d["title"])
def main(a):
    if a[0] == "next":
        f = pick(); print(f or "")
    elif a[0] == "post": post(a[1], a[2])
    elif a[0] == "check": print("接続OK: @" + api("GET", "me", fields="user_id,username")["username"])
    elif a[0] == "refresh":
        r = api("GET", "refresh_access_token", versioned=False, grant_type="ig_refresh_token")
        Path(a[1]).write_text(r["access_token"]); print(f"あと{r['expires_in']//86400}日有効")
if __name__ == "__main__":
    try: main(sys.argv[1:])
    except IGError as e: sys.exit(f"エラー: {e}")
