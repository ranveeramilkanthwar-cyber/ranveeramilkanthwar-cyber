import datetime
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

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

CURATED_IMPORTANT_REPOS = {
    "brinkpad-windows-touchpad",
    "photo-to-word-full-stencil-image",
    "arduino-street-automatic-light",
    "ppl-tracker-iot",
    "arduino-traffic-light",
    "invisible-meeting-cam",
    "kinetic-drop-camera-game",
    "3d-battel-game",
    "CyberRun-Game",
    "sheetflow-pro",
    "Foody-5",
    "india-km-guess-game",
    "Trio-ai",
    "wealthosco",
    "travel-suggest",
    "air-write",
    "air-mouse",
    "installow-bunny-guard",
    "smart-night-light-iiot",
}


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
            defaultBranchRef {
              target {
                ... on Commit {
                  history(first: 1) { totalCount }
                }
              }
            }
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

    non_profile_repos = [
        r for r in repos
        if r["name"].lower() != USERNAME.lower()
        and not r.get("isFork")
        and r["name"] in CURATED_IMPORTANT_REPOS
    ]
    newest = non_profile_repos[0] if non_profile_repos else {"name": USERNAME, "createdAt": ""}
    total_commits = sum(
        int((((r.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {}).get("totalCount") or 0)
        for r in repos if not r.get("isFork")
    )

    return {
        "total": cal["totalContributions"],
        "total_commits": total_commits,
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
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 265" width="1200" height="265" preserveAspectRatio="xMidYMid meet" fill="none">
  <defs>
    <linearGradient id="lightMesh" x1="0" y1="0" x2="1200" y2="265" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#e8fbfa"/>
      <stop offset="50%" stop-color="#f5f3ff"/>
      <stop offset="100%" stop-color="#fff1f2"/>
    </linearGradient>
    <linearGradient id="glassCard" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="#f4fdfc" stop-opacity="0.76"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#0891b2"/>
      <stop offset="50%" stop-color="#6366f1"/>
      <stop offset="100%" stop-color="#ec4899"/>
    </linearGradient>
    <filter id="clayShadow" x="-10%" y="-15%" width="120%" height="140%">
      <feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#06b6d4" flood-opacity="0.14"/>
    </filter>
    <filter id="softBlob" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="24"/>
    </filter>
  </defs>

  <rect width="1200" height="265" rx="28" fill="url(#lightMesh)"/>
  <circle cx="150" cy="70" r="95" fill="#99f6e4" fill-opacity="0.5" filter="url(#softBlob)">
    <animate attributeName="cy" values="70;95;70" dur="8s" repeatCount="indefinite"/>
  </circle>
  <circle cx="620" cy="40" r="85" fill="#fbcfe8" fill-opacity="0.45" filter="url(#softBlob)">
    <animate attributeName="cx" values="620;655;620" dur="10s" repeatCount="indefinite"/>
  </circle>
  <circle cx="1040" cy="195" r="100" fill="#c7d2fe" fill-opacity="0.48" filter="url(#softBlob)">
    <animate attributeName="cy" values="195;165;195" dur="9s" repeatCount="indefinite"/>
  </circle>

  <g filter="url(#clayShadow)">
    <rect x="26" y="20" width="1148" height="225" rx="24" fill="url(#glassCard)" stroke="#ffffff" stroke-width="2.5"/>
  </g>

  <g transform="translate(445, 40)">
    <rect width="310" height="30" rx="15" fill="#ffffff" fill-opacity="0.9" stroke="#a5f3fc" stroke-width="1.2"/>
    <circle cx="20" cy="15" r="5" fill="#10b981">
      <animate attributeName="opacity" values="1;0.35;1" dur="1.8s" repeatCount="indefinite"/>
    </circle>
    <text x="163" y="19.5" fill="#0f766e" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="800" text-anchor="middle" letter-spacing="0.9">IT STUDENT · AI · 3D · IOT</text>
  </g>

  <text x="600" y="124" fill="url(#titleGrad)" font-family="Segoe UI, system-ui, sans-serif" font-size="52" font-weight="900" text-anchor="middle" letter-spacing="-1">
    Hey, I'm Ranveer ✨
  </text>

  <text x="600" y="159" fill="#334155" font-family="Segoe UI, system-ui, sans-serif" font-size="17" font-weight="600" text-anchor="middle">
    B.Tech / B.E. IT Student building AI vision tools, WebGL 3D games, &amp; Arduino IoT systems.
  </text>

  <g transform="translate(260, 182)" font-family="Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="800">
    <rect x="0" y="0" width="155" height="34" rx="17" fill="#cffafe" stroke="#ffffff" stroke-width="2"/>
    <text x="77" y="21.5" fill="#0e7490" text-anchor="middle">🚀 {repo_count} Public Repos</text>

    <rect x="173" y="0" width="175" height="34" rx="17" fill="#f3e8ff" stroke="#ffffff" stroke-width="2"/>
    <text x="260" y="21.5" fill="#6d28d9" text-anchor="middle">🐰 36-Lang Bunny AI</text>

    <rect x="366" y="0" width="150" height="34" rx="17" fill="#ffe4e6" stroke="#ffffff" stroke-width="2"/>
    <text x="441" y="21.5" fill="#be123c" text-anchor="middle">🕹️ 3,000+ Levels</text>

    <rect x="534" y="0" width="146" height="34" rx="17" fill="#d1fae5" stroke="#ffffff" stroke-width="2"/>
    <text x="607" y="21.5" fill="#047857" text-anchor="middle">⚡ Arduino &amp; IIoT</text>
  </g>
</svg>
"""
    (ASSETS / "hero-banner.svg").write_text(svg, encoding="utf-8")


def write_bunny_assistant_svg(stats: dict) -> None:
    # Original Standing Fluffy Rabbit inspired by Ranveer's installow/native/bunny_overlay.py!
    repo_count = stats["repo_count"]
    newest = stats["newest_repo"]["name"]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 360" width="540" height="360" preserveAspectRatio="xMidYMid meet" fill="none">
  <defs>
    <linearGradient id="bBg" x1="0" y1="0" x2="540" y2="360" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#e8fbfa"/>
      <stop offset="55%" stop-color="#fff1f7"/>
      <stop offset="100%" stop-color="#eef4ff"/>
    </linearGradient>
    <filter id="bClay" x="-12%" y="-12%" width="124%" height="130%">
      <feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#ec4899" flood-opacity="0.16"/>
    </filter>
    <linearGradient id="ctaGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#fb7185"/>
      <stop offset="100%" stop-color="#6366f1"/>
    </linearGradient>
  </defs>

  <rect width="540" height="360" rx="26" fill="url(#bBg)" stroke="#ffffff" stroke-width="2.5"/>

  <!-- Left-Center Standing Original Cute Fluffy Bunny (Installow Palette) -->
  <g transform="translate(110, 215)" filter="url(#bClay)">
    <!-- Soft shadow -->
    <ellipse cx="0" cy="112" rx="44" ry="10" fill="#e8c8d4" fill-opacity="0.8"/>

    <!-- Standing Whole Body Group with gentle bounce -->
    <g>
      <animateTransform attributeName="transform" type="translate" values="0,0; 0,-5; 0,0" dur="2.6s" repeatCount="indefinite"/>

      <!-- Fluffy Cotton Tail -->
      <circle cx="-42" cy="64" r="14" fill="#FFFAFC" stroke="#E686A9" stroke-width="2.4"/>
      <circle cx="-36" cy="56" r="10" fill="#FFFAFC" stroke="#E686A9" stroke-width="1.8"/>

      <!-- Standing Hind Feet -->
      <ellipse cx="-20" cy="102" rx="18" ry="11" fill="#FFF3F8" stroke="#E686A9" stroke-width="2.4"/>
      <ellipse cx="20" cy="102" rx="18" ry="11" fill="#FFF3F8" stroke="#E686A9" stroke-width="2.4"/>
      <ellipse cx="-20" cy="104" rx="8" ry="5" fill="#FFB4CF"/>
      <ellipse cx="20" cy="104" rx="8" ry="5" fill="#FFB4CF"/>

      <!-- Plump Standing Torso & Cream Belly -->
      <ellipse cx="0" cy="54" rx="40" ry="48" fill="#FFFAFC" stroke="#E686A9" stroke-width="2.6"/>
      <ellipse cx="0" cy="58" rx="25" ry="34" fill="#FFF3F8"/>

      <!-- Left Resting Paw -->
      <ellipse cx="-35" cy="48" rx="12" ry="18" transform="rotate(18 -35 48)" fill="#FFFAFC" stroke="#E686A9" stroke-width="2.4"/>

      <!-- Right Waving Paw (animated gesture!) -->
      <g transform="translate(36, 40)">
        <ellipse cx="10" cy="-14" rx="12" ry="19" fill="#FFFAFC" stroke="#E686A9" stroke-width="2.4">
          <animateTransform attributeName="transform" type="rotate" values="-18 0 8; 22 0 8; -18 0 8" dur="1.4s" repeatCount="indefinite"/>
        </ellipse>
      </g>

      <!-- Head + Upright Ears -->
      <g>
        <animateTransform attributeName="transform" type="rotate" values="-2 0 -10; 2 0 -10; -2 0 -10" dur="3.5s" repeatCount="indefinite"/>
        <!-- Left Ear -->
        <ellipse cx="-22" cy="-76" rx="15" ry="42" transform="rotate(-10 -22 -76)" fill="#FFFAFC" stroke="#E686A9" stroke-width="2.6"/>
        <ellipse cx="-22" cy="-76" rx="8" ry="29" transform="rotate(-10 -22 -76)" fill="#FFB4CF"/>
        <!-- Right Ear -->
        <ellipse cx="22" cy="-76" rx="15" ry="42" transform="rotate(10 22 -76)" fill="#FFFAFC" stroke="#E686A9" stroke-width="2.6"/>
        <ellipse cx="22" cy="-76" rx="8" ry="29" transform="rotate(10 22 -76)" fill="#FFB4CF"/>

        <!-- Round Fluffy Head -->
        <ellipse cx="0" cy="-14" rx="46" ry="38" fill="#FFFAFC" stroke="#E686A9" stroke-width="2.6"/>

        <!-- Rosy Cheeks -->
        <ellipse cx="-27" cy="-4" rx="9" ry="6" fill="#FF8FB8" fill-opacity="0.7"/>
        <ellipse cx="27" cy="-4" rx="9" ry="6" fill="#FF8FB8" fill-opacity="0.7"/>

        <!-- Expressive Button Eyes with natural blink -->
        <g>
          <ellipse cx="-16" cy="-16" rx="6" ry="7.5" fill="#38212E">
            <animate attributeName="ry" values="7.5;7.5;0.8;7.5;7.5" keyTimes="0;0.88;0.92;0.96;1" dur="4s" repeatCount="indefinite"/>
          </ellipse>
          <circle cx="-18" cy="-19" r="2.2" fill="#ffffff"/>
          <ellipse cx="16" cy="-16" rx="6" ry="7.5" fill="#38212E">
            <animate attributeName="ry" values="7.5;7.5;0.8;7.5;7.5" keyTimes="0;0.88;0.92;0.96;1" dur="4s" repeatCount="indefinite"/>
          </ellipse>
          <circle cx="14" cy="-19" r="2.2" fill="#ffffff"/>
        </g>

        <!-- Cute Pink Nose & Happy Mouth -->
        <ellipse cx="0" cy="-7" rx="5.5" ry="4" fill="#FF6397"/>
        <path d="M-7 0 Q-3 5 0 0 Q3 5 7 0" stroke="#38212E" stroke-width="2.2" stroke-linecap="round" fill="none"/>
      </g>
    </g>
  </g>

  <!-- Right Speech Bubble Card -->
  <g transform="translate(215, 32)" filter="url(#bClay)">
    <rect width="300" height="296" rx="22" fill="#ffffff" fill-opacity="0.9" stroke="#ffffff" stroke-width="2.5"/>
    <rect x="20" y="20" width="186" height="24" rx="12" fill="#ffe4e6"/>
    <text x="113" y="36" fill="#be123c" font-family="Segoe UI, system-ui, sans-serif" font-size="11" font-weight="800" text-anchor="middle">🐰 RANVEER'S BUNNY AI</text>

    <text x="20" y="72" fill="#0f172a" font-family="Segoe UI, system-ui, sans-serif" font-size="20" font-weight="900">Ask Me Anything</text>
    <text x="20" y="95" fill="#0f172a" font-family="Segoe UI, system-ui, sans-serif" font-size="20" font-weight="900">About Ranveer!</text>

    <text x="20" y="126" fill="#475569" font-family="Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">• Knows all {repo_count} GitHub repos</text>
    <text x="20" y="148" fill="#475569" font-family="Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">• Latest: {newest[:22]}</text>
    <text x="20" y="170" fill="#475569" font-family="Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">• Talks &amp; chats in 36 languages</text>
    <text x="20" y="192" fill="#475569" font-family="Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">• Strict Ranveer-only facts</text>

    <!-- Animated Chat Status Pill -->
    <rect x="20" y="208" width="260" height="32" rx="12" fill="#e8fbfa" stroke="#99f6e4"/>
    <text x="32" y="228" fill="#0f766e" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="700">36 Languages · Cute Girl Voice · Facts</text>

    <!-- CTA Pill -->
    <rect x="20" y="250" width="260" height="34" rx="17" fill="url(#ctaGrad)"/>
    <text x="150" y="271.5" fill="#ffffff" font-family="Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="900" text-anchor="middle">💬 Chat &amp; Talk With Bunny ↗</text>
  </g>
</svg>
"""
    (ASSETS / "bunny-assistant-card.svg").write_text(svg, encoding="utf-8")


def write_stats_svg(stats: dict) -> None:
    total = stats["total"]
    cur = stats["current_streak"]
    longest = stats["longest_streak"]
    best_cnt = stats["best_day"]["contributionCount"]
    best_date = stats["best_day"]["date"]
    active = stats["active_days"]
    repo_count = stats["repo_count"]
    total_commits = stats.get("total_commits", total)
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

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 205" width="1200" height="205" preserveAspectRatio="xMidYMid meet" fill="none">
  <defs>
    <linearGradient id="c1" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#e8fbfa"/><stop offset="100%" stop-color="#cffafe"/></linearGradient>
    <linearGradient id="c2" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#fff1f2"/><stop offset="100%" stop-color="#ffe4e6"/></linearGradient>
    <linearGradient id="c3" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#f5f3ff"/><stop offset="100%" stop-color="#ede9fe"/></linearGradient>
    <linearGradient id="c4" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#ecfdf5"/><stop offset="100%" stop-color="#d1fae5"/></linearGradient>
    <linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#ec4899"/><stop offset="100%" stop-color="#06b6d4"/></linearGradient>
    <filter id="cardClay" x="-8%" y="-10%" width="116%" height="130%">
      <feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#64748b" flood-opacity="0.14"/>
    </filter>
    <clipPath id="barClip"><rect x="0" y="0" width="240" height="11" rx="5.5"/></clipPath>
  </defs>

  <g transform="translate(8, 8)" filter="url(#cardClay)">
    <rect width="280" height="184" rx="22" fill="url(#c1)" stroke="#ffffff" stroke-width="2.5"/>
    <text x="22" y="34" fill="#0e7490" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="800" letter-spacing="0.9">TOTAL CONTRIBUTIONS</text>
    <text x="22" y="92" fill="#0f172a" font-family="Segoe UI, system-ui, sans-serif" font-size="46" font-weight="900">{total}</text>
    <text x="22" y="122" fill="#475569" font-family="Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">{active} active days · Peak: {best_cnt} on {best_date}</text>
    <rect x="20" y="140" width="240" height="26" rx="13" fill="#ffffff" fill-opacity="0.86" stroke="#a5f3fc"/>
    <text x="140" y="157" fill="#0e7490" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="800" text-anchor="middle">✨ Python Auto-Synced</text>
  </g>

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

  <g transform="translate(610, 8)" filter="url(#cardClay)">
    <rect width="280" height="184" rx="22" fill="url(#c3)" stroke="#ffffff" stroke-width="2.5"/>
    <text x="22" y="34" fill="#7c3aed" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="800" letter-spacing="0.9">SHIPPED PROJECTS</text>
    <text x="22" y="92" fill="#0f172a" font-family="Segoe UI, system-ui, sans-serif" font-size="46" font-weight="900">{repo_count}</text>
    <text x="98" y="85" fill="#7c3aed" font-family="Segoe UI, system-ui, sans-serif" font-size="14.5" font-weight="900">PUBLIC REPOS</text>
    <text x="22" y="122" fill="#475569" font-family="Segoe UI, system-ui, sans-serif" font-size="12.5" font-weight="600">{total_commits} Commits · AI · 3D · IoT</text>
    <rect x="20" y="140" width="240" height="26" rx="13" fill="#ffffff" fill-opacity="0.86" stroke="#ddd6fe"/>
    <text x="140" y="157" fill="#6d28d9" font-family="Segoe UI, system-ui, sans-serif" font-size="11.5" font-weight="800" text-anchor="middle">🚀 Newest Repo Shown First</text>
  </g>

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
    cell_w = 17
    cell_h = 15
    gap_x = 3
    gap_y = 3
    grid_w = w_count * (cell_w + gap_x) - gap_x
    grid_x = 92
    grid_y = 94

    # Compute exact Month Labels from week dates
    month_labels = []
    last_month = None
    for wi, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        if not days:
            continue
        dt_obj = datetime.date.fromisoformat(days[0]["date"])
        if dt_obj.month != last_month:
            last_month = dt_obj.month
            mx = grid_x + wi * (cell_w + gap_x)
            if not month_labels or mx - month_labels[-1][0] >= 44:
                month_labels.append((mx, MONTH_NAMES[dt_obj.month - 1]))

    month_svg = "".join(
        f'<text x="{mx}" y="{grid_y - 10}" fill="#0f766e" font-family="Segoe UI, system-ui, sans-serif" '
        f'font-size="11" font-weight="800">{mname}</text>'
        for mx, mname in month_labels
    )

    day_labels_svg = "".join(
        f'<text x="78" y="{grid_y + idx * (cell_h + gap_y) + 12}" fill="#0f766e" text-anchor="end" '
        f'font-family="Segoe UI, system-ui, sans-serif" font-size="11" font-weight="800">{lbl}</text>'
        for idx, lbl in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )

    # Multi-color commit intensity palette on Creamy Cyan grid
    level_colors = {
        "NONE": "#dcf7f5",
        "FIRST_QUARTILE": "#38bdf8",
        "SECOND_QUARTILE": "#10b981",
        "THIRD_QUARTILE": "#8b5cf6",
        "FOURTH_QUARTILE": "#f43f5e",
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
                "color": level_colors.get(lvl, "#2dd4bf"),
                "active": cnt > 0, "hit_t": None,
            })

    dur = 18.0
    dt = 0.05
    steps = int(dur / dt)
    min_x, max_x = float(grid_x), float(grid_x + grid_w)
    min_y, paddle_y = 74.0, 332.0
    ball_r = 7.5
    paddle_w = 136.0

    bx, by = 520.0, paddle_y - ball_r - 2
    vx, vy = 330.0, -260.0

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
                f'<rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" rx="3.5" '
                f'fill="#daf5f2" stroke="#99f6e4" stroke-width="1"/>'
            )
        elif b["hit_t"] is None:
            brick_svg.append(
                f'<rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" rx="3.5" '
                f'fill="{b["color"]}" stroke="#ffffff" stroke-width="1"/>'
            )
        else:
            ht = max(0.02, min(0.95, b["hit_t"] / dur))
            t_flash = min(0.97, ht + 0.015)
            brick_svg.append(
                f'<rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" rx="3.5" '
                f'fill="{b["color"]}" stroke="#ffffff" stroke-width="1">'
                f'<animate attributeName="opacity" values="0.98;0.98;1;0.18;0.18;0.98" '
                f'keyTimes="0;{ht:.4f};{t_flash:.4f};{min(0.985, t_flash+0.01):.4f};0.99;1" '
                f'dur="{dur:.0f}s" repeatCount="indefinite"/>'
                f'</rect>'
            )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 385" width="1200" height="385" preserveAspectRatio="xMidYMid meet" fill="none">
  <defs>
    <linearGradient id="creamyCyan" x1="0" y1="0" x2="1200" y2="385" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#e3fbf9"/>
      <stop offset="50%" stop-color="#eefefd"/>
      <stop offset="100%" stop-color="#dcf7f5"/>
    </linearGradient>
    <linearGradient id="paddleClay" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#06b6d4"/>
      <stop offset="50%" stop-color="#6366f1"/>
      <stop offset="100%" stop-color="#ec4899"/>
    </linearGradient>
    <linearGradient id="btnClay" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#fb7185"/>
      <stop offset="100%" stop-color="#6366f1"/>
    </linearGradient>
    <filter id="softClay" x="-10%" y="-10%" width="120%" height="130%">
      <feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#0d9488" flood-opacity="0.14"/>
    </filter>
    <filter id="btnShadow" x="-20%" y="-20%" width="140%" height="160%">
      <feDropShadow dx="0" dy="5" stdDeviation="6" flood-color="#ec4899" flood-opacity="0.28"/>
    </filter>
  </defs>

  <!-- Creamy Cyan Outer Claymorphic Card -->
  <rect width="1200" height="385" rx="26" fill="url(#creamyCyan)" stroke="#ffffff" stroke-width="2.5"/>

  <text x="34" y="38" fill="#0f172a" font-family="Segoe UI, system-ui, sans-serif" font-size="18" font-weight="900">
    🧱 Daily Streak Brick Breaker · {cal["totalContributions"]} Commit Bricks
  </text>
  <text x="34" y="57" fill="#0f766e" font-family="Segoe UI, system-ui, sans-serif" font-size="12" font-weight="700">
    Multi-color commit intensity palette on Creamy Cyan visible grid · Auto-synced via Python
  </text>

  <!-- TOP-RIGHT CORNER PLAY BUTTON -->
  <g transform="translate(946, 16)" filter="url(#btnShadow)">
    <rect width="224" height="40" rx="20" fill="url(#btnClay)" stroke="#ffffff" stroke-width="2"/>
    <circle cx="24" cy="20" r="10" fill="#ffffff" fill-opacity="0.28"/>
    <polygon points="21,15 21,25 29,20" fill="#ffffff"/>
    <text x="128" y="24.5" fill="#ffffff" font-family="Segoe UI, system-ui, sans-serif" font-size="13" font-weight="900" text-anchor="middle" letter-spacing="0.5">
      PLAY GAME (CLICK)
    </text>
    <animate attributeName="opacity" values="1;0.88;1" dur="2s" repeatCount="indefinite"/>
  </g>

  <!-- Creamy Cyan Arena Box -->
  <g filter="url(#softClay)">
    <rect x="30" y="68" width="1140" height="288" rx="18" fill="#f3fefe" stroke="#ffffff" stroke-width="2"/>
  </g>

  <!-- Month Headers + Weekday Labels -->
  {month_svg}
  {day_labels_svg}

  <!-- Visible Contribution Bricks -->
  <g>{''.join(brick_svg)}</g>

  <!-- Clay Slider / Paddle -->
  <rect y="334" width="136" height="13" rx="6.5" fill="url(#paddleClay)" stroke="#ffffff" stroke-width="1.5" filter="url(#btnShadow)">
    <animate attributeName="x" values="{pad_x_str}" keyTimes="{key_times_str}" dur="{dur:.0f}s" repeatCount="indefinite"/>
  </rect>

  <!-- Glossy Ball -->
  <circle r="8.5" fill="#0f766e" stroke="#ffffff" stroke-width="2.5">
    <animate attributeName="cx" values="{ball_x_str}" keyTimes="{key_times_str}" dur="{dur:.0f}s" repeatCount="indefinite"/>
    <animate attributeName="cy" values="{ball_y_str}" keyTimes="{key_times_str}" dur="{dur:.0f}s" repeatCount="indefinite"/>
  </circle>

  <!-- Bottom Legend -->
  <g transform="translate(38, 365)" font-family="Segoe UI, system-ui, sans-serif" font-size="11" font-weight="700" fill="#0f766e">
    <text x="0" y="9">Less</text>
    <rect x="32" y="0" width="12" height="10" rx="3" fill="#dcf7f5" stroke="#99f6e4"/>
    <rect x="48" y="0" width="12" height="10" rx="3" fill="#38bdf8"/>
    <rect x="64" y="0" width="12" height="10" rx="3" fill="#10b981"/>
    <rect x="80" y="0" width="12" height="10" rx="3" fill="#8b5cf6"/>
    <rect x="96" y="0" width="12" height="10" rx="3" fill="#f43f5e"/>
    <text x="115" y="9">More commits</text>
    <text x="1124" y="9" text-anchor="end" fill="#4f46e5" font-weight="800">My Streak + 3,000 Easy/Medium/Hard &amp; Random Levels ↗</text>
  </g>
</svg>
"""
    (ASSETS / "contribution-brick-breaker.svg").write_text(svg, encoding="utf-8")


def write_footer_svg() -> None:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 110" width="1200" height="110" preserveAspectRatio="xMidYMid meet" fill="none">
  <defs>
    <linearGradient id="fBg" x1="0" y1="0" x2="1200" y2="110" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#e8fbfa"/>
      <stop offset="50%" stop-color="#fdf2f8"/>
      <stop offset="100%" stop-color="#eef4ff"/>
    </linearGradient>
    <linearGradient id="fGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#14b8a6"/>
      <stop offset="50%" stop-color="#6366f1"/>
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
    Crafted with ✨ glass, clay, Bunny AI (36 languages), and Python auto-sync · Thanks for visiting!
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
        if len(desc) > 88:
            desc = desc[:85].rstrip() + "..."
        created = r["createdAt"][:10]
        commits = int((((r.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {}).get("totalCount") or 0)
        preview_link = f"[🔍 Preview](https://ranveer-portfolio-mocha.vercel.app/?preview={name})"
        live = f" · [🚀 Live]({r['homepageUrl']})" if r.get("homepageUrl") else ""
        badge = " ✨" if idx == 0 else ""
        prefix = "**NEWEST!** " if idx == 0 else ""
        c_tag = f" `{commits}c`" if commits else ""
        rows.append(f"| {rank} | **[`{name}`]({url})**{badge}{c_tag} | `{lang}` | {prefix}{desc} | {preview_link}{live} | `{created}` |")

    return (
        "<!-- NEWEST-REPOS:START -->\n"
        "<div align=\"center\">\n\n"
        "| # | Repository | Stack | Highlights | Preview & Live | Launched |\n"
        "| :-: | :--- | :--- | :--- | :--- | :-: |\n"
        + "\n".join(rows)
        + "\n\n</div>\n"
        "<!-- NEWEST-REPOS:END -->"
    )


def update_readme(stats: dict) -> None:
    repo_count = stats["repo_count"]
    total_commits = stats.get("total_commits", stats["total"])
    total_contribs = stats["total"]
    longest_streak = stats["longest_streak"]
    synced_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    table_block = build_newest_repos_table(stats)
    readme = f"""<div align="center">
  <a href="https://ranveer-portfolio-mocha.vercel.app">
    <img src="assets/hero-banner.svg" alt="Hey, I'm Ranveer — IT Student, AI, 3D WebGL & IoT Engineer" width="100%" />
  </a>
</div>

<br />

<div align="center">
  <a href="https://ranveer-portfolio-mocha.vercel.app">
    <img src="https://img.shields.io/badge/🌐_Portfolio-Live_Site-0891b2?style=for-the-badge&logo=vercel&logoColor=white&labelColor=e8fbfa" alt="Portfolio" />
  </a>
  <a href="https://ranveer-portfolio-mocha.vercel.app/resume">
    <img src="https://img.shields.io/badge/🎓_IT_Resume-View_%26_PDF-8b5cf6?style=for-the-badge&labelColor=f5f3ff" alt="IT Student Resume" />
  </a>
  <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/">
    <img src="https://img.shields.io/badge/🧱_Brick_Breaker-Play_On_Screen-ec4899?style=for-the-badge&logo=gamepad&logoColor=white&labelColor=fdf2f8" alt="Play Brick Breaker" />
  </a>
  <a href="https://ranveer-portfolio-mocha.vercel.app/?chat=1">
    <img src="https://img.shields.io/badge/🐰_Bunny_AI-36_Languages-6366f1?style=for-the-badge&labelColor=eef2ff" alt="Bunny AI 36 Languages" />
  </a>
  <a href="https://ranveeramilkanthwar-cyber.github.io/kinetic-drop-camera-game/">
    <img src="https://img.shields.io/badge/🎮_Kinetic_Drop-Live_App-0ea5e9?style=for-the-badge&logo=githubpages&logoColor=white&labelColor=f0f9ff" alt="Kinetic Drop Live App" />
  </a>
  <a href="https://3d-battel.vercel.app">
    <img src="https://img.shields.io/badge/⚔️_3D_Battel-Play_3D-10b981?style=for-the-badge&logo=three.js&logoColor=white&labelColor=ecfdf5" alt="3D Battel" />
  </a>
  <a href="mailto:ranveeramilkanthwar@gmail.com">
    <img src="https://img.shields.io/badge/✉️_Email-Say_Hello-f43f5e?style=for-the-badge&logo=gmail&logoColor=white&labelColor=fff1f2" alt="Email" />
  </a>
</div>

<br />

### 🎓 IT Student Profile &amp; Live Resume Snapshot

| Focus | Details |
| :--- | :--- |
| **Degree Track** | **B.Tech / B.E. in Information Technology (IT)** · India |
| **Live Proof Metrics** | **`{repo_count}` Public Repos** · **`{total_commits}` Commits** · **`{total_contribs}` Contributions** · **`{longest_streak}d` Longest Streak** |
| **Core Stack** | `TypeScript`, `JavaScript`, `Python`, `C# / .NET`, `C++ / Arduino`, `Next.js`, `React`, `Three.js`, `YOLOv11 / DirectML`, `Kotlin` |
| **Automation Health** | Full cross-repo &amp; Pages verification checked every **6 hours (`0 */6 * * *`)** + real-time API · Last run: `{synced_utc}` |
| **ATS Tech Resume** | **[Clean ATS Resume ↗](https://ranveer-portfolio-mocha.vercel.app/resume)** · **[Markdown ATS CV](docs/RESUME.md)** |

<br />

### 🐰 Left-Center Bunny AI Assistant & Profile Showcase

<table>
  <tr>
    <td width="46%" valign="top">
      <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/#bunny-ai" title="Click to chat & talk with Ranveer's Bunny AI in 36 languages!">
        <img src="assets/bunny-assistant-card.svg" alt="Ranveer's Original Cute Bunny AI Assistant — 36 Languages" width="100%" />
      </a>
    </td>
    <td width="54%" valign="middle">
      <h4>✨ Meet My Standing Bunny AI Companion (36 Languages)</h4>
      <p>
        Inspired by my original fluffy rabbit from <code>installow-bunny-guard</code>, this interactive assistant knows everything about <b>me</b>, all <b>{repo_count} GitHub projects</b>, and greets visitors warmly—strictly focused on Ranveer &amp; my work (no off-topic world trivia).
      </p>
      <ul>
        <li>🗣️ <b>Speaks &amp; chats in 36 languages</b> (English, हिन्दी, मराठी, 日本語, Español, Français, العربية, &amp; more)</li>
        <li>🎭 <b>Live facial expressions &amp; paw gestures</b> while chatting</li>
        <li>🔍 <b>Small Popup App Previews</b> right inside my interactive profile &amp; portfolio</li>
      </ul>
      <p>
        <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/">
          <img src="https://img.shields.io/badge/💬_Open_Interactive_Profile_%2B_Bunny_AI-6366f1?style=for-the-badge" alt="Open Interactive Profile" />
        </a>
        <a href="https://ranveer-portfolio-mocha.vercel.app/?chat=1">
          <img src="https://img.shields.io/badge/🌐_Chat_On_Portfolio-ec4899?style=for-the-badge" alt="Chat On Portfolio" />
        </a>
      </p>
    </td>
  </tr>
</table>

---

### 🧱 Daily Streak Contribution Brick Breaker (Creamy Cyan)

<p align="right">
  <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/">
    <img src="https://img.shields.io/badge/▶_CLICK_TOP_RIGHT_CORNER_TO_PLAY-3000%2B_LEVELS-fb7185?style=for-the-badge&labelColor=e8fbfa" alt="Play Interactive Brick Breaker" />
  </a>
</p>

<div align="center">
  <a href="https://ranveeramilkanthwar-cyber.github.io/ranveeramilkanthwar-cyber/" title="Click top-right PLAY GAME button or anywhere on the graph to play Brick Breaker!">
    <img src="assets/contribution-brick-breaker.svg" alt="GitHub Contribution Brick Breaker — Creamy Cyan with Month & Day Grid" width="100%" />
  </a>
</div>

> **Exact Streak Graph + 3,000+ Playable Levels:** Built in Python with exact month/day grid labels on a creamy cyan canvas. **Click the top-right `PLAY GAME` button** to play **My Streak**, **1,000 Easy**, **1,000 Medium**, **1,000 Hard (with moving obstacles!)**, or **Random** levels right on the screen—with automatic per-user progress saving!

---

### 📊 Telemetry & Daily Streak Deck

<div align="center">
  <img src="assets/stats-streak-card.svg" alt="Ranveer GitHub Stats and Daily Streak Telemetry" width="100%" />
</div>

---

### 🚀 Fresh Off The Forge — Newest Repositories (Latest First)

> Automatically sorted **newest → oldest** — click any repo name for GitHub or **🔍 Preview** to open its dashboard/app in a small popup!

{table_block}

<p align="right">
  <a href="https://github.com/ranveeramilkanthwar-cyber?tab=repositories&sort=created"><b>Browse all {repo_count} repositories (newest first) →</b></a>
</p>

---

### ⚡ Tech Stack & Creative Arsenal

<div align="center">
  <a href="https://github.com/ranveeramilkanthwar-cyber?tab=repositories">
    <img src="https://skillicons.dev/icons?i=js,ts,python,cs,cpp,kotlin,html,css,react,nextjs,threejs,tailwind,vite,dotnet,arduino,git,github,linux&theme=light&perline=9" alt="Tech Stack Icons" />
  </a>
</div>

<br />

<div align="center">
  <img src="assets/footer-wave.svg" alt="Footer Wave" width="100%" />
</div>
"""
    README_PATH.write_text(readme, encoding="utf-8")


def main() -> None:
    cal, repos, total_repos = fetch_live_github_data(USERNAME)
    DOCS.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    (DOCS / "calendar-data.json").write_text(json.dumps(cal, indent=2), encoding="utf-8")
    stats = compute_stats(cal, repos, total_repos)
    write_hero_svg(stats)
    write_bunny_assistant_svg(stats)
    write_stats_svg(stats)
    write_brick_breaker_svg(cal)
    write_footer_svg()
    update_readme(stats)
    print(f"Profile synced: {total_repos} repos, {stats['total']} contributions, newest={stats['newest_repo']['name']}")


if __name__ == "__main__":
    main()
