import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone

API_KEY = os.environ.get("FOOTBALL_DATA_API_KEY", "")
TEAM_ID = 86  # レアル・マドリード
JST = timezone(timedelta(hours=9))
OUTPUT_FILE = "realmadrid.ics"
MATCH_HOURS = 2

# 英語名 → 略称。表にないチームは英語名のまま出ます。
TEAM_NAMES = {
    "Real Madrid CF": "レアル",
    "FC Barcelona": "バルサ",
    "Club Atlético de Madrid": "アトレティコ",
    "Athletic Club": "ビルバオ",
    "Real Sociedad de Fútbol": "ソシエダ",
    "Villarreal CF": "ビジャレアル",
    "Real Betis Balompié": "ベティス",
    "Sevilla FC": "セビージャ",
    "Valencia CF": "バレンシア",
    "RC Celta de Vigo": "セルタ",
    "RCD Espanyol de Barcelona": "エスパニョール",
    "Getafe CF": "ヘタフェ",
    "CA Osasuna": "オサスナ",
    "Rayo Vallecano de Madrid": "ラージョ",
    "RCD Mallorca": "マジョルカ",
    "Girona FC": "ジローナ",
    "Deportivo Alavés": "アラベス",
    "Elche CF": "エルチェ",
    "Levante UD": "レバンテ",
    "Real Oviedo": "オビエド",
    "Manchester City FC": "マンC",
    "Manchester United FC": "マンU",
    "Liverpool FC": "リバプール",
    "Arsenal FC": "アーセナル",
    "Chelsea FC": "チェルシー",
    "Tottenham Hotspur FC": "トッテナム",
    "Newcastle United FC": "ニューカッスル",
    "FC Bayern München": "バイエルン",
    "Borussia Dortmund": "ドルトムント",
    "Bayer 04 Leverkusen": "レバークーゼン",
    "Paris Saint-Germain FC": "PSG",
    "AS Monaco FC": "モナコ",
    "Olympique de Marseille": "マルセイユ",
    "FC Internazionale Milano": "インテル",
    "AC Milan": "ミラン",
    "Juventus FC": "ユーベ",
    "SSC Napoli": "ナポリ",
    "Atalanta BC": "アタランタ",
    "SL Benfica": "ベンフィカ",
    "FC Porto": "ポルト",
    "Sporting Clube de Portugal": "スポルティング",
    "AFC Ajax": "アヤックス",
    "PSV": "PSV",
    "Club Brugge KV": "ブルージュ",
    "Galatasaray SK": "ガラタサライ",
}


def get_target_month():
    now = datetime.now(JST)
    return now.year, now.month


def get_season(year, month):
    # 8月から新シーズン。7月までは前年開始のシーズン
    if month >= 7:
        return year
    return year - 1


def fetch_matches(season):
    url = (
        "https://api.football-data.org/v4/teams/"
        + str(TEAM_ID)
        + "/matches?season="
        + str(season)
        + "&competitions=PD,CL"
    )
    req = urllib.request.Request(url, headers={"X-Auth-Token": API_KEY})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print("取得に失敗しました。HTTPエラー:", e.code)
        sys.exit(1)
    except Exception as e:
        print("取得に失敗しました:", e)
        sys.exit(1)


def short_name(name):
    return TEAM_NAMES.get(name, name)


def make_title(match):
    home = match["homeTeam"]
    away = match["awayTeam"]
    if home["id"] == TEAM_ID:
        opponent = away.get("name") or "未定"
    else:
        opponent = home.get("name") or "未定"
    opponent = short_name(opponent)
    code = match["competition"]["code"]
    if code == "CL":
        return "🆑" + opponent
    return "⚽️" + opponent


def escape_text(text):
    text = text.replace("\\", "\\\\")
    text = text.replace(";", "\\;")
    text = text.replace(",", "\\,")
    return text


def build_ics(matches, year, month):
    lines = []
    lines.append("BEGIN:VCALENDAR")
    lines.append("VERSION:2.0")
    lines.append("PRODID:-//realmadrid-calendar//JP")
    lines.append("CALSCALE:GREGORIAN")
    lines.append("X-WR-CALNAME:レアル・マドリード")
    lines.append("X-WR-TIMEZONE:Asia/Tokyo")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%
