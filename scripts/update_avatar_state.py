"""Swap the live avatar between its two states based on the current streak.

streak > 0  -> active  (thermal scan, brackets lock on, labelled detection)
streak == 0 -> idle    (cold monogram, brackets drift, "searching")
"""

import os
import re
import shutil
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AVATAR = os.path.join(ROOT, "assets", "avatar")


def current_streak(user):
    url = f"https://streak-stats.demolab.com?user={user}"
    req = urllib.request.Request(url, headers={"User-Agent": "profile-avatar-sync"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode("utf-8")
    except Exception as e:  # network hiccup: keep whatever is live
        print("streak fetch failed:", e)
        return None
    i = body.find("Current Streak big number")
    if i == -1:
        return None
    m = re.search(r">\s*([\d,]+)\s*<", body[i:i + 600])
    return int(m.group(1).replace(",", "")) if m else None


def main():
    user = os.environ.get("GITHUB_REPOSITORY_OWNER", "PritamTheCoder")
    streak = current_streak(user)
    if streak is None:
        print("streak unknown; leaving avatar unchanged")
        return
    state = "active" if streak > 0 else "idle"
    print(f"{user}: streak {streak} -> {state}")
    for theme in ("dark", "light"):
        src = os.path.join(AVATAR, f"{state}-{theme}.svg")
        dst = os.path.join(ROOT, "assets", f"avatar-{theme}.svg")
        with open(src, "rb") as a:
            new = a.read()
        old = open(dst, "rb").read() if os.path.exists(dst) else b""
        if new != old:
            shutil.copyfile(src, dst)
            print(f"updated {os.path.basename(dst)}")


if __name__ == "__main__":
    main()
