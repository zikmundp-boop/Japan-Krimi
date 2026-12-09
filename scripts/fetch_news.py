#!/usr/bin/env python3
"""Stáhne RSS zprávy, vybere kriminální, přiřadí prefekturu a kategorii a zapíše docs/data/news.json.
Jen standardní knihovna. Spouštět z kořene repozitáře: python scripts/fetch_news.py"""
import json, re, sys, urllib.request, email.utils
from datetime import datetime, timedelta, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

OUT = Path(__file__).resolve().parent.parent / "docs" / "data" / "news.json"
KEEP_DAYS = 14
MAX_ITEMS = 3000
JST = timezone(timedelta(hours=9))

# Nefunkční feed se přeskočí a vypíše se do logu. Nový feed přidejte jako další řádek (s čárkou na konci).
FEEDS = [
    ("NHK 社会", "https://www.nhk.or.jp/rss/news/cat1.xml"),
    ("Yahoo! 国内", "https://news.yahoo.co.jp/rss/topics/domestic.xml"),
    ("Yahoo! 地域", "https://news.yahoo.co.jp/rss/categories/local.xml"),
    ("Yahoo!ニュース 地域", "https://news.yahoo.co.jp/rss/topics/local.xml"),
    ("朝日新聞 社会", "https://www.asahi.com/rss/asahi/national.rdf"),
    ("朝日新聞 速報", "https://www.asahi.com/rss/asahi/newsheadlines.rdf"),
    ("毎日新聞 速報", "https://mainichi.jp/rss/etc/mainichi-flash.rss"),
]

# ---------------------------------------------------------------- prefektury a města
PREFS = ["北海道","青森県","岩手県","宮城県","秋田県","山形県","福島県","茨城県","栃木県","群馬県","埼玉県","千葉県","東京都","神奈川県","新潟県","富山県","石川県","福井県","山梨県","長野県","岐阜県","静岡県","愛知県","三重県","滋賀県","京都府","大阪府","兵庫県","奈良県","和歌山県","鳥取県","島根県","岡山県","広島県","山口県","徳島県","香川県","愛媛県","高知県","福岡県","佐賀県","長崎県","熊本県","大分県","宮崎県","鹿児島県","沖縄県"]

CITY_TEXT = """
北海道: 札幌 函館 旭川 釧路 帯広 北見 苫小牧 小樽 室蘭 千歳市 江別 恵庭 石狩 登別 北広島 岩見沢 稚内 白石区 厚別区 豊平区 手稲区 すすきの
青森県: 青森市 八戸 弘前 むつ市 十和田 三沢 五所川原
岩手県: 盛岡 北上市 滝沢 一関 奥州市 花巻 宮古市 釜石 大船渡 遠野
宮城県: 仙台 石巻 大崎市 多賀城 名取市 塩竈 気仙沼 登米 白石市
秋田県: 秋田市 横手 大仙 能代 湯沢市 由利本荘
山形県: 山形市 鶴岡 酒田 米沢 天童 東根
福島県: 福島市 郡山 いわき 会津若松 白河 須賀川 喜多方 相馬 二本松 南相馬
茨城県: 水戸 つくば 日立市 ひたちなか 土浦 古河市 取手 常陸太田 筑西 鹿嶋 神栖
栃木県: 宇都宮 小山市 足利 栃木市 佐野市 那須 日光市 大田原
群馬県: 前橋 高崎 伊勢崎 太田市 桐生 館林 渋川 藤岡
埼玉県: さいたま 川越 川口市 所沢 越谷 草加 熊谷 春日部 上尾 狭山 深谷 久喜 入間 戸田市 蕨市 朝霞 新座 三郷 八潮 秩父
千葉県: 千葉市 船橋 柏市 松戸 市川市 市原 浦安 木更津 成田市 習志野 佐倉 八千代 野田市 流山 我孫子 君津 館山 銚子
東京都: 新宿 渋谷 池袋 世田谷 練馬 足立区 葛飾 江戸川区 杉並 豊島区 板橋 品川 目黒 大田区 港区 中野区 千代田区 台東区 墨田区 江東区 文京区 荒川区 秋葉原 歌舞伎町 六本木 銀座 浅草 八王子 立川 町田 調布 三鷹 武蔵野市 青梅 日野市 多摩市 西東京 小平市 東村山 国分寺 福生 昭島 狛江 東久留米 稲城 あきる野 羽村 清瀬 国立市 小金井
神奈川県: 横浜 川崎 相模原 藤沢 横須賀 平塚 茅ヶ崎 厚木 大和市 小田原 鎌倉 海老名 座間 秦野 伊勢原 逗子 三浦市 綾瀬
新潟県: 新潟市 長岡 上越市 三条市 新発田 柏崎 燕市
富山県: 富山市 高岡市 射水 魚津 氷見 滑川 黒部
石川県: 金沢 小松市 七尾 輪島 白山市 加賀市 能美
福井県: 福井市 敦賀 越前市 鯖江 坂井市 小浜
山梨県: 甲府 富士吉田 都留 笛吹 甲斐市 南アルプス市 山梨市
長野県: 長野市 松本市 上田市 飯田市 佐久市 諏訪 伊那市 塩尻 安曇野 軽井沢 中野市
岐阜県: 岐阜市 大垣 多治見 各務原 高山市 美濃加茂 可児 土岐
静岡県: 静岡市 浜松 沼津 富士市 富士宮 磐田 焼津 掛川 藤枝 三島市 島田市 伊東市 熱海 御殿場
愛知県: 名古屋 豊橋 岡崎市 一宮市 春日井 豊田市 安城 刈谷 小牧 豊川 瀬戸市 半田 西尾市 犬山 稲沢 江南市
三重県: 四日市 伊勢市 鈴鹿 松阪 桑名 亀山市 名張 伊賀市 志摩市
滋賀県: 大津市 草津市 彦根 長浜 近江八幡 守山市 栗東 甲賀市 東近江
京都府: 京都市 宇治市 亀岡 舞鶴 福知山 長岡京 向日市 木津川 八幡市 京田辺
大阪府: 大阪市 堺市 東大阪 豊中 吹田 高槻 枚方 茨木市 八尾 寝屋川 岸和田 和泉市 池田市 守口 門真 大東市 松原市 箕面 梅田 難波 心斎橋 天王寺 西成区 浪速区 淀川区 東淀川区
兵庫県: 神戸 姫路 西宮 尼崎 明石 加古川 宝塚 伊丹 三田市 川西市 芦屋 豊岡 赤穂 淡路 洲本 三宮
奈良県: 奈良市 橿原 生駒 大和郡山 天理 桜井市 香芝
和歌山県: 和歌山市 田辺市 橋本市 海南市 白浜 新宮市 御坊
鳥取県: 鳥取市 米子 倉吉 境港
島根県: 松江 出雲市 浜田 益田 大田市 安来 飯南町
岡山県: 岡山市 倉敷 津山 玉野 総社 笠岡
広島県: 広島市 福山 呉市 東広島 尾道 三原市 廿日市 庄原
山口県: 下関 宇部 山口市 周南 防府 岩国 萩市
徳島県: 徳島市 阿南市 鳴門 吉野川 板野 阿波市 小松島
香川県: 高松 丸亀 坂出 観音寺 三豊 善通寺 さぬき市
愛媛県: 松山 今治 新居浜 西条市 宇和島 大洲 四国中央
高知県: 高知市 南国市 四万十 須崎 土佐市
福岡県: 福岡市 北九州 久留米 飯塚 大牟田 春日市 筑紫野 糸島 古賀市 宗像 行橋 太宰府 博多 天神 中洲
佐賀県: 佐賀市 唐津 鳥栖 伊万里 武雄 多久 小城 基山
長崎県: 長崎市 佐世保 諫早 大村市 島原 南島原 五島 対馬 平戸
熊本県: 熊本市 八代市 天草 玉名 菊池市 合志 荒尾
大分県: 大分市 別府 中津市 日田 佐伯 臼杵
宮崎県: 宮崎市 都城 延岡 日南市 日向市 小林市
鹿児島県: 鹿児島市 霧島 鹿屋 薩摩川内 姶良 指宿 奄美
沖縄県: 那覇 沖縄市 浦添 宜野湾 名護 糸満 石垣市 宮古島 うるま市 豊見城
"""

# hledané výrazy -> prefektura (delší se hledají první a zamaskují, takže 東京都 nespadne pod 京都)
NEEDLES = {p: p for p in PREFS}
for p in PREFS:
    if p != "北海道":
        NEEDLES[p[:-1]] = p                      # 東京, 京都, 神奈川 ...
NEEDLES.update({"警視庁": "東京都", "道警": "北海道"})
for line in CITY_TEXT.strip().splitlines():
    pref, names = line.split(":")
    for n in names.split():
        NEEDLES.setdefault(n, pref.strip())
ORDERED = sorted(NEEDLES, key=len, reverse=True)

BAD_AFTER = ("電力", "ガス", "証券", "銀行", "新聞", "放送")           # 東京電力, 北海道新聞 ...
SURNAME = re.compile(r"^[一-龥]{0,3}(?:容疑者|被告|さん|氏)")             # 山口修容疑者 = jméno, ne prefektura
OUTLET = re.compile(r"[(（](?:[^()（）]|[(（][^()（）]*[)）]){1,40}[)）]\s*$")   # (福島中央テレビ) na konci titulku
IMPERSONATE = re.compile(r"[^、。\s]{1,4}(?:県警|府警|道警|警視庁)[^、。\s]{0,6}?(?:を名乗る|をかたる|を騙る|になりすま|を装)")
RESIDENCE = re.compile(r"[^、。\s「」（）()でがをはとも]{1,20}?(?:に住む|に住んで|在住|出身)")

def detect(text):
    """Vrátí prefekturu, která se v textu objeví jako první, nebo None."""
    if not text:
        return None
    hits = []
    t = text
    for n in ORDERED:
        start = 0
        while True:
            i = t.find(n, start)
            if i == -1:
                break
            end = i + len(n)
            after = t[end:end + 8]
            if not after.startswith(BAD_AFTER) and not SURNAME.match(after):
                hits.append((i, NEEDLES[n]))
            t = t[:i] + "\0" * len(n) + t[end:]
            start = end
    return min(hits)[1] if hits else None

def find_pref(title, desc):
    t1 = IMPERSONATE.sub("", OUTLET.sub("", title))
    d1 = IMPERSONATE.sub("", desc)
    t2, d2 = RESIDENCE.sub("", t1), RESIDENCE.sub("", d1)
    # nejdřív místo činu (bez bydliště pachatele), až nakonec bydliště jako záloha
    return detect(t2) or detect(d2) or detect(t1) or detect(d1)

# ---------------------------------------------------------------- filtr a kategorie
GATE = re.compile(r"逮捕|容疑|送検|起訴|指名手配|殺人|殺害|殺され|刺され|刺した|刺殺|強盗|放火|詐欺|窃盗|万引|盗ん|盗難|空き巣|傷害|暴行|ひき逃げ|不同意|わいせつ|盗撮|痴漢|死体|薬物|覚醒剤|覚せい剤|大麻|麻薬|ひったくり|恐喝|脅迫|誘拐|発砲|立てこもり|拉致")
NOISE = re.compile(r"不正アクセス|情報漏えい|情報流出|漏洩|個人情報|サイバー|ランサム|啓発|訓練|イベント|キャンペーン|講座|サミット|会議|シンポジウム|研修|取締情報|発足|ホームドア")
CATS = [
    ("murder",  r"殺人|殺害|刺殺|絞殺|殺され|死体遺棄|遺体を[^。、 　]{0,12}遺棄|傷害致死|撲殺"),
    ("robbery", r"強盗|強奪|ひったくり"),
    ("arson",   r"放火"),
    ("drugs",   r"覚醒剤|覚せい剤|大麻|麻薬|薬物|MDMA|コカイン"),
    ("fraud",   r"詐欺|架空請求|闇バイト|振り込め|オレオレ"),
    ("theft",   r"窃盗|万引|盗難|盗んだ|盗んで|空き巣|車上狙い|盗み"),
    ("assault", r"傷害|暴行|刺され|刺した|殴|切りつけ|不同意|性的暴行"),
    ("traffic", r"ひき逃げ|飲酒運転|酒気帯び|酒酔い|あおり運転|危険運転|無免許|過失運転|道交法|はねられ|死亡事故"),
]
CATS = [(c, re.compile(r)) for c, r in CATS]

def categorize(title, desc):
    for text in (title, title + " " + desc):
        for c, rx in CATS:
            if rx.search(text):
                return c
    return "other"

def classify(title, desc):
    """Vrátí (kategorie, prefektura), nebo None, když to není kriminálka."""
    if NOISE.search(title) or not GATE.search(title + " " + desc):
        return None
    return categorize(title, desc), find_pref(title, desc)

def title_key(title):
    return re.sub(r"[\s　「」『』、。・!！?？]", "", OUTLET.sub("", title))[:30]

# ---------------------------------------------------------------- RSS
def tag(el):
    return el.tag.rsplit("}", 1)[-1]

def parse_time(s):
    if not s:
        return None
    try:
        d = email.utils.parsedate_to_datetime(s)
    except Exception:
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=JST)
    return d.astimezone(timezone.utc)

def parse_feed(data):
    root = ET.fromstring(data)
    for el in root.iter():
        if tag(el) not in ("item", "entry"):
            continue
        d = {}
        for c in el:
            t = tag(c)
            if t == "link" and not (c.text or "").strip():
                d["link"] = c.get("href", "")
            else:
                d.setdefault(t, (c.text or "").strip())
        title = d.get("title", "")
        desc = re.sub(r"<[^>]+>", "", d.get("description", "") or d.get("summary", ""))[:200]
        link = d.get("link") or d.get("guid", "")
        t = parse_time(d.get("pubDate") or d.get("date") or d.get("published") or d.get("updated"))
        if title and link:
            yield title, link, desc, (t or datetime.now(timezone.utc)).isoformat()

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (japan-crime-news-map)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()

# ---------------------------------------------------------------- main
def main():
    items, seen = {}, set()

    def add(title, link, desc, source, time_iso):
        k = title_key(title)
        if link in items or k in seen:
            return False
        res = classify(title, desc)
        if not res:
            return False
        items[link] = {"title": title, "link": link, "summary": desc, "source": source,
                       "time": time_iso, "category": res[0], "prefecture": res[1]}
        seen.add(k)
        return True

    # staré zprávy se znovu vyhodnotí novými pravidly
    if OUT.exists():
        try:
            for i in json.loads(OUT.read_text("utf-8")).get("items", []):
                add(i["title"], i["link"], i.get("summary", ""), i.get("source", ""), i["time"])
        except Exception as e:
            print("old news.json unreadable:", e)

    new = 0
    for source, url in FEEDS:
        try:
            seen_n = kept = 0
            for title, link, desc, t in parse_feed(fetch(url)):
                seen_n += 1
                if add(title, link, desc, source, t):
                    kept += 1
            new += kept
            print(f"{source}: read {seen_n}, new crime items {kept}")
        except Exception as e:
            print(f"{source}: FAILED ({e})", file=sys.stderr)

    cutoff = datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)
    out = sorted((i for i in items.values() if datetime.fromisoformat(i["time"]) >= cutoff),
                 key=lambda i: i["time"], reverse=True)[:MAX_ITEMS]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"updated": datetime.now(timezone.utc).isoformat(), "items": out},
                              ensure_ascii=False), "utf-8")
    print(f"{new} new, {len(out)} total")

if __name__ == "__main__":
    main()
