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


def make_title(match):
    home = match["homeTeam"]
    away = match["awayTeam"]
    if home["id"] == TEAM_ID:
        opponent = away.get("name") or "未定"
    else:
        opponent = home.get("name") or "未定"
    code = match["competition"]["code"]
    if code == "CL":
        return "🆑" + opponent
    return opponent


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
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    count = 0
    for m in matches:
        if m.get("status") in ("CANCELLED", "POSTPONED"):
            continue
        start_utc = datetime.strptime(
            m["utcDate"], "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=timezone.utc)
        start_jst = start_utc.astimezone(JST)
        if start_jst.year != year or start_jst.month != month:
            continue
        end_utc = start_utc + timedelta(hours=MATCH_HOURS)
        title = make_title(m)
        lines.append("BEGIN:VEVENT")
        lines.append("UID:realmadrid-match-" + str(m["id"]) + "@realmadrid-calendar")
        lines.append("DTSTAMP:" + stamp)
        lines.append("DTSTART:" + start_utc.strftime("%Y%m%dT%H%M%SZ"))
        lines.append("DTEND:" + end_utc.strftime("%Y%m%dT%H%M%SZ"))
        lines.append("SUMMARY:" + escape_text(title))
        lines.append("END:VEVENT")
        count += 1
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n", count


def main():
    if not API_KEY:
        print("APIキーが設定されていません")
        sys.exit(1)
    year, month = get_target_month()
    season = get_season(year, month)
    data = fetch_matches(season)
    matches = data.get("matches")
    if matches is None:
        print("試合データが見つかりません")
        sys.exit(1)
    ics_text, count = build_ics(matches, year, month)
    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as f:
        f.write(ics_text)
    print(str(year) + "年" + str(month) + "月の試合数:", count)


main()
