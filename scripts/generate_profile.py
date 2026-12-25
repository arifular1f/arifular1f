"""Generate a premium, animated, GitHub-safe Cyber-Obsidian profile suite for @arifular1f.

All SVGs are self-contained (zero <script>, zero <foreignObject>, zero flaky external APIs)
and render crisply on GitHub Desktop, iOS/Android mobile apps, and dark/light themes.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
import subprocess
from urllib.error import URLError
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
NS = "http://www.w3.org/2000/svg"
USERNAME = "arifular1f"
DISPLAY_NAME = "MARUF KHAN"
WEBSITE_DISPLAY = "arifular1f.xyz"
WEBSITE_URL = "https://arifular1f.xyz"

FONT_SANS = "'SF Pro Display','Segoe UI',-apple-system,BlinkMacSystemFont,Roboto,Helvetica,Arial,sans-serif"
FONT_MONO = "'JetBrains Mono','SF Mono','Fira Code','Cascadia Code',Consolas,monospace"


def get_token() -> str | None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token.strip()
    try:
        out = subprocess.check_output(
            ["gh", "auth", "token"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        ).strip()
        return out or None
    except Exception:
        return None


def fetch_github_data() -> dict:
    """Fetch live GitHub profile, repo languages, and contribution sparkline."""
    token = get_token()
    data = {
        "public_repos": 3,
        "followers": 0,
        "following": 0,
        "created_at": "2026-09",
        "total_contributions": 16,
        "total_commits": 12,
        "total_stars": 0,
        "total_forks": 1,
        "marufyt_forks": 1,
        "marufyt_stars": 0,
        "android_forks": 0,
        "android_stars": 0,
        "languages": [
            ("Objective-C++", "#6866fb", 88.2),
            ("Python", "#3572A5", 8.3),
            ("Java", "#b07219", 1.7),
            ("Objective-C", "#438eff", 1.6),
            ("Shell", "#89e051", 0.2),
        ],
        "weekly_counts": [0, 0, 0, 0, 1, 2, 4, 1, 0, 3, 2, 3],
    }

    if token:
        query = """
        query($login: String!) {
          user(login: $login) {
            createdAt
            followers { totalCount }
            following { totalCount }
            repositories(first: 30, privacy: PUBLIC, ownerAffiliations: OWNER) {
              totalCount
              nodes {
                name
                stargazerCount
                forkCount
                languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
                  edges { size node { name color } }
                }
              }
            }
            contributionsCollection {
              totalCommitContributions
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays { contributionCount }
                }
              }
            }
          }
        }
        """
        payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
        req = Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "arifular1f-profile-generator",
            },
        )
        try:
            with urlopen(req, timeout=20) as resp:
                result = json.load(resp)
            user = result.get("data", {}).get("user")
            if user:
                repos = user["repositories"]["nodes"]
                data["public_repos"] = user["repositories"]["totalCount"]
                data["followers"] = user["followers"]["totalCount"]
                data["following"] = user["following"]["totalCount"]
                data["created_at"] = user["createdAt"][:7]
                cc = user["contributionsCollection"]
                data["total_contributions"] = cc["contributionCalendar"]["totalContributions"]
                data["total_commits"] = cc["totalCommitContributions"]
                data["total_stars"] = sum(r["stargazerCount"] for r in repos)
                data["total_forks"] = sum(r["forkCount"] for r in repos)
                for r in repos:
                    if r["name"] == "MarufYT":
                        data["marufyt_forks"] = r["forkCount"]
                        data["marufyt_stars"] = r["stargazerCount"]
                    elif r["name"] == "MarufYT-Android":
                        data["android_forks"] = r["forkCount"]
                        data["android_stars"] = r["stargazerCount"]

                lang_totals: dict[str, list] = {}
                for r in repos:
                    for edge in r["languages"]["edges"]:
                        name = edge["node"]["name"]
                        color = edge["node"]["color"] or "#10b981"
                        if name not in lang_totals:
                            lang_totals[name] = [color, 0]
                        lang_totals[name][1] += edge["size"]
                total_bytes = sum(v[1] for v in lang_totals.values())
                if total_bytes > 0:
                    sorted_langs = sorted(lang_totals.items(), key=lambda kv: kv[1][1], reverse=True)[:5]
                    langs_out = []
                    for name, (color, sz) in sorted_langs:
                        pct = round((sz / total_bytes) * 100.0, 1)
                        langs_out.append((name, color, max(pct, 0.1)))
                    data["languages"] = langs_out

                weeks = cc["contributionCalendar"]["weeks"]
                weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
                if len(weekly) >= 16:
                    data["weekly_counts"] = weekly[-16:]
                elif weekly:
                    data["weekly_counts"] = weekly
                return data
        except Exception as exc:
            print(f"[warn] GraphQL fetch failed, falling back to public REST API: {exc}")

    # Public REST fallback (works without token)
    try:
        req = Request(
            f"https://api.github.com/users/{USERNAME}",
            headers={"Accept": "application/vnd.github+json", "User-Agent": "arifular1f-profile-generator"},
        )
        with urlopen(req, timeout=20) as resp:
            pub = json.load(resp)
        data["public_repos"] = pub.get("public_repos", data["public_repos"])
        data["followers"] = pub.get("followers", data["followers"])
        data["following"] = pub.get("following", data["following"])
        if pub.get("created_at"):
            data["created_at"] = pub["created_at"][:7]
    except URLError as exc:
        print(f"[warn] Public REST fetch failed, using cached defaults: {exc}")

    return data


def save_svg(filename: str, width: int, height: int, title: str, content: str) -> None:
    doc = (
        f'<svg xmlns="{NS}" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" fill="none" role="img">\n'
        f"  <title>{escape(title)}</title>\n"
        f"{content}\n"
        f"</svg>\n"
    )
    # Validate strict XML & GitHub safety
    ET.fromstring(doc)
    assert "<script" not in doc.lower(), f"Forbidden <script> in {filename}"
    assert "foreignobject" not in doc.lower(), f"Forbidden <foreignObject> in {filename}"
    out = ASSETS / filename
    out.write_text(doc, encoding="utf-8")
    print(f"  [ok] {filename} ({width}x{height})")


def corner_brackets(w: int, h: int, pad: int = 12, size: int = 16, color: str = "#00ff9d", opacity: float = 0.55) -> str:
    x1, y1, x2, y2 = pad, pad, w - pad, h - pad
    return (
        f'<g stroke="{color}" stroke-width="1.6" stroke-linecap="round" opacity="{opacity}">'
        f'<path d="M{x1} {y1+size}V{y1}H{x1+size}"/>'
        f'<path d="M{x2-size} {y1}H{x2}V{y1+size}"/>'
        f'<path d="M{x1} {y2-size}V{y2}H{x1+size}"/>'
        f'<path d="M{x2-size} {y2}H{x2}V{y2-size}"/>'
        f"</g>"
    )


# ─────────────────────────────────────────────────────────────────────────────
# 1. HERO BANNER (DESKTOP & MOBILE)
# ─────────────────────────────────────────────────────────────────────────────
def build_hero_desktop() -> None:
    w, h = 960, 316
    body = f"""  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="960" y2="316" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#04070b"/>
      <stop offset="52%" stop-color="#071018"/>
      <stop offset="100%" stop-color="#051315"/>
    </linearGradient>
    <linearGradient id="borderGrad" x1="0" y1="0" x2="960" y2="316" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00ff9d" stop-opacity="0.55"/>
      <stop offset="45%" stop-color="#1e293b" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.55"/>
    </linearGradient>
    <linearGradient id="nameGrad" x1="0" y1="0" x2="460" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="65%" stop-color="#e2f8ef"/>
      <stop offset="100%" stop-color="#6ee7b7"/>
    </linearGradient>
    <linearGradient id="proGrad" x1="0" y1="0" x2="120" y2="30" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#1e1b0f"/>
      <stop offset="50%" stop-color="#2c230d"/>
      <stop offset="100%" stop-color="#171612"/>
    </linearGradient>
    <linearGradient id="proBorder" x1="0" y1="0" x2="120" y2="30" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#fbbf24"/>
      <stop offset="50%" stop-color="#fde68a"/>
      <stop offset="100%" stop-color="#f59e0b"/>
    </linearGradient>
    <linearGradient id="scanGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#00ff9d" stop-opacity="0"/>
      <stop offset="50%" stop-color="#00ff9d" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#00ff9d" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="glowEmerald" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#00ff9d" stop-opacity="0.22"/>
      <stop offset="60%" stop-color="#00ff9d" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#00ff9d" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowCyan" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.18"/>
      <stop offset="65%" stop-color="#38bdf8" stop-opacity="0.04"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dotGrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1" fill="#1e3a3a" opacity="0.55"/>
    </pattern>
    <clipPath id="cardClip">
      <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="20"/>
    </clipPath>
    <style>
      @keyframes pulseDot {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      @keyframes pulseRing {{
        0% {{ opacity: 0.7; transform: scale(1); }}
        100% {{ opacity: 0; transform: scale(2.2); }}
      }}
      @keyframes scanMove {{
        0% {{ transform: translateY(-40px); }}
        100% {{ transform: translateY(330px); }}
      }}
      @keyframes blinkCursor {{
        0%, 49% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
      }}
      @keyframes spinSlow {{
        from {{ transform: rotate(0deg); }}
        to {{ transform: rotate(360deg); }}
      }}
      @keyframes spinRev {{
        from {{ transform: rotate(360deg); }}
        to {{ transform: rotate(0deg); }}
      }}
      .dot-live {{ animation: pulseDot 2.2s ease-in-out infinite; }}
      .ring-live {{ transform-origin: 54px 41px; animation: pulseRing 2.2s ease-out infinite; }}
      .scan-bar {{ animation: scanMove 6.5s linear infinite; }}
      .cursor {{ animation: blinkCursor 1.1s steps(1) infinite; }}
      .hud-spin {{ transform-origin: 790px 168px; animation: spinSlow 24s linear infinite; }}
      .hud-spin-rev {{ transform-origin: 790px 168px; animation: spinRev 18s linear infinite; }}
    </style>
  </defs>

  <g clip-path="url(#cardClip)">
    <rect width="{w}" height="{h}" fill="url(#bg)"/>
    <rect width="{w}" height="{h}" fill="url(#dotGrid)" opacity="0.55"/>
    <ellipse cx="180" cy="40" rx="280" ry="150" fill="url(#glowEmerald)"/>
    <ellipse cx="810" cy="175" rx="220" ry="170" fill="url(#glowCyan)"/>
    <ellipse cx="785" cy="165" rx="145" ry="145" fill="url(#glowEmerald)"/>

    <!-- Subtle cyber perspective lines on right -->
    <g stroke="#0e292d" stroke-width="1" opacity="0.55">
      <path d="M620 0V316M680 0V316M740 0V316M800 0V316M860 0V316M920 0V316"/>
      <path d="M600 64H960M600 128H960M600 192H960M600 256H960"/>
    </g>

    <!-- Animated scanning cyber line -->
    <rect class="scan-bar" x="0" y="0" width="{w}" height="38" fill="url(#scanGrad)"/>
  </g>

  <!-- Main border & HUD corner brackets -->
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="20" stroke="url(#borderGrad)" stroke-width="1.4"/>
  {corner_brackets(w, h, 14, 14, "#00ff9d", 0.65)}

  <!-- Top status strip -->
  <rect x="38" y="26" width="280" height="30" rx="15" fill="#081c17" stroke="#134e3a" stroke-width="1"/>
  <circle class="ring-live" cx="54" cy="41" r="4.5" fill="none" stroke="#00ff9d" stroke-width="1.2"/>
  <circle class="dot-live" cx="54" cy="41" r="4" fill="#00ff9d"/>
  <text x="68" y="45" fill="#6ee7b7" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" letter-spacing="0.8">ONLINE // SHIPPING SMART TOOLS</text>

  <!-- GitHub PRO holographic badge -->
  <rect x="788" y="26" width="132" height="30" rx="15" fill="url(#proGrad)" stroke="url(#proBorder)" stroke-width="1.2"/>
  <path d="M808 34.5l1.9 3.9 4.3.6-3.1 3 .7 4.3-3.8-2-3.8 2 .7-4.3-3.1-3 4.3-.6z" fill="#fbbf24"/>
  <text x="822" y="45" fill="#fde68a" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" letter-spacing="1.1">GITHUB PRO</text>

  <!-- Hero Identity -->
  <text x="40" y="88" fill="#38bdf8" font-family="{FONT_MONO}" font-size="12" font-weight="600" letter-spacing="2.4">// OPERATOR PROFILE · SYS.2026</text>
  <text x="38" y="144" fill="url(#nameGrad)" font-family="{FONT_SANS}" font-size="52" font-weight="800" letter-spacing="-0.8">{DISPLAY_NAME}</text>

  <!-- Handle + Verified Domain Pills -->
  <rect x="40" y="162" width="132" height="28" rx="8" fill="#0d1722" stroke="#1e2d3d" stroke-width="1"/>
  <text x="54" y="180" fill="#cbd5e1" font-family="{FONT_MONO}" font-size="13" font-weight="600">@arifular1f</text>

  <rect x="182" y="162" width="176" height="28" rx="8" fill="#07221b" stroke="#0f6b4b" stroke-width="1"/>
  <circle cx="198" cy="176" r="3.5" fill="#00ff9d"/>
  <text x="210" y="180" fill="#6ee7b7" font-family="{FONT_MONO}" font-size="13" font-weight="700">{WEBSITE_DISPLAY}</text>

  <rect x="368" y="162" width="166" height="28" rx="8" fill="#0d1722" stroke="#1e2d3d" stroke-width="1"/>
  <text x="382" y="180" fill="#94a3b8" font-family="{FONT_MONO}" font-size="12" font-weight="600">iOS · Android · Sec</text>

  <!-- Tagline -->
  <text x="40" y="220" fill="#cbd5e1" font-family="{FONT_SANS}" font-size="16.5" font-weight="500">iOS &amp; Android Developer  ·  Cybersecurity Researcher  ·  Automation</text>

  <!-- Bottom Terminal Command Bar -->
  <rect x="38" y="242" width="585" height="40" rx="10" fill="#050a10" stroke="#162736" stroke-width="1"/>
  <text x="54" y="267" fill="#00ff9d" font-family="{FONT_MONO}" font-size="13" font-weight="700">❯</text>
  <text x="72" y="267" fill="#94a3b8" font-family="{FONT_MONO}" font-size="12.5">open</text>
  <text x="110" y="267" fill="#38bdf8" font-family="{FONT_MONO}" font-size="12.5" font-weight="600">{WEBSITE_URL}</text>
  <text x="304" y="267" fill="#475569" font-family="{FONT_MONO}" font-size="12.5"># Red Team · Open Source · Mobile</text>
  <rect class="cursor" x="552" y="254" width="8" height="16" rx="1.5" fill="#00ff9d"/>

  <!-- Right Side Animated Cyber Core HUD Emblem (centered at 790, 168) -->
  <g>
    <!-- Outer rotating dashed HUD ring -->
    <g class="hud-spin">
      <circle cx="790" cy="168" r="88" stroke="#00ff9d" stroke-width="1.2" stroke-dasharray="14 10 4 10" opacity="0.45"/>
      <circle cx="790" cy="80" r="3.5" fill="#00ff9d"/>
      <circle cx="790" cy="256" r="3" fill="#38bdf8"/>
    </g>
    <!-- Inner counter-rotating ring -->
    <g class="hud-spin-rev">
      <circle cx="790" cy="168" r="68" stroke="#38bdf8" stroke-width="1.4" stroke-dasharray="28 14 8 14" opacity="0.55"/>
      <circle cx="858" cy="168" r="3" fill="#fbbf24"/>
    </g>
    <!-- Static cyber hexagon core -->
    <polygon points="790,116 835,142 835,194 790,220 745,194 745,142" fill="#07151a" stroke="#00ff9d" stroke-width="1.8" opacity="0.95"/>
    <polygon points="790,126 826,147 826,189 790,210 754,189 754,147" fill="#040c10" stroke="#1e4940" stroke-width="1"/>
    <!-- Code + Shield glyph inside hex -->
    <path d="M776 156l-12 12 12 12M804 156l12 12-12 12M794 151l-8 34" stroke="#00ff9d" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
    <!-- Telemetry coordinate micro-labels -->
    <text x="735" y="282" fill="#475569" font-family="{FONT_MONO}" font-size="10" letter-spacing="1.5">NODE // ARIFULAR1F</text>
  </g>"""
    save_svg("hero-banner.svg", w, h, "Maruf Khan (@arifular1f) — Cyber Obsidian Developer Profile", body)


def build_hero_mobile() -> None:
    w, h = 400, 326
    body = f"""  <defs>
    <linearGradient id="mbg" x1="0" y1="0" x2="400" y2="326" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#04070b"/>
      <stop offset="55%" stop-color="#071018"/>
      <stop offset="100%" stop-color="#051315"/>
    </linearGradient>
    <linearGradient id="mborder" x1="0" y1="0" x2="400" y2="326" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00ff9d" stop-opacity="0.6"/>
      <stop offset="50%" stop-color="#1e293b" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.55"/>
    </linearGradient>
    <linearGradient id="mname" x1="0" y1="0" x2="320" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="65%" stop-color="#e2f8ef"/>
      <stop offset="100%" stop-color="#6ee7b7"/>
    </linearGradient>
    <radialGradient id="mglow" cx="50%" cy="20%" r="60%">
      <stop offset="0%" stop-color="#00ff9d" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#00ff9d" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="mscan" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#00ff9d" stop-opacity="0"/>
      <stop offset="50%" stop-color="#00ff9d" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#00ff9d" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="mclip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18"/></clipPath>
    <style>
      @keyframes mPulse {{ 0%,100% {{ opacity:1; }} 50% {{ opacity:.35; }} }}
      @keyframes mScan {{ 0% {{ transform:translateY(-35px); }} 100% {{ transform:translateY(340px); }} }}
      @keyframes mBlink {{ 0%,49% {{ opacity:1; }} 50%,100% {{ opacity:0; }} }}
      .mpulse {{ animation:mPulse 2.2s ease-in-out infinite; }}
      .mscan {{ animation:mScan 6s linear infinite; }}
      .mblink {{ animation:mBlink 1.1s steps(1) infinite; }}
    </style>
  </defs>
  <g clip-path="url(#mclip)">
    <rect width="{w}" height="{h}" fill="url(#mbg)"/>
    <rect width="{w}" height="{h}" fill="url(#mglow)"/>
    <rect class="mscan" x="0" y="0" width="{w}" height="34" fill="url(#mscan)"/>
  </g>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" stroke="url(#mborder)" stroke-width="1.4"/>
  {corner_brackets(w, h, 10, 12, "#00ff9d", 0.65)}

  <!-- Top Pills -->
  <rect x="22" y="22" width="154" height="26" rx="13" fill="#081c17" stroke="#134e3a" stroke-width="1"/>
  <circle class="mpulse" cx="36" cy="35" r="3.8" fill="#00ff9d"/>
  <text x="48" y="39" fill="#6ee7b7" font-family="{FONT_MONO}" font-size="10.5" font-weight="700">ONLINE // PRO</text>

  <rect x="284" y="22" width="94" height="26" rx="13" fill="#231c0b" stroke="#fbbf24" stroke-width="1"/>
  <text x="331" y="39" text-anchor="middle" fill="#fde68a" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" letter-spacing="0.8">★ PRO</text>

  <!-- Identity -->
  <text x="24" y="76" fill="#38bdf8" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" letter-spacing="1.8">// OPERATOR · SYS.2026</text>
  <text x="22" y="122" fill="url(#mname)" font-family="{FONT_SANS}" font-size="38" font-weight="800" letter-spacing="-0.6">{DISPLAY_NAME}</text>

  <!-- Handle & Domain -->
  <rect x="24" y="138" width="114" height="26" rx="7" fill="#0d1722" stroke="#1e2d3d"/>
  <text x="36" y="155" fill="#cbd5e1" font-family="{FONT_MONO}" font-size="11.5" font-weight="600">@arifular1f</text>

  <rect x="146" y="138" width="152" height="26" rx="7" fill="#07221b" stroke="#0f6b4b"/>
  <circle cx="160" cy="151" r="3.2" fill="#00ff9d"/>
  <text x="171" y="155" fill="#6ee7b7" font-family="{FONT_MONO}" font-size="11.5" font-weight="700">{WEBSITE_DISPLAY}</text>

  <!-- Roles -->
  <text x="24" y="194" fill="#e2e8f0" font-family="{FONT_SANS}" font-size="14.5" font-weight="600">iOS &amp; Android Developer</text>
  <text x="24" y="216" fill="#94a3b8" font-family="{FONT_SANS}" font-size="13.5" font-weight="500">Cybersecurity Researcher · Red Team</text>
  <text x="24" y="238" fill="#94a3b8" font-family="{FONT_SANS}" font-size="13.5" font-weight="500">Automation &amp; Open Source Builder</text>

  <!-- Terminal Bar -->
  <rect x="22" y="260" width="356" height="40" rx="10" fill="#050a10" stroke="#162736"/>
  <text x="36" y="284" fill="#00ff9d" font-family="{FONT_MONO}" font-size="12" font-weight="700">❯</text>
  <text x="52" y="284" fill="#38bdf8" font-family="{FONT_MONO}" font-size="12" font-weight="600">{WEBSITE_URL}</text>
  <rect class="mblink" x="220" y="272" width="7" height="14" rx="1.5" fill="#00ff9d"/>"""
    save_svg("hero-banner-mobile.svg", w, h, "Maruf Khan (@arifular1f) — Mobile Hero", body)


# ─────────────────────────────────────────────────────────────────────────────
# 2. CLICKABLE ACTION PILLS
# ─────────────────────────────────────────────────────────────────────────────
def build_nav_pills() -> None:
    pills = [
        ("nav-website.svg", "arifular1f.xyz", "#07261e", "#00ff9d", "#6ee7b7", "#00ff9d", 172),
        ("nav-repos.svg", "Repositories", "#0c141f", "#1e3a5f", "#e2e8f0", "#38bdf8", 156),
        ("nav-marufyt.svg", "MarufYT · iOS", "#0c141f", "#1e3a5f", "#e2e8f0", "#a78bfa", 162),
        ("nav-android.svg", "MarufYT · Android", "#0c141f", "#1e3a5f", "#e2e8f0", "#fbbf24", 184),
    ]
    for fname, label, bg, border, fg, dot, w in pills:
        h = 38
        body = (
            f'  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="19" fill="{bg}" stroke="{border}" stroke-width="1.2"/>\n'
            f'  <circle cx="20" cy="19" r="4.2" fill="{dot}"/>\n'
            f'  <text x="34" y="23.5" fill="{fg}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="0.3">{escape(label)}</text>'
        )
        save_svg(fname, w, h, label, body)


# ─────────────────────────────────────────────────────────────────────────────
# 3. TERMINAL HUD + CAPABILITIES TELEMETRY (DESKTOP & MOBILE)
# ─────────────────────────────────────────────────────────────────────────────
def build_terminal_hud_desktop() -> None:
    w, h = 960, 326
    bars = [
        ("iOS & Native UI Engineering", "Swift · SwiftUI · Objective-C++ · Liquid Glass", 94, "#00ff9d", "#064e3b"),
        ("Android & APK Research Tooling", "Java · Python · Device Companion Systems", 86, "#38bdf8", "#0c4a6e"),
        ("Cybersecurity & Red Team R&D", "AppSec · Reverse Engineering · Pentesting", 90, "#a78bfa", "#3b0764"),
        ("Automation & Cloud CI/CD", "GitHub Actions · macOS IPA · Linux & Docker", 92, "#fbbf24", "#451a03"),
    ]
    bars_svg = []
    by = 86
    for label, sub, pct, col, track in bars:
        bar_w = int(346 * pct / 100)
        bars_svg.append(
            f'  <text x="562" y="{by}" fill="#f1f5f9" font-family="{FONT_SANS}" font-size="13.5" font-weight="600">{escape(label)}</text>\n'
            f'  <text x="908" y="{by}" text-anchor="end" fill="{col}" font-family="{FONT_MONO}" font-size="11.5" font-weight="700">{pct}%</text>\n'
            f'  <text x="562" y="{by+16}" fill="#64748b" font-family="{FONT_MONO}" font-size="10.5">{escape(sub)}</text>\n'
            f'  <rect x="562" y="{by+24}" width="346" height="7" rx="3.5" fill="#111b26"/>\n'
            f'  <rect x="562" y="{by+24}" width="{bar_w}" height="7" rx="3.5" fill="{col}" opacity="0.92"/>'
        )
        by += 56

    body = f"""  <defs>
    <linearGradient id="tbg" x1="0" y1="0" x2="960" y2="326" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#060a10"/>
      <stop offset="100%" stop-color="#0a121c"/>
    </linearGradient>
    <linearGradient id="tborder" x1="0" y1="0" x2="960" y2="326" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#1e293b"/>
      <stop offset="50%" stop-color="#00ff9d" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#1e293b"/>
    </linearGradient>
  </defs>

  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="url(#tbg)" stroke="url(#tborder)" stroke-width="1.2"/>

  <!-- Left Window: Obsidian Terminal -->
  <rect x="20" y="20" width="504" height="286" rx="13" fill="#05080d" stroke="#162230" stroke-width="1"/>
  <path d="M20 33a13 13 0 0 1 13-13h478a13 13 0 0 1 13 13v22H20V33z" fill="#0b121b"/>
  <line x1="20" y1="55" x2="524" y2="55" stroke="#162230" stroke-width="1"/>
  <circle cx="40" cy="37.5" r="5" fill="#ff5f56"/>
  <circle cx="58" cy="37.5" r="5" fill="#ffbd2e"/>
  <circle cx="76" cy="37.5" r="5" fill="#27c93f"/>
  <text x="272" y="41.5" text-anchor="middle" fill="#64748b" font-family="{FONT_MONO}" font-size="11.5" font-weight="600">maruf@arifular1f — zsh — profile.json</text>

  <!-- Terminal Body -->
  <text x="38" y="82" fill="#00ff9d" font-family="{FONT_MONO}" font-size="12" font-weight="700">❯ cat operator.config.json</text>
  <text x="38" y="106" fill="#475569" font-family="{FONT_MONO}" font-size="12">{{</text>

  <text x="54" y="128" fill="#38bdf8" font-family="{FONT_MONO}" font-size="12">"name"</text>
  <text x="148" y="128" fill="#64748b" font-family="{FONT_MONO}" font-size="12">:</text>
  <text x="162" y="128" fill="#e2e8f0" font-family="{FONT_MONO}" font-size="12">"Maruf Khan (@arifular1f)",</text>

  <text x="54" y="150" fill="#38bdf8" font-family="{FONT_MONO}" font-size="12">"website"</text>
  <text x="148" y="150" fill="#64748b" font-family="{FONT_MONO}" font-size="12">:</text>
  <text x="162" y="150" fill="#6ee7b7" font-family="{FONT_MONO}" font-size="12" font-weight="700">"https://arifular1f.xyz",</text>

  <text x="54" y="172" fill="#38bdf8" font-family="{FONT_MONO}" font-size="12">"mobile"</text>
  <text x="148" y="172" fill="#64748b" font-family="{FONT_MONO}" font-size="12">:</text>
  <text x="162" y="172" fill="#fde68a" font-family="{FONT_MONO}" font-size="12">["iOS / SwiftUI", "Obj-C++", "Android"],</text>

  <text x="54" y="194" fill="#38bdf8" font-family="{FONT_MONO}" font-size="12">"security"</text>
  <text x="148" y="194" fill="#64748b" font-family="{FONT_MONO}" font-size="12">:</text>
  <text x="162" y="194" fill="#c4b5fd" font-family="{FONT_MONO}" font-size="12">["AppSec", "Reverse Eng", "Red Team"],</text>

  <text x="54" y="216" fill="#38bdf8" font-family="{FONT_MONO}" font-size="12">"systems"</text>
  <text x="148" y="216" fill="#64748b" font-family="{FONT_MONO}" font-size="12">:</text>
  <text x="162" y="216" fill="#e2e8f0" font-family="{FONT_MONO}" font-size="12">["Linux", "Docker", "Private DNS", "CI"],</text>

  <text x="54" y="238" fill="#38bdf8" font-family="{FONT_MONO}" font-size="12">"mission"</text>
  <text x="148" y="238" fill="#64748b" font-family="{FONT_MONO}" font-size="12">:</text>
  <text x="162" y="238" fill="#e2e8f0" font-family="{FONT_MONO}" font-size="12">"Building smart digital tools.",</text>

  <text x="54" y="260" fill="#38bdf8" font-family="{FONT_MONO}" font-size="12">"tier"</text>
  <text x="148" y="260" fill="#64748b" font-family="{FONT_MONO}" font-size="12">:</text>
  <text x="162" y="260" fill="#fbbf24" font-family="{FONT_MONO}" font-size="12" font-weight="700">"GitHub PRO · Open Source"</text>

  <text x="38" y="282" fill="#475569" font-family="{FONT_MONO}" font-size="12">}}</text>

  <!-- Right Panel: Core Capabilities Telemetry -->
  <rect x="542" y="20" width="398" height="286" rx="13" fill="#070d15" stroke="#162230" stroke-width="1"/>
  <text x="562" y="48" fill="#00ff9d" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" letter-spacing="1.6">// CORE FOCUS TELEMETRY</text>
  <line x1="562" y1="60" x2="908" y2="60" stroke="#162230" stroke-width="1"/>
{chr(10).join(bars_svg)}"""
    save_svg("terminal-hud.svg", w, h, "Maruf Khan — Operator Terminal & Core Telemetry", body)


def build_terminal_hud_mobile() -> None:
    w, h = 400, 496
    bars = [
        ("iOS & Native UI Engineering", 94, "#00ff9d"),
        ("Android & APK Research Tooling", 86, "#38bdf8"),
        ("Cybersecurity & Red Team R&D", 90, "#a78bfa"),
        ("Automation & Cloud CI/CD", 92, "#fbbf24"),
    ]
    bars_svg = []
    by = 324
    for label, pct, col in bars:
        bw = int(344 * pct / 100)
        bars_svg.append(
            f'  <text x="28" y="{by}" fill="#f1f5f9" font-family="{FONT_SANS}" font-size="12.5" font-weight="600">{escape(label)}</text>\n'
            f'  <text x="372" y="{by}" text-anchor="end" fill="{col}" font-family="{FONT_MONO}" font-size="11" font-weight="700">{pct}%</text>\n'
            f'  <rect x="28" y="{by+10}" width="344" height="6.5" rx="3.25" fill="#111b26"/>\n'
            f'  <rect x="28" y="{by+10}" width="{bw}" height="6.5" rx="3.25" fill="{col}"/>'
        )
        by += 40

    body = f"""  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="#060a10" stroke="#1e2d3d" stroke-width="1.2"/>
  <rect x="14" y="14" width="372" height="248" rx="12" fill="#05080d" stroke="#162230"/>
  <path d="M14 26a12 12 0 0 1 12-12h348a12 12 0 0 1 12 12v20H14V26z" fill="#0b121b"/>
  <circle cx="32" cy="30" r="4.5" fill="#ff5f56"/>
  <circle cx="48" cy="30" r="4.5" fill="#ffbd2e"/>
  <circle cx="64" cy="30" r="4.5" fill="#27c93f"/>
  <text x="220" y="34" text-anchor="middle" fill="#64748b" font-family="{FONT_MONO}" font-size="10.5">maruf@arifular1f — zsh</text>

  <text x="28" y="70" fill="#00ff9d" font-family="{FONT_MONO}" font-size="11" font-weight="700">❯ cat operator.config.json</text>
  <text x="28" y="96" fill="#38bdf8" font-family="{FONT_MONO}" font-size="11">"name":</text>
  <text x="108" y="96" fill="#e2e8f0" font-family="{FONT_MONO}" font-size="11">"Maruf Khan (@arifular1f)"</text>
  <text x="28" y="120" fill="#38bdf8" font-family="{FONT_MONO}" font-size="11">"site":</text>
  <text x="108" y="120" fill="#6ee7b7" font-family="{FONT_MONO}" font-size="11" font-weight="700">"https://arifular1f.xyz"</text>
  <text x="28" y="144" fill="#38bdf8" font-family="{FONT_MONO}" font-size="11">"mobile":</text>
  <text x="108" y="144" fill="#fde68a" font-family="{FONT_MONO}" font-size="11">["iOS","SwiftUI","Android"]</text>
  <text x="28" y="168" fill="#38bdf8" font-family="{FONT_MONO}" font-size="11">"sec":</text>
  <text x="108" y="168" fill="#c4b5fd" font-family="{FONT_MONO}" font-size="11">["AppSec","RE","RedTeam"]</text>
  <text x="28" y="192" fill="#38bdf8" font-family="{FONT_MONO}" font-size="11">"infra":</text>
  <text x="108" y="192" fill="#e2e8f0" font-family="{FONT_MONO}" font-size="11">["Linux","Docker","DNS"]</text>
  <text x="28" y="216" fill="#38bdf8" font-family="{FONT_MONO}" font-size="11">"tier":</text>
  <text x="108" y="216" fill="#fbbf24" font-family="{FONT_MONO}" font-size="11" font-weight="700">"GitHub PRO · OSS"</text>
  <text x="28" y="244" fill="#64748b" font-family="{FONT_MONO}" font-size="10.5">// Building smart digital tools.</text>

  <text x="28" y="294" fill="#00ff9d" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="1.4">// CORE FOCUS TELEMETRY</text>
  <line x1="28" y1="304" x2="372" y2="304" stroke="#162230"/>
{chr(10).join(bars_svg)}"""
    save_svg("terminal-hud-mobile.svg", w, h, "Maruf Khan — Mobile Terminal & Telemetry", body)


# ─────────────────────────────────────────────────────────────────────────────
# 4. CLICKABLE BENTO PROJECT CARDS
# ─────────────────────────────────────────────────────────────────────────────
def build_project_cards(data: dict) -> None:
    cards = [
        {
            "file": "card-marufyt.svg",
            "title": "MarufYT",
            "badge": "OPEN SOURCE · iOS",
            "subtitle": "Rootless YouTube Enhancement · Liquid Glass UI",
            "line1": "Ad blocking, SponsorBlock, downloads & background",
            "line2": "playback engineered natively for rootless iOS.",
            "accent": "#00ff9d",
            "badge_bg": "#07251d",
            "tags": ["Objective-C++", "Theos", "Rootless", f"Forks: {data['marufyt_forks']}"],
        },
        {
            "file": "card-marufyt-android.svg",
            "title": "MarufYT-Android",
            "badge": "OPEN SOURCE · ANDROID",
            "subtitle": "Android Companion & APK Research Tooling",
            "line1": "Source-available Android settings companion and",
            "line2": "modular APK inspection tooling for developers.",
            "accent": "#38bdf8",
            "badge_bg": "#082032",
            "tags": ["Python", "Java", "Android", "Tooling"],
        },
        {
            "file": "card-maruf-studio.svg",
            "title": "Maruf Studio 2.0",
            "badge": "FLAGSHIP · SWIFTUI",
            "subtitle": "Personal Native iOS Application Architecture",
            "line1": "Custom themes, modular tabs, OAuth account flow,",
            "line2": "local media engine & automated unsigned IPA CI.",
            "accent": "#a78bfa",
            "badge_bg": "#1c1330",
            "tags": ["SwiftUI", "Swift", "OAuth", "iOS"],
        },
        {
            "file": "card-ipa-builder.svg",
            "title": "iOS IPA Builder",
            "badge": "AUTOMATION · CI/CD",
            "subtitle": "Windows-Friendly Cloud macOS Build Engine",
            "line1": "XcodeGen project synthesis on GitHub macOS runners",
            "line2": "with unsigned IPA packaging & SHA-256 verification.",
            "accent": "#fbbf24",
            "badge_bg": "#261b08",
            "tags": ["Swift", "GitHub Actions", "XcodeGen", "SHA-256"],
        },
    ]
    w, h = 472, 186
    for c in cards:
        badge_w = len(c["badge"]) * 6.9 + 24
        bx = w - 22 - badge_w
        tags_svg = []
        tx = 22
        for tag in c["tags"]:
            tw = len(tag) * 6.8 + 20
            tags_svg.append(
                f'  <rect x="{tx}" y="142" width="{tw:.0f}" height="24" rx="6" fill="#0d1621" stroke="#1e2d3d" stroke-width="1"/>\n'
                f'  <text x="{tx + tw/2:.1f}" y="158" text-anchor="middle" fill="#cbd5e1" font-family="{FONT_MONO}" font-size="10.5" font-weight="600">{escape(tag)}</text>'
            )
            tx += tw + 8

        body = f"""  <defs>
    <linearGradient id="cbg" x1="0" y1="0" x2="{w}" y2="{h}" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#070c12"/>
      <stop offset="100%" stop-color="#0c1520"/>
    </linearGradient>
    <linearGradient id="topAccent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0.05"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="url(#cbg)" stroke="#1b2938" stroke-width="1.2"/>
  <rect x="20" y="1" width="160" height="2.4" rx="1.2" fill="url(#topAccent)"/>

  <!-- Title + Badge -->
  <circle cx="30" cy="36" r="4.5" fill="{c['accent']}"/>
  <text x="44" y="41" fill="#f8fafc" font-family="{FONT_SANS}" font-size="20" font-weight="700">{escape(c['title'])}</text>
  <rect x="{bx:.0f}" y="23" width="{badge_w:.0f}" height="24" rx="12" fill="{c['badge_bg']}" stroke="{c['accent']}" stroke-opacity="0.55" stroke-width="1"/>
  <text x="{bx + badge_w/2:.1f}" y="38.5" text-anchor="middle" fill="{c['accent']}" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" letter-spacing="0.6">{escape(c['badge'])}</text>

  <!-- Subtitle & Description -->
  <text x="22" y="68" fill="{c['accent']}" font-family="{FONT_SANS}" font-size="13" font-weight="600" opacity="0.92">{escape(c['subtitle'])}</text>
  <text x="22" y="96" fill="#94a3b8" font-family="{FONT_SANS}" font-size="13">{escape(c['line1'])}</text>
  <text x="22" y="116" fill="#94a3b8" font-family="{FONT_SANS}" font-size="13">{escape(c['line2'])}</text>

  <!-- Tags -->
{chr(10).join(tags_svg)}"""
        save_svg(c["file"], w, h, f"{c['title']} — {c['subtitle']}", body)

    # Full-width R&D Banner (Desktop + Mobile)
    w_rd, h_rd = 960, 108
    body_rd = f"""  <defs>
    <linearGradient id="rdbg" x1="0" y1="0" x2="960" y2="108" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#070c12"/>
      <stop offset="50%" stop-color="#0d1120"/>
      <stop offset="100%" stop-color="#071217"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="{w_rd-2}" height="{h_rd-2}" rx="16" fill="url(#rdbg)" stroke="#232c45" stroke-width="1.2"/>
  <rect x="1" y="20" width="3.5" height="68" rx="1.75" fill="#a78bfa"/>
  <rect x="26" y="20" width="142" height="22" rx="11" fill="#1d1433" stroke="#a78bfa" stroke-opacity="0.55"/>
  <text x="97" y="34.5" text-anchor="middle" fill="#c4b5fd" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="0.8">ONGOING R&amp;D LAB</text>
  <text x="182" y="35.5" fill="#f8fafc" font-family="{FONT_SANS}" font-size="16" font-weight="700">Private DNS Infrastructure  ·  Android Device Management  ·  Security Research</text>
  <text x="26" y="66" fill="#94a3b8" font-family="{FONT_SANS}" font-size="13.5">Continuous research in application reverse engineering, penetration testing, red team methodologies, and resilient DNS tooling.</text>
  <text x="26" y="88" fill="#64748b" font-family="{FONT_MONO}" font-size="11">Note: Operational configurations and private R&amp;D modules remain private · Portfolio overview at arifular1f.xyz</text>"""
    save_svg("card-rd-lab.svg", w_rd, h_rd, "Ongoing Security & Infrastructure R&D Lab", body_rd)

    wm_rd, hm_rd = 400, 148
    body_rd_m = f"""  <rect x="1" y="1" width="{wm_rd-2}" height="{hm_rd-2}" rx="16" fill="#080c14" stroke="#232c45" stroke-width="1.2"/>
  <rect x="20" y="16" width="136" height="22" rx="11" fill="#1d1433" stroke="#a78bfa" stroke-opacity="0.55"/>
  <text x="88" y="30.5" text-anchor="middle" fill="#c4b5fd" font-family="{FONT_MONO}" font-size="9.5" font-weight="700">ONGOING R&amp;D LAB</text>
  <text x="20" y="62" fill="#f8fafc" font-family="{FONT_SANS}" font-size="15" font-weight="700">DNS, Android &amp; Security R&amp;D</text>
  <text x="20" y="86" fill="#94a3b8" font-family="{FONT_SANS}" font-size="12.5">Private DNS infrastructure, Android device</text>
  <text x="20" y="104" fill="#94a3b8" font-family="{FONT_SANS}" font-size="12.5">tooling, reverse engineering &amp; red team ops.</text>
  <text x="20" y="130" fill="#6ee7b7" font-family="{FONT_MONO}" font-size="10.5">Overview → https://arifular1f.xyz</text>"""
    save_svg("card-rd-lab-mobile.svg", wm_rd, hm_rd, "Ongoing R&D Lab — Mobile", body_rd_m)


# ─────────────────────────────────────────────────────────────────────────────
# 5. TECH ARSENAL MATRIX (DESKTOP & MOBILE)
# ─────────────────────────────────────────────────────────────────────────────
TECH_GROUPS = [
    (
        "MOBILE & NATIVE",
        "#00ff9d",
        [
            ("Swift", "#f05138"),
            ("SwiftUI", "#38bdf8"),
            ("Objective-C++", "#6866fb"),
            ("iOS / Rootless", "#e2e8f0"),
            ("Android", "#3ddc84"),
            ("Java", "#f59e0b"),
            ("Dart / Flutter", "#38bdf8"),
        ],
    ),
    (
        "SECURITY & R&D",
        "#a78bfa",
        [
            ("Cybersecurity", "#00ff9d"),
            ("Penetration Testing", "#c084fc"),
            ("Reverse Engineering", "#f472b6"),
            ("Red Team Ops", "#fb7185"),
            ("Private DNS", "#38bdf8"),
            ("AppSec", "#34d399"),
        ],
    ),
    (
        "ENGINEERING & INFRA",
        "#38bdf8",
        [
            ("Python", "#fbbf24"),
            ("JavaScript", "#facc15"),
            ("Node.js", "#4ade80"),
            ("Shell / Bash", "#86efac"),
            ("Linux", "#e2e8f0"),
            ("Docker", "#38bdf8"),
            ("GitHub Actions", "#60a5fa"),
            ("Git", "#fb923c"),
        ],
    ),
]


def build_tech_arsenal_desktop() -> None:
    w, h = 960, 276
    rows = []
    ry = 76
    for group_name, accent, items in TECH_GROUPS:
        rows.append(
            f'  <rect x="28" y="{ry-11}" width="3.5" height="16" rx="1.75" fill="{accent}"/>\n'
            f'  <text x="40" y="{ry+1}" fill="{accent}" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="1.4">{escape(group_name)}</text>'
        )
        px = 28
        py = ry + 14
        for label, dot in items:
            pw = max(78, int(len(label) * 7.6 + 34))
            rows.append(
                f'  <rect x="{px}" y="{py}" width="{pw}" height="32" rx="9" fill="#0b131e" stroke="#1b2a3a" stroke-width="1"/>\n'
                f'  <circle cx="{px+14}" cy="{py+16}" r="3.8" fill="{dot}"/>\n'
                f'  <text x="{px+25}" y="{py+20.5}" fill="#e2e8f0" font-family="{FONT_SANS}" font-size="12.5" font-weight="600">{escape(label)}</text>'
            )
            px += pw + 10
        ry += 68

    body = f"""  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="#060b11" stroke="#1b2938" stroke-width="1.2"/>
  <text x="28" y="38" fill="#f8fafc" font-family="{FONT_SANS}" font-size="17" font-weight="700">Technical Arsenal &amp; Stack</text>
  <text x="932" y="38" text-anchor="end" fill="#64748b" font-family="{FONT_MONO}" font-size="11">MOBILE · OFFENSIVE SEC · AUTOMATION</text>
  <line x1="28" y1="52" x2="932" y2="52" stroke="#14202e" stroke-width="1"/>
{chr(10).join(rows)}"""
    save_svg("tech-arsenal.svg", w, h, "Maruf Khan — Technical Arsenal", body)


def build_tech_arsenal_mobile() -> None:
    w = 400
    rows = []
    y = 66
    for group_name, accent, items in TECH_GROUPS:
        rows.append(
            f'  <rect x="20" y="{y-10}" width="3" height="14" rx="1.5" fill="{accent}"/>\n'
            f'  <text x="30" y="{y+1}" fill="{accent}" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" letter-spacing="1.2">{escape(group_name)}</text>'
        )
        y += 14
        x = 20
        for label, dot in items:
            pw = max(72, int(len(label) * 7.2 + 30))
            if x + pw > w - 20:
                x = 20
                y += 36
            rows.append(
                f'  <rect x="{x}" y="{y}" width="{pw}" height="28" rx="8" fill="#0b131e" stroke="#1b2a3a"/>\n'
                f'  <circle cx="{x+12}" cy="{y+14}" r="3.4" fill="{dot}"/>\n'
                f'  <text x="{x+22}" y="{y+18}" fill="#e2e8f0" font-family="{FONT_SANS}" font-size="11.5" font-weight="600">{escape(label)}</text>'
            )
            x += pw + 8
        y += 48

    h = y + 6
    body = f"""  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="#060b11" stroke="#1b2938" stroke-width="1.2"/>
  <text x="20" y="34" fill="#f8fafc" font-family="{FONT_SANS}" font-size="16" font-weight="700">Technical Arsenal</text>
  <line x1="20" y1="46" x2="380" y2="46" stroke="#14202e"/>
{chr(10).join(rows)}"""
    save_svg("tech-arsenal-mobile.svg", w, h, "Maruf Khan — Technical Arsenal Mobile", body)


# ─────────────────────────────────────────────────────────────────────────────
# 6. LIVE GITHUB TELEMETRY & LANGUAGE ANALYTICS (DESKTOP & MOBILE)
# ─────────────────────────────────────────────────────────────────────────────
def sparkline_paths(counts: list[int], x0: float, y0: float, width: float, height: float) -> tuple[str, str, list[tuple[float, float]]]:
    n = max(len(counts), 2)
    mx = max(max(counts), 1)
    pts = []
    for i, val in enumerate(counts):
        px = x0 + (width * i / (n - 1))
        py = y0 + height - (val / mx) * (height - 8) - 4
        pts.append((px, py))
    line = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area = line + f" L {pts[-1][0]:.1f} {y0+height:.1f} L {pts[0][0]:.1f} {y0+height:.1f} Z"
    return line, area, pts


def build_telemetry_desktop(data: dict) -> None:
    w, h = 960, 290
    date_str = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d")

    metrics = [
        ("PUBLIC REPOS", str(data["public_repos"]), "#00ff9d"),
        ("CONTRIBUTIONS (12M)", str(data["total_contributions"]), "#38bdf8"),
        ("COMMITS SHIPPED", str(data["total_commits"]), "#a78bfa"),
        ("ACTIVE SINCE", str(data["created_at"]), "#fbbf24"),
    ]
    tiles = []
    for i, (label, val, col) in enumerate(metrics):
        tx = 28 + i * 228
        tiles.append(
            f'  <rect x="{tx}" y="66" width="214" height="82" rx="12" fill="#0a121c" stroke="#182636" stroke-width="1"/>\n'
            f'  <rect x="{tx+14}" y="66" width="44" height="2.4" rx="1.2" fill="{col}"/>\n'
            f'  <text x="{tx+16}" y="92" fill="#64748b" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" letter-spacing="1">{escape(label)}</text>\n'
            f'  <text x="{tx+16}" y="130" fill="#f8fafc" font-family="{FONT_SANS}" font-size="30" font-weight="800">{escape(val)}</text>'
        )

    # Stacked Language Bar (left half bottom)
    langs = data["languages"][:5]
    total_pct = sum(p for _, _, p in langs) or 100.0
    bar_x, bar_y, bar_w = 28, 196, 480
    segs = []
    legends = []
    cx = bar_x
    lx = bar_x
    ly = 230
    for idx, (name, col, pct) in enumerate(langs):
        sw = max(8.0, (pct / total_pct) * bar_w)
        if idx == len(langs) - 1:
            sw = max(6.0, bar_x + bar_w - cx)
        segs.append(f'  <rect x="{cx:.1f}" y="{bar_y}" width="{sw:.1f}" height="10" fill="{col}"/>')
        cx += sw

        item_txt = f"{name} {pct:.1f}%"
        iw = len(item_txt) * 6.8 + 20
        if lx + iw > bar_x + bar_w + 15:
            lx = bar_x
            ly += 22
        legends.append(
            f'  <circle cx="{lx+5}" cy="{ly-4}" r="4" fill="{col}"/>\n'
            f'  <text x="{lx+14}" y="{ly}" fill="#cbd5e1" font-family="{FONT_MONO}" font-size="11">{escape(item_txt)}</text>'
        )
        lx += iw + 10

    # Sparkline (right half bottom)
    s_line, s_area, pts = sparkline_paths(data["weekly_counts"], 546, 188, 376, 68)
    last_x, last_y = pts[-1]

    body = f"""  <defs>
    <clipPath id="langBarClip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="10" rx="5"/></clipPath>
    <linearGradient id="sparkFill" x1="0" y1="188" x2="0" y2="256" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00ff9d" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#00ff9d" stop-opacity="0.0"/>
    </linearGradient>
  </defs>

  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="#060b11" stroke="#1b2938" stroke-width="1.2"/>
  <text x="28" y="38" fill="#f8fafc" font-family="{FONT_SANS}" font-size="17" font-weight="700">Live GitHub Telemetry</text>
  <rect x="218" y="21" width="94" height="22" rx="11" fill="#07251d" stroke="#00ff9d" stroke-opacity="0.45"/>
  <text x="265" y="35.5" text-anchor="middle" fill="#6ee7b7" font-family="{FONT_MONO}" font-size="9.5" font-weight="700">AUTO-SYNC</text>
  <text x="932" y="38" text-anchor="end" fill="#64748b" font-family="{FONT_MONO}" font-size="11">UPDATED {date_str} · @{USERNAME}</text>
  <line x1="28" y1="52" x2="932" y2="52" stroke="#14202e"/>

{chr(10).join(tiles)}

  <!-- Language Composition -->
  <text x="28" y="182" fill="#94a3b8" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="1.2">LANGUAGE DISTRIBUTION (PUBLIC REPOS)</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="10" rx="5" fill="#111b26"/>
  <g clip-path="url(#langBarClip)">
{chr(10).join(segs)}
  </g>
{chr(10).join(legends)}

  <!-- Activity Pulse Sparkline -->
  <rect x="532" y="164" width="400" height="104" rx="12" fill="#0a121c" stroke="#182636"/>
  <text x="546" y="183" fill="#94a3b8" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" letter-spacing="1.1">CONTRIBUTION PULSE (RECENT WEEKS)</text>
  <g stroke="#1e2d3d" stroke-width="1" stroke-dasharray="3 4" opacity="0.65">
    <line x1="546" y1="205" x2="922" y2="205"/>
    <line x1="546" y1="230" x2="922" y2="230"/>
    <line x1="546" y1="255" x2="922" y2="255"/>
  </g>
  <path d="{s_area}" fill="url(#sparkFill)"/>
  <path d="{s_line}" stroke="#00ff9d" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
  <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="8" fill="#00ff9d" opacity="0.22"/>
  <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4" fill="#00ff9d"/>"""
    save_svg("github-telemetry.svg", w, h, "Live GitHub Telemetry for @arifular1f", body)


def build_telemetry_mobile(data: dict) -> None:
    w, h = 400, 392
    date_str = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d")
    metrics = [
        ("PUBLIC REPOS", str(data["public_repos"]), "#00ff9d", 20, 62),
        ("CONTRIBUTIONS", str(data["total_contributions"]), "#38bdf8", 206, 62),
        ("COMMITS", str(data["total_commits"]), "#a78bfa", 20, 142),
        ("ACTIVE SINCE", str(data["created_at"]), "#fbbf24", 206, 142),
    ]
    tiles = []
    for label, val, col, tx, ty in metrics:
        tiles.append(
            f'  <rect x="{tx}" y="{ty}" width="174" height="68" rx="11" fill="#0a121c" stroke="#182636"/>\n'
            f'  <rect x="{tx+12}" y="{ty}" width="36" height="2.2" rx="1.1" fill="{col}"/>\n'
            f'  <text x="{tx+14}" y="{ty+24}" fill="#64748b" font-family="{FONT_MONO}" font-size="9.5" font-weight="600">{escape(label)}</text>\n'
            f'  <text x="{tx+14}" y="{ty+53}" fill="#f8fafc" font-family="{FONT_SANS}" font-size="24" font-weight="800">{escape(val)}</text>'
        )

    langs = data["languages"][:4]
    total_pct = sum(p for _, _, p in langs) or 100.0
    segs = []
    cx = 20.0
    bw = 360.0
    legends = []
    ly = 278
    for idx, (name, col, pct) in enumerate(langs):
        sw = max(8.0, (pct / total_pct) * bw)
        if idx == len(langs) - 1:
            sw = max(6.0, 20 + bw - cx)
        segs.append(f'  <rect x="{cx:.1f}" y="246" width="{sw:.1f}" height="9" fill="{col}"/>')
        cx += sw
        lx = 20 if idx % 2 == 0 else 206
        if idx == 2:
            ly += 22
        legends.append(
            f'  <circle cx="{lx+5}" cy="{ly-4}" r="3.8" fill="{col}"/>\n'
            f'  <text x="{lx+14}" y="{ly}" fill="#cbd5e1" font-family="{FONT_MONO}" font-size="10.5">{escape(name)} {pct:.1f}%</text>'
        )

    s_line, s_area, pts = sparkline_paths(data["weekly_counts"], 26, 320, 348, 48)
    last_x, last_y = pts[-1]

    body = f"""  <defs>
    <clipPath id="mlangClip"><rect x="20" y="246" width="360" height="9" rx="4.5"/></clipPath>
    <linearGradient id="msparkFill" x1="0" y1="320" x2="0" y2="368" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00ff9d" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#00ff9d" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="#060b11" stroke="#1b2938" stroke-width="1.2"/>
  <text x="20" y="34" fill="#f8fafc" font-family="{FONT_SANS}" font-size="16" font-weight="700">Live GitHub Telemetry</text>
  <text x="380" y="34" text-anchor="end" fill="#64748b" font-family="{FONT_MONO}" font-size="10">{date_str}</text>
  <line x1="20" y1="46" x2="380" y2="46" stroke="#14202e"/>
{chr(10).join(tiles)}
  <text x="20" y="234" fill="#94a3b8" font-family="{FONT_MONO}" font-size="10" font-weight="700">LANGUAGE DISTRIBUTION</text>
  <rect x="20" y="246" width="360" height="9" rx="4.5" fill="#111b26"/>
  <g clip-path="url(#mlangClip)">
{chr(10).join(segs)}
  </g>
{chr(10).join(legends)}
  <path d="{s_area}" fill="url(#msparkFill)"/>
  <path d="{s_line}" stroke="#00ff9d" stroke-width="2" fill="none" stroke-linecap="round"/>
  <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="3.5" fill="#00ff9d"/>"""
    save_svg("github-telemetry-mobile.svg", w, h, "Live GitHub Telemetry Mobile", body)


# ─────────────────────────────────────────────────────────────────────────────
# 7. CYBER FOOTER BANNER (DESKTOP & MOBILE)
# ─────────────────────────────────────────────────────────────────────────────
def build_footer() -> None:
    w, h = 960, 92
    body = f"""  <defs>
    <linearGradient id="fbg" x1="0" y1="0" x2="960" y2="92" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#05090e"/>
      <stop offset="50%" stop-color="#08141c"/>
      <stop offset="100%" stop-color="#051314"/>
    </linearGradient>
    <linearGradient id="fline" x1="0" y1="0" x2="960" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00ff9d" stop-opacity="0"/>
      <stop offset="50%" stop-color="#00ff9d" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="url(#fbg)" stroke="#1a2938" stroke-width="1.2"/>
  <rect x="120" y="1" width="720" height="2" fill="url(#fline)"/>
  <text x="34" y="42" fill="#f8fafc" font-family="{FONT_SANS}" font-size="16" font-weight="700">Built with precision by Maruf Khan</text>
  <text x="34" y="65" fill="#64748b" font-family="{FONT_MONO}" font-size="11.5">iOS &amp; Android Engineering · Cybersecurity Research · Automation</text>
  <rect x="720" y="26" width="208" height="40" rx="20" fill="#07261e" stroke="#00ff9d" stroke-width="1.2"/>
  <circle cx="744" cy="46" r="4" fill="#00ff9d"/>
  <text x="758" y="50.5" fill="#6ee7b7" font-family="{FONT_MONO}" font-size="13" font-weight="700">{WEBSITE_DISPLAY} ↗</text>"""
    save_svg("footer-banner.svg", w, h, "Maruf Khan — arifular1f.xyz", body)

    wm, hm = 400, 108
    bodym = f"""  <rect x="1" y="1" width="{wm-2}" height="{hm-2}" rx="16" fill="#060c13" stroke="#1a2938" stroke-width="1.2"/>
  <text x="200" y="34" text-anchor="middle" fill="#f8fafc" font-family="{FONT_SANS}" font-size="14.5" font-weight="700">Built by Maruf Khan · @arifular1f</text>
  <rect x="96" y="50" width="208" height="36" rx="18" fill="#07261e" stroke="#00ff9d" stroke-width="1.2"/>
  <circle cx="118" cy="68" r="3.8" fill="#00ff9d"/>
  <text x="132" y="72.5" fill="#6ee7b7" font-family="{FONT_MONO}" font-size="12.5" font-weight="700">{WEBSITE_DISPLAY} ↗</text>"""
    save_svg("footer-banner-mobile.svg", wm, hm, "Maruf Khan — arifular1f.xyz Mobile", bodym)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    print("Fetching live GitHub profile telemetry...")
    data = fetch_github_data()
    print(f"Telemetry: repos={data['public_repos']} contribs={data['total_contributions']} commits={data['total_commits']}")
    build_hero_desktop()
    build_hero_mobile()
    build_nav_pills()
    build_terminal_hud_desktop()
    build_terminal_hud_mobile()
    build_project_cards(data)
    build_tech_arsenal_desktop()
    build_tech_arsenal_mobile()
    build_telemetry_desktop(data)
    build_telemetry_mobile(data)
    build_footer()
    print("All premium Cyber-Obsidian SVG assets generated successfully.")


if __name__ == "__main__":
    main()
