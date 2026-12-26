#!/usr/bin/env python3
"""Generate monochrome ink & slate profile metrics SVGs (dark & light)."""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USER", "zibranxo")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = Path(os.environ.get("OUT_DIR", "dist"))

GRAPHQL_URL = "https://api.github.com/graphql"

PROFILE_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
    repositories(
      ownerAffiliations: OWNER
      isFork: false
      privacy: PUBLIC
      first: 100
      orderBy: {field: UPDATED_AT, direction: DESC}
    ) {
      nodes {
        name
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
            }
          }
        }
      }
    }
  }
}
"""

PRS_QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    pullRequests(first: 100, after: $cursor, orderBy: {field: CREATED_AT, direction: DESC}) {
      pageInfo {
        hasNextPage
        endCursor
      }
      nodes {
        state
        repository {
          nameWithOwner
          isPrivate
          owner {
            login
          }
        }
      }
    }
  }
}
"""


def graphql(query: str, variables: dict) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "zibranxo-profile-metrics/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data and not data.get("data"):
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]


def compute_streaks(days: list[dict]) -> tuple[int, int]:
    """Return (current_streak, longest_streak) from ordered contribution days."""
    if not days:
        return 0, 0

    longest = 0
    running = 0
    for d in days:
        if d["contributionCount"] > 0:
            running += 1
            if running > longest:
                longest = running
        else:
            running = 0

    # Current streak: walk backwards; allow today to be 0 if yesterday had activity
    today_iso = date.today().isoformat()
    idx = len(days) - 1
    if days[idx]["date"] == today_iso and days[idx]["contributionCount"] == 0 and idx > 0:
        idx -= 1

    current = 0
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current += 1
        idx -= 1

    return current, longest


def fetch_external_prs(login: str) -> tuple[int, int, int]:
    """Return (merged_count, open_count, distinct_repo_count) for external public PRs."""
    merged = 0
    opened = 0
    repos: set[str] = set()
    cursor: str | None = None
    login_lower = login.lower()

    for _ in range(15):  # safety cap: up to 1,500 PRs
        data = graphql(PRS_QUERY, {"login": login, "cursor": cursor})
        conn = data["user"]["pullRequests"]
        for pr in conn["nodes"]:
            repo = pr.get("repository")
            if not repo or repo.get("isPrivate"):
                continue
            owner = (repo.get("owner") or {}).get("login", "")
            if owner.lower() == login_lower:
                continue
            repos.add(repo["nameWithOwner"])
            state = pr.get("state", "")
            if state == "MERGED":
                merged += 1
            elif state == "OPEN":
                opened += 1

        page_info = conn["pageInfo"]
        if not page_info["hasNextPage"]:
            break
        cursor = page_info["endCursor"]

    return merged, opened, len(repos)


def aggregate_languages(repo_nodes: list[dict], top_n: int = 5) -> list[tuple[str, float]]:
    totals: dict[str, int] = {}
    for repo in repo_nodes:
        # Skip the profile config repo itself so its Colab exercise doesn't skew stats
        if repo.get("name", "").lower() == USERNAME.lower():
            continue
        edges = ((repo.get("languages") or {}).get("edges")) or []
        for edge in edges:
            name = edge["node"]["name"]
            totals[name] = totals.get(name, 0) + int(edge["size"])

    grand = sum(totals.values())
    if grand == 0:
        return []
    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    return [(name, (size / grand) * 100.0) for name, size in ranked]


def sparkline_paths(weekly: list[int], x0: float, y0: float, width: float, height: float) -> tuple[str, str, float, float]:
    n = len(weekly)
    if n < 2:
        return "", "", x0, y0 + height
    peak = max(weekly) or 1
    pts: list[tuple[float, float]] = []
    for i, val in enumerate(weekly):
        x = x0 + (i / (n - 1)) * width
        y = y0 + height - (val / peak) * (height - 4)
        pts.append((x, y))

    line_d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area_d = f"{line_d} L {pts[-1][0]:.1f} {y0 + height:.1f} L {pts[0][0]:.1f} {y0 + height:.1f} Z"
    return line_d, area_d, pts[-1][0], pts[-1][1]


def xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_svg(
    theme: str,
    total_contribs: int,
    current_streak: int,
    longest_streak: int,
    merged_prs: int,
    open_prs: int,
    ext_repos: int,
    langs: list[tuple[str, float]],
    weekly: list[int],
    updated_str: str,
) -> str:
    if theme == "dark":
        p = {
            "bg": "#0D1117",
            "border": "#21262D",
            "divider": "#1F242C",
            "ink": "#E6EDF3",
            "sub": "#8B949E",
            "muted": "#6E7681",
            "spark_line": "#CBD5E1",
            "spark_top": "#94A3B8",
            "spark_top_op": "0.24",
            "track": "#161B22",
            "bars": ["#E6EDF3", "#94A3B8", "#64748B", "#484F58", "#30363D"],
        }
    else:
        p = {
            "bg": "#FFFFFF",
            "border": "#D0D7DE",
            "divider": "#E6EBF1",
            "ink": "#0F172A",
            "sub": "#57606A",
            "muted": "#6E7781",
            "spark_line": "#334155",
            "spark_top": "#475569",
            "spark_top_op": "0.18",
            "track": "#EBEDF0",
            "bars": ["#0F172A", "#475569", "#64748B", "#94A3B8", "#CBD5E1"],
        }

    # Build monochrome language bar (width 784, starting at x=48)
    bar_x = 48.0
    bar_w = 784.0
    bar_y = 136.0
    bar_h = 6.0
    total_pct = sum(pct for _, pct in langs) or 1.0

    DISPLAY_NAMES = {
        "Jupyter Notebook": "Jupyter",
        "Objective-C": "Obj-C",
        "Visual Basic .NET": "VB.NET",
    }

    bar_rects: list[str] = []
    legend_items: list[str] = []
    cx = bar_x
    for idx, (name, pct) in enumerate(langs):
        color = p["bars"][idx % len(p["bars"])]
        seg_w = (pct / total_pct) * bar_w
        if idx == len(langs) - 1:
            seg_w = max(0.0, (bar_x + bar_w) - cx)
        bar_rects.append(
            f'<rect x="{cx:.1f}" y="{bar_y:.1f}" width="{seg_w:.1f}" height="{bar_h:.1f}" fill="{color}" />'
        )
        cx += seg_w

        label_name = DISPLAY_NAMES.get(name, name)
        lx = 48 + idx * 158
        legend_items.append(
            f'<g transform="translate({lx}, 162)">'
            f'<rect x="0" y="-7" width="7" height="7" rx="1.5" fill="{color}" />'
            f'<text x="13" y="0" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="11" fill="{p["sub"]}">{xml_escape(label_name)} '
            f'<tspan fill="{p["muted"]}">{pct:.1f}%</tspan></text>'
            f'</g>'
        )

    line_d, area_d, last_x, last_y = sparkline_paths(weekly, 48.0, 198.0, 784.0, 42.0)

    kpis = [
        ("CONTRIBUTIONS · 1Y", f"{total_contribs:,}", "public & calendar"),
        ("STREAK · CUR / MAX", f"{current_streak}d / {longest_streak}d", "consecutive days"),
        ("OSS PRS · MERGED", f"{merged_prs}", f"{open_prs} open in review"),
        ("EXTERNAL REPOS", f"{ext_repos}", "upstream codebases"),
    ]

    kpi_svg: list[str] = []
    col_w = 196
    for i, (label, val, hint) in enumerate(kpis):
        x = 48 + i * col_w
        if i > 0:
            kpi_svg.append(
                f'<line x1="{x - 16}" y1="32" x2="{x - 16}" y2="96" stroke="{p["divider"]}" stroke-width="1" />'
            )
        kpi_svg.append(
            f'<text x="{x}" y="44" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="9.5" letter-spacing="1.4" fill="{p["muted"]}">{xml_escape(label)}</text>'
            f'<text x="{x}" y="76" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" '
            f'font-size="27" font-weight="600" letter-spacing="-0.6" fill="{p["ink"]}">{xml_escape(val)}</text>'
            f'<text x="{x}" y="94" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="10" fill="{p["sub"]}">{xml_escape(hint)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 268" width="880" height="268" role="img" aria-label="GitHub engineering metrics for {xml_escape(USERNAME)}">
  <defs>
    <linearGradient id="spark-fill-{theme}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p['spark_top']}" stop-opacity="{p['spark_top_op']}" />
      <stop offset="100%" stop-color="{p['spark_top']}" stop-opacity="0" />
    </linearGradient>
    <clipPath id="lang-bar-{theme}">
      <rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="3" />
    </clipPath>
    <clipPath id="card-clip-{theme}">
      <rect x="0.5" y="0.5" width="879" height="267" rx="10" />
    </clipPath>
  </defs>

  <g clip-path="url(#card-clip-{theme})">
    <rect width="880" height="268" fill="{p['bg']}" />

    <!-- KPI strip -->
    {''.join(kpi_svg)}

    <!-- Hairline -->
    <line x1="48" y1="114" x2="832" y2="114" stroke="{p['divider']}" stroke-width="1" />

    <!-- Language bar -->
    <text x="48" y="130" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.4" fill="{p['muted']}">LANGUAGES ACROSS PUBLIC REPOS</text>
    <rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="3" fill="{p['track']}" />
    <g clip-path="url(#lang-bar-{theme})">
      {''.join(bar_rects)}
    </g>
    {''.join(legend_items)}

    <!-- 52-week weekly activity sparkline -->
    <text x="48" y="191" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.4" fill="{p['muted']}">WEEKLY CONTRIBUTION CADENCE (52W)</text>
    <text x="832" y="191" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" fill="{p['muted']}">updated {xml_escape(updated_str)} utc</text>
    <line x1="48" y1="240" x2="832" y2="240" stroke="{p['divider']}" stroke-width="1" />
    <path d="{area_d}" fill="url(#spark-fill-{theme})" />
    <path d="{line_d}" fill="none" stroke="{p['spark_line']}" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round" />
    <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="2.8" fill="{p['ink']}" />
    <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="2.8" fill="none" stroke="{p['spark_line']}" stroke-width="1">
      <animate attributeName="r" values="2.8;8;8" keyTimes="0;0.7;1" dur="3s" repeatCount="indefinite" />
      <animate attributeName="opacity" values="0.7;0;0" keyTimes="0;0.7;1" dur="3s" repeatCount="indefinite" />
    </circle>
  </g>

  <rect x="0.5" y="0.5" width="879" height="267" rx="10" fill="none" stroke="{p['border']}" stroke-width="1" />
</svg>
"""


def main() -> int:
    if not TOKEN:
        print("Error: GITHUB_TOKEN is required", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    profile = graphql(PROFILE_QUERY, {"login": USERNAME})["user"]
    cal = profile["contributionsCollection"]["contributionCalendar"]
    total_contribs = int(cal["totalContributions"])

    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]
    current_streak, longest_streak = compute_streaks(days)

    merged_prs, open_prs, ext_repos = fetch_external_prs(USERNAME)
    langs = aggregate_languages(profile["repositories"]["nodes"], top_n=5)
    updated_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for theme in ("dark", "light"):
        svg = render_svg(
            theme=theme,
            total_contribs=total_contribs,
            current_streak=current_streak,
            longest_streak=longest_streak,
            merged_prs=merged_prs,
            open_prs=open_prs,
            ext_repos=ext_repos,
            langs=langs,
            weekly=weekly,
            updated_str=updated_str,
        )
        out_path = OUT_DIR / f"metrics-{theme}.svg"
        out_path.write_text(svg, encoding="utf-8")
        print(f"Wrote {out_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
