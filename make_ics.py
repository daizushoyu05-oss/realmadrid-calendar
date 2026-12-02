import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone

from team_names import TEAM_NAMES

API_KEY = os.environ.get("FOOTBALL_DATA_API_KEY", "")
TEAM_ID = 86
JST = timezone(timedelta(hours=9))
OUTPUT_FILE = "realmadrid.ics"
MATCH_HOURS = 2


def get_season(year, month):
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
        name = away.get("name") or "未定"
    else:
        name = home.get("name") or "未定"
    name = TEAM_NAMES.get(name, name)
    if match["competition"]["code"] == "CL":
        return "🆑" + name
    return "⚽️" + name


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
    fmt = "%Y%m%dT%H%M%SZ"
    stamp = datetime.now(timezone.utc).strftime(fmt)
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
        lines.append("BEGIN:VEVENT")
        lines.append("UID:realmadrid-" + str(m["id"]) + "@realmadrid-calendar")
        lines.append("DTSTAMP:" + stamp)
        lines.append("DTSTART:" + start_utc.strftime(fmt))
        lines.append("DTEND:" + end_utc.strftime(fmt))
        lines.append("SUMMARY:" + escape_text(make_title(m)))
        lines.append("END:VEVENT")
        count += 1
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n", count


def main():
    if not API_KEY:
        print("APIキーが設定されていません")
        sys.exit(1)
    now = datetime.now(JST)
    season = get_season(now.year, now.month)
    data = fetch_matches(season)
    matches = data.get("matches")
    if matches is None:
        print("試合データが見つかりません")
        sys.exit(1)
    text, count = build_ics(matches, now.year, now.month)
    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(str(now.year) + "年" + str(now.month) + "月の試合数:", count)


main()
