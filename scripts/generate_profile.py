import json
import os
import subprocess
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_ACTOR", "ranveeramilkanthwar-cyber")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DOCS = ROOT / "docs"
README_PATH = ROOT / "README.md"
ASSETS.mkdir(parents=True, exist_ok=True)
DOCS.mkdir(parents=True, exist_ok=True)


def github_graphql(query: str, variables: dict) -> dict:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "profile-updater",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    out = subprocess.check_output(
        ["gh", "api", "graphql", "-f", f"query={query}", "-F", f"login={variables['login']}"],
        text=True,
        encoding="utf-8",
    )
    return json.loads(out)


def fetch_live_github_data(login: str) -> tuple[dict, list[dict], int]:
    query = """
    query($login: String!) {
      user(login: $login) {
        repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, orderBy: {field: CREATED_AT, direction: DESC}) {
          totalCount
          nodes {
            name
            description
            url
            homepageUrl
            createdAt
            pushedAt
            isFork
            primaryLanguage { name }
          }
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
                color
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    res = github_graphql(query, {"login": login})["data"]["user"]
    cal = res["contributionsCollection"]["contributionCalendar"]
    repos = res["repositories"]["nodes"]
    total_repos = res["repositories"]["totalCount"]
    return cal, repos, total_repos


def compute_stats(cal: dict, repos: list[dict], total_repos: int) -> dict:
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    best = max(days, key=lambda d: d["contributionCount"])
    longest = cur = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0
    rev = list(reversed(days))
    if rev and rev[0]["contributionCount"] == 0:
        rev = rev[1:]
    curr_streak = 0
    for d in rev:
        if d["contributionCount"] > 0:
            curr_streak += 1
        else:
            break

    lang_map: dict[str, int] = {}
    for r in repos:
        if r.get("primaryLanguage") and r["primaryLanguage"].get("name"):
            lang = r["primaryLanguage"]["name"]
            lang_map[lang] = lang_map.get(lang, 0) + 1
    lang_counts = sorted(lang_map.items(), key=lambda x: x[1], reverse=True)

    non_profile_repos = [r for r in repos if r["name"].lower() != USERNAME.lower() and not r.get("isFork")]
    newest = non_profile_repos[0] if non_profile_repos else {"name": USERNAME, "createdAt": ""}

    return {
        "total": cal["totalContributions"],
        "active_days": sum(1 for d in days if d["contributionCount"] > 0),
        "longest_streak": longest,
        "current_streak": curr_streak,
        "best_day": best,
        "repo_count": total_repos,
        "lang_counts": lang_counts,
        "newest_repo": newest,
        "non_profile_repos": non_profile_repos,
    }


def write_hero_svg(stats: dict) -> None:
    repo_count = stats["repo_count"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 275" width="100%" height="275" fill="none">
  <defs>
    <linearGradient id="lightMesh" x1="0" y1="0" x2="1200" y2="275" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#eef4ff"/>
      <stop offset="50%" stop-color="#fdf2f8"/>
      <stop offset="100%" stop-color="#ecfdf5"/>
    </linearGradient>
    <linearGradient id="glassCard" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="#f8faff" stop-opacity="0.72"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#4f46e5"/>
      <stop offset="50%" stop-color="#ec4899"/>
      <stop offset="100%" stop-color="#06b6d4"/>
    </linearGradient>
    <linearGradient id="clayPill1" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#e0f2fe"/>
      <stop offset="100%" stop-color="#bae6fd"/>
    </linearGradient>
    <linearGradient id="clayPill2" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#f3e8ff"/>
      <stop offset="100%" stop-color="#e9d5ff"/>
    </linearGradient>
    <linearGradient id="clayPill3" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#ffe4e6"/>
      <stop offset="100%" stop-color="#fecdd3"/>
    </linearGradient>
    <linearGradient id="clayPill4" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#d1fae5"/>
      <stop offset="100%" stop-color="#a7f3d0"/>
    </linearGradient>
    <filter id="clayShadow" x="-10%" y="-15%" width="120%" height="140%">
      <feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#6366f1" flood-opacity="0.14"/>
      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#ffffff" flood-opacity="0.9"/>
    </filter>
    <filter id="softBlob" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="24"/>
    </filter>
  </defs>

  <!-- Pastel Mesh Backdrop -->
  <rect width="1200" height="275" rx="28" fill="url(#lightMesh)"/>

  <!-- Dreamy Floating Clay Orbs -->
  <circle cx="150" cy="70" r="95" fill="#93c5fd" fill-opacity="0.45" filter="url(#softBlob)">
    <animate attributeName="cy" values="70;95;70" dur="8s" repeatCount="indefinite"/>
  </circle>
  <circle cx="620" cy="40" r="85" fill="#fbcfe8" fill-opacity="0.50" filter="url(#softBlob)">
    <animate attributeName="cx" values="620;655;620" dur="10s" repeatCount="indefinite"/>
  </circle>
  <circle cx="1040" cy="195" r="100" fill="#6ee7b7" fill-opacity="0.45" filter="url(#softBlob)">
    <animate attributeName="cy" values="195;165;195" dur="9s" repeatCount="indefinite"/>
  </circle>

  <!-- Frosted Glass + Clay Center Panel -->
  <g filter="url(#clayShadow)">
    <rect x="28" y="22" width="1144" height="231" rx="24" fill="url(#glassCard)" stroke="#ffffff" stroke-width="2.5"/>
  </g>
  <rect x="30" y="24" width="1140" height="227" rx="22" stroke="#c7d2fe" stroke-opacity="0.45" stroke-width="1"/>

  <!-- Top Frosted Status Badge -->
  <g transform="translate(445, 42)">
    <rect width="310" height="30" rx="15" fill="#ffffff" fill-opacity="0.88" stroke="#c7d2fe" stroke-width="1.2"/>
    <circle cx="20" cy="15" r="5" fill="#10b981">
      <animate attributeName="opacity" values="1;0.35;1" dur="1.8s" repeatCount="indefinite"/>
    </circle>
    <text x="163" y="19.5" fill="#4338ca" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="800" text-anchor="middle" letter-spacing="0.9">CREATIVE DEV · AI · 3D · IOT</text>
  </g>

  <!-- Main Heading -->
  <text x="600" y="128" fill="url(#titleGrad)" font-family="Segoe UI, system-ui, sans-serif" font-size="54" font-weight="900" text-anchor="middle" letter-spacing="-1">
    Hey, I'm Ranveer ✨
  </text>

  <!-- Subtitle -->
  <text x="600" y="164" fill="#334155" font-family="Segoe UI, system-ui, sans-serif" font-size="17" font-weight="600" text-anchor="middle">
    Crafting lovable AI tools, WebGL 3D games, and real Arduino IoT hardware from zero to launch.
  </text>

  <!-- Claymorphism Feature Chips -->
  <g transform="translate(260, 186)" font-family="Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="800">
    <rect x="0" y="0" width="155" height="36" rx="18" fill="url(#clayPill1)" stroke="#ffffff" stroke-width="2"/>
    <text x="77" y="22.5" fill="#0369a1" text-anchor="middle">🚀 {repo_count} Public Repos</text>

    <rect x="173" y="0" width="175" height="36" rx="18" fill="url(#clayPill2)" stroke="#ffffff" stroke-width="2"/>
    <text x="260" y="22.5" fill="#6d28d9" text-anchor="middle">🤖 AI &amp; Vision Apps</text>

    <rect x="366" y="0" width="150" height="36" rx="18" fill="url(#clayPill3)" stroke="#ffffff" stroke-width="2"/>
    <text x="441" y="22.5" fill="#be123c" text-anchor="middle">🕹️ 3D &amp; Arcade</text>

    <rect x="534" y="0" width="146" height="36" rx="18" fill="url(#clayPill4)" stroke="#ffffff" stroke-width="2"/>
    <text x="607" y="22.5" fill="#047857" text-anchor="middle">⚡ Arduino &amp; IIoT</text>
  </g>
</svg>
"""
    (ASSETS / "hero-banner.svg").write_text(svg, encoding="utf-8")


def write_stats_svg(stats: dict) -> None:
    total = stats["total"]
    cur = stats["current_streak"]
    longest = stats["longest_streak"]
    best_cnt = stats["best_day"]["contributionCount"]
    best_date = stats["best_day"]["date"]
    active = stats["active_days"]
    repo_count = stats["repo_count"]
    lang_counts = stats["lang_counts"]
    newest = stats["newest_repo"]
    newest_name = newest["name"]
    newest_date = newest["createdAt"][:10]
    newest_label = f"{newest_name[:22]} ({newest_date})"

    lang_palette = {
        "JavaScript": "#f59e0b",
        "HTML": "#f43f5e",
        "Python": "#06b6d4",
        "TypeScript": "#3b82f6",
        "CSS": "#8b5cf6",
        "C++": "#ec4899",
        "Kotlin": "#10b981",
    }
    top_langs = lang_counts[:6]
    total_lang = sum(c for _, c in top_langs) or 1
    bar_segments = []
    legend_items = []
    x_cursor = 0
    bar_w = 240
    for idx, (name, cnt) in enumerate(top_langs):
        w = max(8, round(bar_w * (cnt / total_lang)))
        if idx == len(top_langs) - 1:
            w = max(8, bar_w - x_cursor)
        col = lang_palette.get(name, "#64748b")
        bar_segments.append(f'<rect x="{x_cursor}" y="0" width="{w}" height="11" fill="{col}"/>')
        x_cursor += w
        lx = (idx % 2) * 125
        ly = (idx // 2) * 20
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly + 6}" r="4.5" fill="{col}"/>'
            f'<text x="{lx + 15}" y="{ly + 10}" fill="#334155" font-size="11.5" font-weight="700">{name} ({cnt})</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 205" width="100%" height="205" fill="none">
  <defs>
    <linearGradient id="c1" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#f0f9ff"/><stop offset="100%" stop-color="#e0f2fe"/></linearGradient>
    <linearGradient id="c2" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#fff1f2"/><stop offset="100%" stop-color="#ffe4e6"/></linearGradient>
    <linearGradient id="c3" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#f5f3ff"/><stop offset="100%" stop-color="#ede9fe"/></linearGradient>
    <linearGradient id="c4" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#ecfdf5"/><stop offset="100%" stop-color="#d1fae5"/></linearGradient>
    <linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#ec4899"/><stop offset="100%" stop-color="#6366f1"/></linearGradient>
    <filter id="cardClay" x="-8%" y="-10%" width="116%" height="130%">
      <feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#64748b" flood-opacity="0.14"/>
    </filter>
    <clipPath id="barClip"><rect x="0" y="0" width="240" height="11" rx="5.5"/></clipPath>
  </defs>

  <!-- Card 1 -->
  <g transform="translate(8, 8)" filter="url(#cardClay)">
    <rect width="280" height="184" rx="22" fill="url(#c1)" stroke="#ffffff" stroke-width="2.5"/>
    <text x="22" y="34" fill="#0284c7" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="800" letter-spacing="0.9">TOTAL CONTRIBUTIONS</text>
    <text x="22" y="92" fill="#0f172a" font-family="Segoe UI, system-ui, sans-serif" font-size="46" font-weight="900">{total}</text>
    <text x="22" y="122" fill="#475569" font-family="Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">{active} active days · Peak: {best_cnt} on {best_date}</text>
    <rect x="20" y="140" width="240" height="26" rx="13" fill="#ffffff" fill-opacity="0.82" stroke="#bae6fd"/>
    <text x="140" y="157" fill="#0369a1" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="800" text-anchor="middle">✨ Auto-Synced Contributions</text>
  </g>

  <!-- Card 2 -->
  <g transform="translate(309, 8)" filter="url(#cardClay)">
    <rect width="280" height="184" rx="22" fill="url(#c2)" stroke="#ffffff" stroke-width="2.5"/>
    <text x="22" y="34" fill="#e11d48" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="800" letter-spacing="0.9">DAILY STREAK TELEMETRY</text>
    <circle cx="72" cy="94" r="34" fill="#ffffff" fill-opacity="0.7" stroke="#fecdd3" stroke-width="6"/>
    <circle cx="72" cy="94" r="34" stroke="url(#ringGrad)" stroke-width="6" stroke-dasharray="165 215" stroke-linecap="round">
      <animateTransform attributeName="transform" type="rotate" from="0 72 94" to="360 72 94" dur="8s" repeatCount="indefinite"/>
    </circle>
    <text x="72" y="101" fill="#0f172a" font-family="Segoe UI, system-ui, sans-serif" font-size="22" font-weight="900" text-anchor="middle">{cur}d</text>
    <text x="126" y="84" fill="#0f172a" font-family="Segoe UI, system-ui, sans-serif" font-size="13" font-weight="800">Current: {cur} day{"s" if cur != 1 else ""}</text>
    <text x="126" y="106" fill="#be123c" font-family="Segoe UI, system-ui, sans-serif" font-size="13" font-weight="800">Longest: {longest} days</text>
    <text x="22" y="158" fill="#475569" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="600">Latest: {newest_label}</text>
  </g>

  <!-- Card 3 -->
  <g transform="translate(610, 8)" filter="url(#cardClay)">
    <rect width="280" height="184" rx="22" fill="url(#c3)" stroke="#ffffff" stroke-width="2.5"/>
    <text x="22" y="34" fill="#7c3aed" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="800" letter-spacing="0.9">SHIPPED PROJECTS</text>
    <text x="22" y="92" fill="#0f172a" font-family="Segoe UI, system-ui, sans-serif" font-size="46" font-weight="900">{repo_count}</text>
    <text x="98" y="85" fill="#7c3aed" font-family="Segoe UI, system-ui, sans-serif" font-size="14.5" font-weight="900">PUBLIC REPOS</text>
    <text x="22" y="122" fill="#475569" font-family="Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">AI · 3D Games · Web · Hardware</text>
    <rect x="20" y="140" width="240" height="26" rx="13" fill="#ffffff" fill-opacity="0.82" stroke="#ddd6fe"/>
    <text x="140" y="157" fill="#6d28d9" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="800" text-anchor="middle">🚀 Newest Repo Shown First</text>
  </g>

  <!-- Card 4 -->
  <g transform="translate(911, 8)" filter="url(#cardClay)" font-family="Segoe UI, system-ui, sans-serif">
    <rect width="280" height="184" rx="22" fill="url(#c4)" stroke="#ffffff" stroke-width="2.5"/>
    <text x="22" y="34" fill="#059669" font-size="11.5" font-weight="800" letter-spacing="0.9">TOP LANGUAGES</text>
    <g transform="translate(20, 52)" clip-path="url(#barClip)">
      {''.join(bar_segments)}
    </g>
    <g transform="translate(20, 84)">
      {''.join(legend_items)}
    </g>
    <text x="22" y="160" fill="#475569" font-size="11.5" font-weight="600">Across {repo_count} public repositories</text>
  </g>
</svg>
"""
    (ASSETS / "stats-streak-card.svg").write_text(svg, encoding="utf-8")


def write_brick_breaker_svg(cal: dict) -> None:
    weeks = cal["weeks"][-53:]
    w_count = len(weeks)
    cell_w = 18
    cell_h = 16
    gap_x = 3
    gap_y = 3
    grid_w = w_count * (cell_w + gap_x) - gap_x
    grid_x = (1200 - grid_w) // 2
    grid_y = 78

    # Soft cheerful clay pastel brick colors
    level_colors = {
        "NONE": "#e8eefc",
        "FIRST_QUARTILE": "#38bdf8",
        "SECOND_QUARTILE": "#34d399",
        "THIRD_QUARTILE": "#a78bfa",
        "FOURTH_QUARTILE": "#fb7185",
    }

    bricks = []
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week["contributionDays"]):
            if di >= 7:
                continue
            bx = grid_x + wi * (cell_w + gap_x)
            by = grid_y + di * (cell_h + gap_y)
            lvl = day["contributionLevel"]
            cnt = day["contributionCount"]
            bricks.append({
                "x": bx, "y": by, "w": cell_w, "h": cell_h,
                "color": level_colors.get(lvl, "#38bdf8"),
                "active": cnt > 0, "hit_t": None,
            })

    dur = 18.0
    dt = 0.05
    steps = int(dur / dt)
    min_x, max_x = 46.0, 1154.0
    min_y, paddle_y = 70.0, 326.0
    ball_r = 7.5
    paddle_w = 136.0

    bx, by = 520.0, paddle_y - ball_r - 2
    vx, vy = 320.0, -255.0

    ball_xs, ball_ys, pad_xs, key_ts = [], [], [], []
    for s in range(steps + 1):
        t = round(s * dt, 3)
        key_ts.append(f"{t / dur:.4f}")
        ball_xs.append(f"{bx:.1f}")
        ball_ys.append(f"{by:.1f}")
        px = max(min_x, min(max_x - paddle_w, bx - paddle_w / 2.0))
        pad_xs.append(f"{px:.1f}")
        if s == steps:
            break

        sub = 5
        sdt = dt / sub
        for _ in range(sub):
            bx += vx * sdt
            by += vy * sdt
            if bx - ball_r <= min_x:
                bx = min_x + ball_r
                vx = abs(vx)
            elif bx + ball_r >= max_x:
                bx = max_x - ball_r
                vx = -abs(vx)
            if by - ball_r <= min_y:
                by = min_y + ball_r
                vy = abs(vy)
            elif by + ball_r >= paddle_y and vy > 0:
                by = paddle_y - ball_r
                vy = -abs(vy)
                vx += ((s % 5) - 2) * 14.0
                vx = max(-420.0, min(420.0, vx))

            for b in bricks:
                if not b["active"] or b["hit_t"] is not None:
                    continue
                if (b["x"] - ball_r <= bx <= b["x"] + b["w"] + ball_r) and (
                    b["y"] - ball_r <= by <= b["y"] + b["h"] + ball_r
                ):
                    b["hit_t"] = t
                    dx_l = abs(bx - b["x"])
                    dx_r = abs((b["x"] + b["w"]) - bx)
                    dy_t = abs(by - b["y"])
                    dy_b = abs((b["y"] + b["h"]) - by)
                    if min(dx_l, dx_r) < min(dy_t, dy_b):
                        vx = -vx
                    else:
                        vy = -vy
                    break

    key_times_str = ";".join(key_ts)
    ball_x_str = ";".join(ball_xs)
    ball_y_str = ";".join(ball_ys)
    pad_x_str = ";".join(pad_xs)

    brick_svg = []
    for b in bricks:
        if not b["active"]:
            brick_svg.append(
                f'<rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" rx="4" '
                f'fill="#eef3ff" stroke="#dbe5fb" stroke-width="0.8"/>'
            )
        elif b["hit_t"] is None:
            brick_svg.append(
                f'<rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" rx="4" '
                f'fill="{b["color"]}" stroke="#ffffff" stroke-opacity="0.85" stroke-width="1"/>'
            )
        else:
            ht = max(0.02, min(0.95, b["hit_t"] / dur))
            t_flash = min(0.97, ht + 0.015)
            brick_svg.append(
                f'<rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" rx="4" '
                f'fill="{b["color"]}" stroke="#ffffff" stroke-opacity="0.85" stroke-width="1">'
                f'<animate attributeName="opacity" values="0.98;0.98;1;0.18;0.18;0.98" '
                f'keyTimes="0;{ht:.4f};{t_flash:.4f};{min(0.985, t_flash+0.01):.4f};0.99;1" '
                f'dur="{dur:.0f}s" repeatCount="indefinite"/>'
                f'</rect>'
            )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 375" width="100%" height="375" fill="none">
  <defs>
    <linearGradient id="arenaShell" x1="0" y1="0" x2="1200" y2="375" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#f0f5ff"/>
      <stop offset="50%" stop-color="#fdf4ff"/>
      <stop offset="100%" stop-color="#ecfdf5"/>
    </linearGradient>
    <linearGradient id="paddleClay" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#8b5cf6"/>
      <stop offset="100%" stop-color="#fb7185"/>
    </linearGradient>
    <linearGradient id="btnClay" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#fb7185"/>
      <stop offset="100%" stop-color="#6366f1"/>
    </linearGradient>
    <filter id="softClay" x="-10%" y="-10%" width="120%" height="130%">
      <feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#6366f1" flood-opacity="0.16"/>
    </filter>
    <filter id="btnShadow" x="-20%" y="-20%" width="140%" height="160%">
      <feDropShadow dx="0" dy="5" stdDeviation="6" flood-color="#ec4899" flood-opacity="0.32"/>
    </filter>
  </defs>

  <!-- Outer Claymorphic Card -->
  <rect width="1200" height="375" rx="26" fill="url(#arenaShell)" stroke="#ffffff" stroke-width="2.5"/>

  <!-- Header -->
  <text x="34" y="38" fill="#0f172a" font-family="Segoe UI, system-ui, sans-serif" font-size="18" font-weight="900">
    🧱 Daily Streak Brick Breaker · {cal["totalContributions"]} Commit Bricks
  </text>
  <text x="34" y="57" fill="#475569" font-family="Segoe UI, system-ui, sans-serif" font-size="12" font-weight="600">
    Auto-synced from Ranveer's 53-week GitHub contribution graph · Clay slider &amp; ball live demo
  </text>

  <!-- TOP-RIGHT CORNER CLAY PLAY BUTTON -->
  <g transform="translate(946, 16)" filter="url(#btnShadow)">
    <rect width="224" height="40" rx="20" fill="url(#btnClay)" stroke="#ffffff" stroke-width="2"/>
    <circle cx="24" cy="20" r="10" fill="#ffffff" fill-opacity="0.28"/>
    <polygon points="21,15 21,25 29,20" fill="#ffffff"/>
    <text x="128" y="24.5" fill="#ffffff" font-family="Segoe UI, system-ui, sans-serif" font-size="13" font-weight="900" text-anchor="middle" letter-spacing="0.5">
      PLAY GAME (CLICK)
    </text>
    <animate attributeName="opacity" values="1;0.88;1" dur="2s" repeatCount="indefinite"/>
  </g>

  <!-- Frosted Glass Arena -->
  <g filter="url(#softClay)">
    <rect x="32" y="68" width="1136" height="280" rx="18" fill="#ffffff" fill-opacity="0.78" stroke="#ffffff" stroke-width="2"/>
  </g>

  <!-- Bricks -->
  <g>{''.join(brick_svg)}</g>

  <!-- Clay Slider / Paddle -->
  <rect y="326" width="136" height="13" rx="6.5" fill="url(#paddleClay)" stroke="#ffffff" stroke-width="1.5" filter="url(#btnShadow)">
    <animate attributeName="x" values="{pad_x_str}" keyTimes="{key_times_str}" dur="{dur:.0f}s" repeatCount="indefinite"/>
  </rect>

  <!-- Glossy Ball -->
  <circle r="8.5" fill="#6366f1" stroke="#ffffff" stroke-width="2.5">
    <animate attributeName="cx" values="{ball_x_str}" keyTimes="{key_times_str}" dur="{dur:.0f}s" repeatCount="indefinite"/>
    <animate attributeName="cy" values="{ball_y_str}" keyTimes="{key_times_str}" dur="{dur:.0f}s" repeatCount="indefinite"/>
  </circle>

  <!-- Bottom Legend -->
  <g transform="translate(38, 356)" font-family="Segoe UI, system-ui, sans-serif" font-size="11" font-weight="600" fill="#475569">
    <text x="0" y="9">Less</text>
    <rect x="32" y="0" width="12" height="10" rx="3" fill="#eef3ff" stroke="#cbd5e1"/>
    <rect x="48" y="0" width="12" height="10" rx="3" fill="#38bdf8"/>
    <rect x="64" y="0" width="12" height="10" rx="3" fill="#34d399"/>
    <rect x="80" y="0" width="12" height="10" rx="3" fill="#a78bfa"/>
    <rect x="96" y="0" width="12" height="10" rx="3" fill="#fb7185"/>
    <text x="115" y="9">More commits</text>
    <text x="1124" y="9" text-anchor="end" fill="#4f46e5" font-weight="800">Click top-right corner or anywhere on graph to play interactively ↗</text>
  </g>
</svg>
"""
    (ASSETS / "contribution-brick-breaker.svg").write_text(svg, encoding="utf-8")


def write_footer_svg() -> None:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 110" width="100%" height="110" fill="none">
  <defs>
    <linearGradient id="fBg" x1="0" y1="0" x2="1200" y2="110" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#eef4ff"/>
      <stop offset="50%" stop-color="#fdf2f8"/>
      <stop offset="100%" stop-color="#ecfdf5"/>
    </linearGradient>
    <linearGradient id="fGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#a855f7"/>
      <stop offset="100%" stop-color="#fb7185"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="110" rx="22" fill="url(#fBg)" stroke="#ffffff" stroke-width="2"/>
  <path d="M0,44 C260,12 460,78 720,38 C930,6 1080,58 1200,32 L1200,110 L0,110 Z" fill="url(#fGrad)" fill-opacity="0.18">
    <animate attributeName="d" dur="8s" repeatCount="indefinite"
      values="M0,44 C260,12 460,78 720,38 C930,6 1080,58 1200,32 L1200,110 L0,110 Z;
              M0,34 C280,74 480,14 700,46 C940,78 1060,16 1200,42 L1200,110 L0,110 Z;
              M0,44 C260,12 460,78 720,38 C930,6 1080,58 1200,32 L1200,110 L0,110 Z"/>
  </path>
  <text x="600" y="68" fill="#334155" font-family="Segoe UI, system-ui, sans-serif" font-size="14" font-weight="800" text-anchor="middle">
    Crafted with ✨ glass, clay, curiosity, and auto-synced commits · Thanks for visiting!
  </text>
</svg>
"""
    (ASSETS / "footer-wave.svg").write_text(svg, encoding="utf-8")


def build_newest_repos_table(stats: dict) -> str:
    medals = ["🥇", "🥈", "🥉"]
    rows = []
    for idx, r in enumerate(stats["non_profile_repos"][:12]):
        rank = medals[idx] if idx < 3 else f"`{idx + 1}`"
        name = r["name"]
        url = r["url"]
        lang = r["primaryLanguage"]["name"] if r.get("primaryLanguage") else "Code"
        desc = (r.get("description") or "Built & shipped on GitHub").replace("|", "-").strip()
        if len(desc) > 95:
            desc = desc[:92].rstrip() + "..."
        created = r["createdAt"][:10]
        live = f" · [Live]({r['homepageUrl']})" if r.get("homepageUrl") else ""
        badge = " ✨" if idx == 0 else ""
        prefix = "**NEWEST!** " if idx == 0 else ""
        rows.append(f"| {rank} | **[`{name}`]({url})**{badge}{live} | `{lang}` | {prefix}{desc} | `{created}` |")

    return (
        "<!-- NEWEST-REPOS:START -->\n"
        "<div align=\"center\">\n\n"
        "| # | Repository | Stack | Highlights | Launched |\n"
        "| :-: | :--- | :--- | :--- | :-: |\n"
        + "\n".join(rows)
        + "\n\n</div>\n"
        "<!-- NEWEST-REPOS:END -->"
    )


def update_readme(stats: dict) -> None:
    repo_count = stats["repo_count"]
    table_block = build_newest_repos_table(stats)
    readme = f"""<div align="center">
  <a href="https://ranveer-portfolio-mocha.vercel.app">
    <img src="assets/hero-banner.svg" alt="Hey, I'm Ranveer — Creative Developer, AI & 3D Game Engineer" width="100%" />
  </a>
</div>

<br />

<div align="center">
  <a href="https://ranveer-portfolio-mocha.vercel.app">
    <img src="https://img.shields.io/badge/🌐_Portfolio-Live_Site-6366f1?style=for-the-badge&logo=vercel&logoColor=white&labelColor=eef2ff" alt="Portfolio" />
  </a>
  <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/">
    <img src="https://img.shields.io/badge/🧱_Brick_Breaker-Play_Now-ec4899?style=for-the-badge&logo=gamepad&logoColor=white&labelColor=fdf2f8" alt="Play Brick Breaker" />
  </a>
  <a href="https://ranveeramilkanthwar-cyber.github.io/sheetflow-pro/">
    <img src="https://img.shields.io/badge/📊_SheetFlow_Pro-Live_App-0ea5e9?style=for-the-badge&logo=githubpages&logoColor=white&labelColor=f0f9ff" alt="SheetFlow Pro" />
  </a>
  <a href="https://3d-battel.vercel.app">
    <img src="https://img.shields.io/badge/⚔️_3D_Battel-Play_3D-10b981?style=for-the-badge&logo=three.js&logoColor=white&labelColor=ecfdf5" alt="3D Battel" />
  </a>
  <a href="https://github.com/ranveeramilkanthwar-cyber?tab=repositories&sort=created">
    <img src="https://img.shields.io/badge/🚀_All_Repos-{repo_count}_Projects-8b5cf6?style=for-the-badge&logo=github&logoColor=white&labelColor=f5f3ff" alt="All Repositories" />
  </a>
  <a href="mailto:ranveeramilkanthwar@gmail.com">
    <img src="https://img.shields.io/badge/✉️_Email-Say_Hello-f43f5e?style=for-the-badge&logo=gmail&logoColor=white&labelColor=fff1f2" alt="Email" />
  </a>
</div>

<br />

<div align="center">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=21&pause=1000&color=4F46E5&center=true&vCenter=true&width=740&lines=Designing+pastel+glass+%26+clay+interfaces+that+feel+alive;Building+AI+%2B+Computer+Vision+apps+that+feel+like+magic;Engineering+Arduino+%26+IIoT+hardware+with+live+dashboards;Shipping+fast%2C+lovable%2C+and+end-to-end+from+zero+to+launch" alt="Typing Animation" />
</div>

---

### 🧱 Daily Streak Contribution Brick Breaker

<p align="right">
  <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/">
    <img src="https://img.shields.io/badge/▶_CLICK_TOP_RIGHT_CORNER_TO_PLAY-LIVE_ARCADE-fb7185?style=for-the-badge&labelColor=eef2ff" alt="Play Interactive Brick Breaker" />
  </a>
</p>

<div align="center">
  <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/" title="Click top-right PLAY GAME button or anywhere on the graph to play Brick Breaker!">
    <img src="assets/contribution-brick-breaker.svg" alt="GitHub Contribution Brick Breaker — Click top-right PLAY GAME button to launch playable arcade!" width="100%" />
  </a>
</div>

> **Live Auto-Sync Arcade:** Every commit updates my daily streak brick grid and playable game automatically. **Click the top-right `PLAY GAME` button (or anywhere on the graph)** to control the slider yourself with mouse, touch, or arrow keys!

---

### 📊 Telemetry & Daily Streak Deck

<div align="center">
  <img src="assets/stats-streak-card.svg" alt="Ranveer GitHub Stats and Daily Streak Telemetry" width="100%" />
</div>

---

### 🚀 Fresh Off The Forge — Newest Repositories (Latest First)

> Automatically sorted **newest → oldest** so my latest build always sits right at the top.

{table_block}

<p align="right">
  <a href="https://github.com/ranveeramilkanthwar-cyber?tab=repositories&sort=created"><b>Browse all {repo_count} repositories (newest first) →</b></a>
</p>

---

### ⚡ Tech Stack & Creative Arsenal

<div align="center">
  <a href="https://github.com/ranveeramilkanthwar-cyber?tab=repositories">
    <img src="https://skillicons.dev/icons?i=js,ts,python,cpp,kotlin,html,css,react,nextjs,threejs,tailwind,vite,nodejs,express,arduino,git,github,linux,figma&theme=light&perline=10" alt="Tech Stack Icons" />
  </a>
</div>

<br />

<div align="center">
  <a href="https://ranveer-portfolio-mocha.vercel.app"><b>🌐 Portfolio</b></a> ·
  <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/"><b>🕹️ Play Brick Breaker</b></a> ·
  <a href="https://ranveeramilkanthwar-cyber.github.io/sheetflow-pro/"><b>📊 SheetFlow Pro</b></a> ·
  <a href="https://3d-battel.vercel.app"><b>⚔️ 3D Battel</b></a> ·
  <a href="mailto:ranveeramilkanthwar@gmail.com"><b>✉️ Email Me</b></a>
</div>

<br />

<div align="center">
  <img src="assets/footer-wave.svg" alt="Footer Wave" width="100%" />
</div>
"""
    README_PATH.write_text(readme, encoding="utf-8")


def main() -> None:
    cal, repos, total_repos = fetch_live_github_data(USERNAME)
    (DOCS / "calendar-data.json").write_text(json.dumps(cal, indent=2), encoding="utf-8")
    stats = compute_stats(cal, repos, total_repos)
    write_hero_svg(stats)
    write_stats_svg(stats)
    write_brick_breaker_svg(cal)
    write_footer_svg()
    update_readme(stats)
    print(f"Profile synced: {total_repos} repos, {stats['total']} contributions, newest={stats['newest_repo']['name']}")


if __name__ == "__main__":
    main()
