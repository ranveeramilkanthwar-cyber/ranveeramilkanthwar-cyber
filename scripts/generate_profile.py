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


def fetch_live_github_data(login: str) -> tuple[dict, list[dict]]:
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

    non_profile_repos = [r for r in repos if r["name"].lower() != login_lower(USERNAME) and not r.get("isFork")]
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


def login_lower(name: str) -> str:
    return name.lower()


def write_hero_svg(stats: dict) -> None:
    repo_count = stats["repo_count"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 260" width="100%" height="260" fill="none">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="1200" y2="260" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#060714"/>
      <stop offset="50%" stop-color="#111536"/>
      <stop offset="100%" stop-color="#1a0b2e"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#00f5d4"/>
      <stop offset="50%" stop-color="#a855f7"/>
      <stop offset="100%" stop-color="#ff2a85"/>
    </linearGradient>
    <linearGradient id="waveGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#00f5d4" stop-opacity="0.35"/>
      <stop offset="50%" stop-color="#a855f7" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#ff2a85" stop-opacity="0.35"/>
    </linearGradient>
    <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="4" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
      <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#ffffff" stroke-opacity="0.035" stroke-width="1"/>
    </pattern>
  </defs>

  <rect width="1200" height="260" rx="20" fill="url(#bgGrad)"/>
  <rect width="1200" height="260" rx="20" fill="url(#grid)"/>
  <rect x="1.5" y="1.5" width="1197" height="257" rx="19" stroke="url(#titleGrad)" stroke-opacity="0.55" stroke-width="2"/>

  <circle cx="130" cy="60" r="90" fill="#00f5d4" fill-opacity="0.08">
    <animate attributeName="cy" values="60;80;60" dur="7s" repeatCount="indefinite"/>
  </circle>
  <circle cx="1060" cy="180" r="110" fill="#ff2a85" fill-opacity="0.09">
    <animate attributeName="cy" values="180;155;180" dur="8s" repeatCount="indefinite"/>
  </circle>

  <path d="M0,210 C220,175 420,245 640,205 C860,165 1040,235 1200,198 L1200,260 L0,260 Z" fill="url(#waveGrad)">
    <animate attributeName="d" dur="9s" repeatCount="indefinite"
      values="M0,210 C220,175 420,245 640,205 C860,165 1040,235 1200,198 L1200,260 L0,260 Z;
              M0,200 C260,240 440,170 660,212 C880,250 1020,175 1200,208 L1200,260 L0,260 Z;
              M0,210 C220,175 420,245 640,205 C860,165 1040,235 1200,198 L1200,260 L0,260 Z"/>
  </path>

  <g transform="translate(460, 32)">
    <rect width="280" height="28" rx="14" fill="#0b1026" stroke="#00f5d4" stroke-opacity="0.55"/>
    <circle cx="18" cy="14" r="4" fill="#00f5d4">
      <animate attributeName="opacity" values="1;0.25;1" dur="1.8s" repeatCount="indefinite"/>
    </circle>
    <text x="148" y="18.5" fill="#a5f3fc" font-family="Segoe UI, system-ui, sans-serif" font-size="12" font-weight="700" text-anchor="middle" letter-spacing="1">CREATIVE DEV · AI · 3D · IOT</text>
  </g>

  <text x="600" y="122" fill="url(#titleGrad)" filter="url(#glow)" font-family="Segoe UI, system-ui, sans-serif" font-size="56" font-weight="900" text-anchor="middle" letter-spacing="-1">
    HEY, I'M RANVEER ⚡
  </text>

  <text x="600" y="160" fill="#e2e8f0" font-family="Segoe UI, system-ui, sans-serif" font-size="18" font-weight="600" text-anchor="middle">
    Engineering playful AI apps, WebGL 3D games, and real hardware builds from zero to launch.
  </text>

  <g transform="translate(275, 184)" font-family="Segoe UI, system-ui, sans-serif" font-size="12" font-weight="700">
    <rect x="0" y="0" width="145" height="30" rx="15" fill="#0f172a" stroke="#00f5d4" stroke-opacity="0.6"/>
    <text x="72" y="19" fill="#67e8f9" text-anchor="middle">🚀 {repo_count} Public Repos</text>

    <rect x="165" y="0" width="160" height="30" rx="15" fill="#0f172a" stroke="#a855f7" stroke-opacity="0.6"/>
    <text x="245" y="19" fill="#d8b4fe" text-anchor="middle">🤖 AI + Computer Vision</text>

    <rect x="345" y="0" width="145" height="30" rx="15" fill="#0f172a" stroke="#ff2a85" stroke-opacity="0.6"/>
    <text x="417" y="19" fill="#f9a8d4" text-anchor="middle">🕹️ 3D &amp; Arcade</text>

    <rect x="510" y="0" width="140" height="30" rx="15" fill="#0f172a" stroke="#ffbe0b" stroke-opacity="0.6"/>
    <text x="580" y="19" fill="#fde047" text-anchor="middle">⚡ Arduino &amp; IIoT</text>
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
        "JavaScript": "#ffbe0b",
        "HTML": "#ff5964",
        "Python": "#00f5d4",
        "TypeScript": "#3b82f6",
        "CSS": "#a855f7",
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
        col = lang_palette.get(name, "#94a3b8")
        bar_segments.append(f'<rect x="{x_cursor}" y="0" width="{w}" height="10" fill="{col}"/>')
        x_cursor += w
        lx = (idx % 2) * 125
        ly = (idx // 2) * 20
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly + 6}" r="4.5" fill="{col}"/>'
            f'<text x="{lx + 15}" y="{ly + 10}" fill="#cbd5e1" font-size="11.5" font-weight="600">{name} ({cnt})</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 195" width="100%" height="195" fill="none">
  <defs>
    <linearGradient id="cardBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#090d22"/>
      <stop offset="100%" stop-color="#111633"/>
    </linearGradient>
    <linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#00f5d4"/>
      <stop offset="100%" stop-color="#ff2a85"/>
    </linearGradient>
    <clipPath id="barClip"><rect x="0" y="0" width="240" height="10" rx="5"/></clipPath>
  </defs>

  <g transform="translate(0, 0)">
    <rect width="285" height="195" rx="16" fill="url(#cardBg)" stroke="#00f5d4" stroke-opacity="0.45" stroke-width="1.5"/>
    <text x="22" y="34" fill="#67e8f9" font-family="Segoe UI, system-ui, sans-serif" font-size="12" font-weight="800" letter-spacing="1">TOTAL CONTRIBUTIONS</text>
    <text x="22" y="95" fill="#ffffff" font-family="Segoe UI, system-ui, sans-serif" font-size="48" font-weight="900">{total}</text>
    <text x="22" y="128" fill="#94a3b8" font-family="Segoe UI, system-ui, sans-serif" font-size="13">{active} active days · Peak: {best_cnt} on {best_date}</text>
    <rect x="22" y="150" width="240" height="24" rx="8" fill="#0f172a" stroke="#1e293b"/>
    <text x="142" y="166" fill="#00f5d4" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="700" text-anchor="middle">🔥 Auto-Synced Contribution Engine</text>
  </g>

  <g transform="translate(305, 0)">
    <rect width="285" height="195" rx="16" fill="url(#cardBg)" stroke="#ff2a85" stroke-opacity="0.45" stroke-width="1.5"/>
    <text x="22" y="34" fill="#f9a8d4" font-family="Segoe UI, system-ui, sans-serif" font-size="12" font-weight="800" letter-spacing="1">STREAK TELEMETRY</text>
    <circle cx="76" cy="96" r="36" stroke="#1e293b" stroke-width="6"/>
    <circle cx="76" cy="96" r="36" stroke="url(#ringGrad)" stroke-width="6" stroke-dasharray="175 226" stroke-linecap="round">
      <animateTransform attributeName="transform" type="rotate" from="0 76 96" to="360 76 96" dur="8s" repeatCount="indefinite"/>
    </circle>
    <text x="76" y="103" fill="#ffffff" font-family="Segoe UI, system-ui, sans-serif" font-size="24" font-weight="900" text-anchor="middle">{cur}d</text>
    <text x="135" y="84" fill="#cbd5e1" font-family="Segoe UI, system-ui, sans-serif" font-size="13" font-weight="700">Current Streak: {cur} day{"s" if cur != 1 else ""}</text>
    <text x="135" y="108" fill="#fde047" font-family="Segoe UI, system-ui, sans-serif" font-size="13" font-weight="700">Longest Streak: {longest} days</text>
    <text x="22" y="164" fill="#94a3b8" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5">Latest: {newest_label}</text>
  </g>

  <g transform="translate(610, 0)">
    <rect width="285" height="195" rx="16" fill="url(#cardBg)" stroke="#a855f7" stroke-opacity="0.45" stroke-width="1.5"/>
    <text x="22" y="34" fill="#d8b4fe" font-family="Segoe UI, system-ui, sans-serif" font-size="12" font-weight="800" letter-spacing="1">SHIPPED PROJECTS</text>
    <text x="22" y="95" fill="#ffffff" font-family="Segoe UI, system-ui, sans-serif" font-size="48" font-weight="900">{repo_count}</text>
    <text x="102" y="88" fill="#a855f7" font-family="Segoe UI, system-ui, sans-serif" font-size="15" font-weight="800">PUBLIC REPOS</text>
    <text x="22" y="128" fill="#cbd5e1" font-family="Segoe UI, system-ui, sans-serif" font-size="13">Web Apps · 3D Games · AI · Hardware</text>
    <rect x="22" y="150" width="240" height="24" rx="8" fill="#0f172a" stroke="#1e293b"/>
    <text x="142" y="166" fill="#d8b4fe" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="700" text-anchor="middle">✨ Newest Shown First Automatically</text>
  </g>

  <g transform="translate(915, 0)" font-family="Segoe UI, system-ui, sans-serif">
    <rect width="285" height="195" rx="16" fill="url(#cardBg)" stroke="#ffbe0b" stroke-opacity="0.45" stroke-width="1.5"/>
    <text x="22" y="34" fill="#fde047" font-size="12" font-weight="800" letter-spacing="1">TOP LANGUAGES</text>
    <g transform="translate(22, 54)" clip-path="url(#barClip)">
      {''.join(bar_segments)}
    </g>
    <g transform="translate(22, 86)">
      {''.join(legend_items)}
    </g>
    <text x="22" y="168" fill="#94a3b8" font-size="11.5">Across {repo_count} public GitHub repositories</text>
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
    grid_y = 74

    level_colors = {
        "NONE": "#141a35",
        "FIRST_QUARTILE": "#00b4d8",
        "SECOND_QUARTILE": "#00f5d4",
        "THIRD_QUARTILE": "#a855f7",
        "FOURTH_QUARTILE": "#ff2a85",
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
                "color": level_colors.get(lvl, "#00f5d4"),
                "active": cnt > 0, "hit_t": None,
            })

    dur = 18.0
    dt = 0.05
    steps = int(dur / dt)
    min_x, max_x = 46.0, 1154.0
    min_y, paddle_y = 66.0, 326.0
    ball_r = 7.0
    paddle_w = 132.0

    bx, by = 520.0, paddle_y - ball_r - 2
    vx, vy = 320.0, -255.0

    ball_xs, ball_ys, pad_xs, key_ts = [], [], [], []
    hit_events = []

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
                    hit_events.append((b, t))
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
                f'<rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" rx="3" '
                f'fill="#121833" stroke="#1d264d" stroke-width="0.8"/>'
            )
        elif b["hit_t"] is None:
            brick_svg.append(
                f'<rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" rx="3" '
                f'fill="{b["color"]}" fill-opacity="0.92"/>'
            )
        else:
            ht = max(0.02, min(0.95, b["hit_t"] / dur))
            t_flash = min(0.97, ht + 0.015)
            brick_svg.append(
                f'<rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" rx="3" fill="{b["color"]}">'
                f'<animate attributeName="opacity" values="0.95;0.95;1;0.14;0.14;0.95" '
                f'keyTimes="0;{ht:.4f};{t_flash:.4f};{min(0.985, t_flash+0.01):.4f};0.99;1" '
                f'dur="{dur:.0f}s" repeatCount="indefinite"/>'
                f'</rect>'
            )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 370" width="100%" height="370" fill="none">
  <defs>
    <linearGradient id="arenaBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#060818"/>
      <stop offset="50%" stop-color="#0d122e"/>
      <stop offset="100%" stop-color="#170b2b"/>
    </linearGradient>
    <linearGradient id="paddleGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#00f5d4"/>
      <stop offset="50%" stop-color="#a855f7"/>
      <stop offset="100%" stop-color="#ff2a85"/>
    </linearGradient>
    <radialGradient id="ballGrad">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="55%" stop-color="#00f5d4"/>
      <stop offset="100%" stop-color="#00f5d4" stop-opacity="0"/>
    </radialGradient>
    <filter id="neonGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="3.5" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <rect width="1200" height="370" rx="18" fill="url(#arenaBg)"/>
  <rect x="1.5" y="1.5" width="1197" height="367" rx="17" stroke="url(#paddleGrad)" stroke-opacity="0.6" stroke-width="2"/>

  <text x="34" y="38" fill="#ffffff" font-family="Segoe UI, system-ui, sans-serif" font-size="18" font-weight="800">
    🧱 CONTRIBUTION BRICK BREAKER · {cal["totalContributions"]} DAILY COMMIT BRICKS
  </text>
  <text x="34" y="56" fill="#94a3b8" font-family="Segoe UI, system-ui, sans-serif" font-size="12">
    Auto-synced from Ranveer's real 53-week GitHub streak graph · Ball &amp; slider auto-play
  </text>

  <g transform="translate(946, 16)" filter="url(#neonGlow)">
    <rect width="224" height="38" rx="19" fill="#0d1638" stroke="url(#paddleGrad)" stroke-width="2"/>
    <circle cx="24" cy="19" r="9" fill="#ff2a85"/>
    <polygon points="21,14 21,24 29,19" fill="#ffffff"/>
    <text x="128" y="23.5" fill="#00f5d4" font-family="Segoe UI, system-ui, sans-serif" font-size="13" font-weight="900" text-anchor="middle" letter-spacing="0.6">
      PLAY GAME (CLICK)
    </text>
    <animate attributeName="opacity" values="1;0.82;1" dur="2s" repeatCount="indefinite"/>
  </g>

  <rect x="34" y="64" width="1132" height="284" rx="12" fill="#070a1b" stroke="#1e293b" stroke-width="1.5"/>
  <g>{''.join(brick_svg)}</g>

  <rect y="328" width="132" height="12" rx="6" fill="url(#paddleGrad)" filter="url(#neonGlow)">
    <animate attributeName="x" values="{pad_x_str}" keyTimes="{key_times_str}" dur="{dur:.0f}s" repeatCount="indefinite"/>
  </rect>

  <circle r="13" fill="url(#ballGrad)" opacity="0.55">
    <animate attributeName="cx" values="{ball_x_str}" keyTimes="{key_times_str}" dur="{dur:.0f}s" repeatCount="indefinite"/>
    <animate attributeName="cy" values="{ball_y_str}" keyTimes="{key_times_str}" dur="{dur:.0f}s" repeatCount="indefinite"/>
  </circle>
  <circle r="7" fill="#ffffff" stroke="#00f5d4" stroke-width="2">
    <animate attributeName="cx" values="{ball_x_str}" keyTimes="{key_times_str}" dur="{dur:.0f}s" repeatCount="indefinite"/>
    <animate attributeName="cy" values="{ball_y_str}" keyTimes="{key_times_str}" dur="{dur:.0f}s" repeatCount="indefinite"/>
  </circle>

  <g transform="translate(36, 354)" font-family="Segoe UI, system-ui, sans-serif" font-size="11" fill="#94a3b8">
    <text x="0" y="9">Less</text>
    <rect x="32" y="0" width="12" height="10" rx="2" fill="#141a35" stroke="#1d264d"/>
    <rect x="48" y="0" width="12" height="10" rx="2" fill="#00b4d8"/>
    <rect x="64" y="0" width="12" height="10" rx="2" fill="#00f5d4"/>
    <rect x="80" y="0" width="12" height="10" rx="2" fill="#a855f7"/>
    <rect x="96" y="0" width="12" height="10" rx="2" fill="#ff2a85"/>
    <text x="115" y="9">More commits</text>
    <text x="1126" y="9" text-anchor="end" fill="#67e8f9">Click top-right corner or anywhere on graph to play interactively ↗</text>
  </g>
</svg>
"""
    (ASSETS / "contribution-brick-breaker.svg").write_text(svg, encoding="utf-8")


def write_footer_svg() -> None:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 110" width="100%" height="110" fill="none">
  <defs>
    <linearGradient id="fGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ff2a85"/>
      <stop offset="50%" stop-color="#a855f7"/>
      <stop offset="100%" stop-color="#00f5d4"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="110" rx="16" fill="#060714"/>
  <path d="M0,44 C260,12 460,78 720,38 C930,6 1080,58 1200,32 L1200,110 L0,110 Z" fill="url(#fGrad)" fill-opacity="0.28">
    <animate attributeName="d" dur="8s" repeatCount="indefinite"
      values="M0,44 C260,12 460,78 720,38 C930,6 1080,58 1200,32 L1200,110 L0,110 Z;
              M0,34 C280,74 480,14 700,46 C940,78 1060,16 1200,42 L1200,110 L0,110 Z;
              M0,44 C260,12 460,78 720,38 C930,6 1080,58 1200,32 L1200,110 L0,110 Z"/>
  </path>
  <text x="600" y="70" fill="#e2e8f0" font-family="Segoe UI, system-ui, sans-serif" font-size="14" font-weight="700" text-anchor="middle">
    Built with ⚡ curiosity, neon pixels, and auto-synced commits · Thanks for dropping by!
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
        badge = " 🔥" if idx == 0 else ""
        prefix = "**NEWEST!** " if idx == 0 else ""
        rows.append(f"| {rank} | **[`{name}`]({url})**{badge}{live} | `{lang}` | {prefix}{desc} | `{created}` |")

    header = (
        "<!-- NEWEST-REPOS:START -->\n"
        "<div align=\"center\">\n\n"
        "| # | Repository | Stack | Highlights | Launched |\n"
        "| :-: | :--- | :--- | :--- | :-: |\n"
        + "\n".join(rows)
        + "\n\n</div>\n"
        "<!-- NEWEST-REPOS:END -->"
    )
    return header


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
    <img src="https://img.shields.io/badge/🌐_Portfolio-Live_Site-070918?style=for-the-badge&logo=vercel&logoColor=00f5d4&labelColor=0f172a" alt="Portfolio" />
  </a>
  <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/">
    <img src="https://img.shields.io/badge/🧱_Play_Brick_Breaker-Live_Arcade-070918?style=for-the-badge&logo=gamepad&logoColor=ff2a85&labelColor=0f172a" alt="Play Brick Breaker" />
  </a>
  <a href="https://ranveeramilkanthwar-cyber.github.io/sheetflow-pro/">
    <img src="https://img.shields.io/badge/📊_SheetFlow_Pro-Live_App-070918?style=for-the-badge&logo=githubpages&logoColor=a855f7&labelColor=0f172a" alt="SheetFlow Pro" />
  </a>
  <a href="https://3d-battel.vercel.app">
    <img src="https://img.shields.io/badge/⚔️_3D_Battel-Play_Now-070918?style=for-the-badge&logo=three.js&logoColor=ffbe0b&labelColor=0f172a" alt="3D Battel" />
  </a>
  <a href="https://github.com/ranveeramilkanthwar-cyber?tab=repositories&sort=created">
    <img src="https://img.shields.io/badge/🚀_All_Repos-{repo_count}_Projects-070918?style=for-the-badge&logo=github&logoColor=00f5d4&labelColor=0f172a" alt="All Repositories" />
  </a>
  <a href="mailto:ranveeramilkanthwar@gmail.com">
    <img src="https://img.shields.io/badge/✉️_Email-Connect-070918?style=for-the-badge&logo=gmail&logoColor=ff2a85&labelColor=0f172a" alt="Email" />
  </a>
</div>

<br />

<div align="center">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=21&pause=1000&color=00F5D4&center=true&vCenter=true&width=720&lines=Building+AI+%2B+Computer+Vision+apps+that+feel+like+magic;Crafting+WebGL+3D+worlds+%26+browser+arcade+games;Engineering+Arduino+%26+IIoT+hardware+with+live+dashboards;Shipping+fast%2C+funky%2C+and+end-to-end+from+zero+to+launch" alt="Typing Animation" />
</div>

---

### 🧱 Daily Streak Contribution Brick Breaker

<p align="right">
  <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/">
    <img src="https://img.shields.io/badge/▶_CLICK_TO_PLAY_BRICK_BREAKER-INTERACTIVE_GAME-ff2a85?style=for-the-badge&labelColor=0b1026" alt="Play Interactive Brick Breaker" />
  </a>
</p>

<div align="center">
  <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/" title="Click top-right PLAY GAME button or anywhere on the graph to play Brick Breaker!">
    <img src="assets/contribution-brick-breaker.svg" alt="GitHub Contribution Brick Breaker — Click top-right PLAY GAME button to launch playable arcade!" width="100%" />
  </a>
</div>

> **Live Auto-Sync Arcade:** Every commit updates my daily streak brick grid and playable game automatically. **Click the top-right `PLAY GAME` button (or anywhere on the graph)** to control the neon slider yourself with mouse, touch, or arrow keys!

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
    <img src="https://skillicons.dev/icons?i=js,ts,python,cpp,kotlin,html,css,react,nextjs,threejs,tailwind,vite,nodejs,express,arduino,git,github,linux,figma&perline=10" alt="Tech Stack Icons" />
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
