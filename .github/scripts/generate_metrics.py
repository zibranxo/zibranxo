#!/usr/bin/env python3
"""Generate monochrome ink & slate profile visuals (dark & light) + profile.json.

Produces:
  - dist/contributions-dark.svg   (always-visible 52-week grid + non-destructive sweep)
  - dist/contributions-light.svg  (always-visible 52-week grid + non-destructive sweep)
  - dist/metrics-dark.svg         (KPI strip + language bar + 52-week sparkline)
  - dist/metrics-light.svg        (KPI strip + language bar + 52-week sparkline)
  - dist/profile.json             (machine-readable summary for AI/search consumers)
"""

from __future__ import annotations

import json
import os
import re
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
    name
    bio
    company
    location
    email
    url
    socialAccounts(first: 10) {
      nodes {
        provider
        url
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          firstDay
          contributionDays {
            date
            weekday
            contributionCount
            contributionLevel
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
        description
        url
        repositoryTopics(first: 12) {
          nodes {
            topic {
              name
            }
          }
        }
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
        title
        url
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

LEVEL_INDEX = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

MONTH_ABBR = [
    "", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]

DISPLAY_NAMES = {
    "Jupyter Notebook": "Jupyter",
    "Objective-C": "Obj-C",
    "Visual Basic .NET": "VB.NET",
}


def graphql(query: str, variables: dict) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "zibranxo-profile-visuals/2.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data and not data.get("data"):
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]


def xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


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

    today_iso = date.today().isoformat()
    idx = len(days) - 1
    if days[idx]["date"] == today_iso and days[idx]["contributionCount"] == 0 and idx > 0:
        idx -= 1

    current = 0
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current += 1
        idx -= 1

    return current, longest


def fetch_external_prs(login: str) -> dict:
    """Return summary dict of external public PRs across repositories."""
    merged = 0
    opened = 0
    closed = 0
    repos_merged: dict[str, int] = {}
    repos_open: dict[str, int] = {}
    all_repos: set[str] = set()
    recent_merged: list[dict] = []
    titles_merged: dict[str, list[str]] = {}
    titles_open: dict[str, list[str]] = {}
    cursor: str | None = None
    login_lower = login.lower()

    for _ in range(15):
        data = graphql(PRS_QUERY, {"login": login, "cursor": cursor})
        conn = data["user"]["pullRequests"]
        for pr in conn["nodes"]:
            repo = pr.get("repository")
            if not repo or repo.get("isPrivate"):
                continue
            owner = (repo.get("owner") or {}).get("login", "")
            if owner.lower() == login_lower:
                continue
            nwo = repo["nameWithOwner"]
            title = (pr.get("title") or "").strip()
            all_repos.add(nwo)
            state = pr.get("state", "")
            if state == "MERGED":
                merged += 1
                repos_merged[nwo] = repos_merged.get(nwo, 0) + 1
                if title:
                    titles_merged.setdefault(nwo, []).append(title)
                if len(recent_merged) < 15:
                    recent_merged.append({
                        "repo": nwo,
                        "title": title,
                        "url": pr.get("url", ""),
                    })
            elif state == "OPEN":
                opened += 1
                repos_open[nwo] = repos_open.get(nwo, 0) + 1
                if title:
                    titles_open.setdefault(nwo, []).append(title)
            else:
                closed += 1

        page_info = conn["pageInfo"]
        if not page_info["hasNextPage"]:
            break
        cursor = page_info["endCursor"]

    return {
        "merged": merged,
        "open": opened,
        "closed": closed,
        "external_repos": len(all_repos),
        "merged_by_repo": repos_merged,
        "open_by_repo": repos_open,
        "titles_merged": titles_merged,
        "titles_open": titles_open,
        "recent_merged": recent_merged,
    }


def aggregate_languages(repo_nodes: list[dict], top_n: int = 5) -> list[tuple[str, float]]:
    totals: dict[str, int] = {}
    for repo in repo_nodes:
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


def sparkline_paths(
    weekly: list[int], x0: float, y0: float, width: float, height: float
) -> tuple[str, str, float, float]:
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


def render_contributions_svg(
    theme: str,
    weeks: list[dict],
    total_contribs: int,
    current_streak: int,
    longest_streak: int,
    updated_str: str,
) -> str:
    """Render an always-visible monochrome contribution grid with additive overlays.

    Every contribution cell stays permanently visible at 100% opacity. The only
    animations are:
      1. A translucent light sweep gliding over the top of the grid.
      2. A subtle outer halo pulse on peak (level 4) cells.
    """
    if theme == "dark":
        p = {
            "bg": "#0D1117",
            "border": "#21262D",
            "divider": "#1F242C",
            "ink": "#F0F6FC",
            "sub": "#9CA8B4",
            "muted": "#7D8590",
            # High-contrast monochrome ink & slate — even 1-commit days stand out clearly
            "levels": ["#161B22", "#526071", "#8391A1", "#BAC4CE", "#F0F6FC"],
            "empty_stroke": "#21262D",
            "active_stroke": "#FFFFFF",
            "active_stroke_op": "0.10",
            "sweep": "#FFFFFF",
            "sweep_op": "0.16",
            "sweep_edge_op": "0.42",
            "pulse": "#F0F6FC",
            "dot": "#CBD5E1",
        }
    else:
        p = {
            "bg": "#FFFFFF",
            "border": "#D0D7DE",
            "divider": "#E6EBF1",
            "ink": "#0F172A",
            "sub": "#475569",
            "muted": "#64748B",
            # High-contrast light monochrome ink & slate — low days stay crisp and legible
            "levels": ["#EBEDF0", "#94A3B8", "#64748B", "#334155", "#0F172A"],
            "empty_stroke": "#D8DEE4",
            "active_stroke": "#0F172A",
            "active_stroke_op": "0.08",
            "sweep": "#0F172A",
            "sweep_op": "0.09",
            "sweep_edge_op": "0.24",
            "pulse": "#0F172A",
            "dot": "#334155",
        }

    # Layout constants (880x206)
    cell = 11.0
    gap = 3.0
    pitch = cell + gap
    num_weeks = len(weeks)
    grid_w = num_weeks * pitch - gap
    grid_h = 7 * pitch - gap
    x0 = 88.0  # room for Mon/Wed/Fri labels; right margin matches nicely
    y0 = 64.0

    # Keep grid nicely centered if fewer/more than 53 weeks
    avail_w = 880.0 - 48.0 - 48.0 - 28.0  # leave room for day labels
    if grid_w < avail_w:
        x0 = 48.0 + 28.0 + (avail_w - grid_w) / 2.0

    all_days = [d for w in weeks for d in w["contributionDays"]]
    active_days = sum(1 for d in all_days if d["contributionCount"] > 0)
    peak_day = max((d["contributionCount"] for d in all_days), default=0)

    # Month labels placed above the week where a new month begins (avoid crowding)
    month_labels: list[str] = []
    last_month = -1
    last_label_x = -999.0
    for wi, w in enumerate(weeks):
        first_day = w.get("firstDay", "")
        if len(first_day) >= 7:
            month = int(first_day[5:7])
            if month != last_month:
                mx = x0 + wi * pitch
                if mx - last_label_x >= 34:
                    month_labels.append(
                        f'<text x="{mx:.1f}" y="{y0 - 8:.1f}" '
                        f'font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
                        f'font-size="9.5" fill="{p["muted"]}">{MONTH_ABBR[month]}</text>'
                    )
                    last_label_x = mx
                last_month = month

    # Day labels
    day_labels: list[str] = []
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        dy = y0 + row * pitch + 8.5
        day_labels.append(
            f'<text x="{x0 - 8:.1f}" y="{dy:.1f}" text-anchor="end" '
            f'font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="9.5" fill="{p["muted"]}">{label}</text>'
        )

    # Contribution squares (always 100% visible) + non-destructive peak halos
    cells_svg: list[str] = []
    halos_svg: list[str] = []
    peak_candidates: list[tuple[int, float, float]] = []

    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            row = int(d.get("weekday", 0))
            count = int(d["contributionCount"])
            lvl_key = d.get("contributionLevel", "NONE")
            lvl = LEVEL_INDEX.get(lvl_key, 0)
            cx = x0 + wi * pitch
            cy = y0 + row * pitch
            fill = p["levels"][lvl]
            stroke_attr = (
                f' stroke="{p["empty_stroke"]}" stroke-width="0.6"'
                if lvl == 0
                else f' stroke="{p["active_stroke"]}" stroke-opacity="{p["active_stroke_op"]}" stroke-width="0.5"'
            )
            title = xml_escape(f"{d['date']}: {count} contribution{'s' if count != 1 else ''}")
            cells_svg.append(
                f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell:.0f}" height="{cell:.0f}" '
                f'rx="2.5" fill="{fill}"{stroke_attr}><title>{title}</title></rect>'
            )
            if lvl >= 3:
                peak_candidates.append((lvl, count, cx, cy))

    # Animate subtle outer halo on up to 24 high-activity days (additive only — never hides cells)
    peak_candidates.sort(key=lambda t: (t[0], t[1]), reverse=True)
    for idx, (lvl, _, cx, cy) in enumerate(peak_candidates[:24]):
        begin = (idx * 0.35) % 4.2
        peak_op = "0.62" if lvl == 4 else "0.38"
        halos_svg.append(
            f'<rect x="{cx - 1.5:.1f}" y="{cy - 1.5:.1f}" width="{cell + 3:.0f}" height="{cell + 3:.0f}" '
            f'rx="3.5" fill="none" stroke="{p["pulse"]}" stroke-width="0.95" opacity="0">'
            f'<animate attributeName="opacity" values="0;{peak_op};0" dur="4.2s" '
            f'begin="{begin:.2f}s" repeatCount="indefinite" />'
            f'</rect>'
        )

    # Legend (Less [][][][][] More)
    legend_x = x0 + grid_w - 118.0
    legend_y = y0 + grid_h + 22.0
    legend_rects: list[str] = []
    for i, c in enumerate(p["levels"]):
        lx = legend_x + 30.0 + i * 13.0
        st = f' stroke="{p["empty_stroke"]}" stroke-width="0.6"' if i == 0 else ""
        legend_rects.append(
            f'<rect x="{lx:.1f}" y="{legend_y - 8.5:.1f}" width="10" height="10" rx="2" fill="{c}"{st} />'
        )

    sweep_start = x0 - 120.0
    sweep_end = x0 + grid_w + 24.0

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 206" width="880" height="206" role="img" aria-label="Always-visible contribution calendar for {xml_escape(USERNAME)}: {total_contribs:,} contributions in the last year, {active_days} active days, peak {peak_day} in a day, current streak {current_streak} days, longest streak {longest_streak} days.">
  <defs>
    <linearGradient id="grid-sweep-{theme}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['sweep']}" stop-opacity="0" />
      <stop offset="68%" stop-color="{p['sweep']}" stop-opacity="{p['sweep_op']}" />
      <stop offset="92%" stop-color="{p['sweep']}" stop-opacity="{p['sweep_edge_op']}" />
      <stop offset="100%" stop-color="{p['sweep']}" stop-opacity="0" />
    </linearGradient>
    <linearGradient id="border-sheen-{theme}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['pulse']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{p['pulse']}" stop-opacity="0.65" />
      <stop offset="100%" stop-color="{p['pulse']}" stop-opacity="0" />
    </linearGradient>
    <clipPath id="grid-clip-{theme}">
      <rect x="{x0 - 2:.1f}" y="{y0 - 2:.1f}" width="{grid_w + 4:.1f}" height="{grid_h + 4:.1f}" rx="4" />
    </clipPath>
    <clipPath id="contrib-card-{theme}">
      <rect x="0.5" y="0.5" width="879" height="205" rx="10" />
    </clipPath>
  </defs>

  <g clip-path="url(#contrib-card-{theme})">
    <rect width="880" height="206" fill="{p['bg']}" />

    <!-- Subtle animated top edge sheen -->
    <rect x="-180" y="0" width="180" height="1.5" fill="url(#border-sheen-{theme})">
      <animate attributeName="x" values="-180;880" dur="8s" repeatCount="indefinite" />
    </rect>

    <!-- Header with live pulse indicator -->
    <g transform="translate(52, 26.8)">
      <circle r="2.5" fill="{p['dot']}" opacity="0.9" />
      <circle r="2.5" fill="none" stroke="{p['dot']}" stroke-width="0.9">
        <animate attributeName="r" values="2.5;7.5;7.5" keyTimes="0;0.7;1" dur="2.8s" repeatCount="indefinite" />
        <animate attributeName="opacity" values="0.7;0;0" keyTimes="0;0.7;1" dur="2.8s" repeatCount="indefinite" />
      </circle>
    </g>
    <text x="64" y="30" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.4" fill="{p['muted']}">CONTRIBUTION GRID · ALL 52 WEEKS VISIBLE</text>
    <text x="832" y="30" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{p['sub']}"><tspan fill="{p['ink']}" font-weight="600">{total_contribs:,}</tspan> contributions  ·  {current_streak}d streak  ·  {longest_streak}d best</text>

    <!-- Month & day labels -->
    {''.join(month_labels)}
    {''.join(day_labels)}

    <!-- All contribution cells (permanently visible) -->
    <g>
      {''.join(cells_svg)}
    </g>

    <!-- Additive high-activity halo pulses (non-destructive) -->
    <g>
      {''.join(halos_svg)}
    </g>

    <!-- Additive crisp radar light sweep (non-destructive) -->
    <g clip-path="url(#grid-clip-{theme})">
      <rect x="{sweep_start:.1f}" y="{y0 - 2:.1f}" width="112" height="{grid_h + 4:.1f}" fill="url(#grid-sweep-{theme})">
        <animate attributeName="x" values="{sweep_start:.1f};{sweep_end:.1f};{sweep_end:.1f}" keyTimes="0;0.76;1" dur="7.6s" repeatCount="indefinite" />
      </rect>
    </g>

    <!-- Footer metadata & legend -->
    <text x="{x0:.1f}" y="{legend_y:.1f}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" fill="{p['muted']}">{active_days} active days  ·  peak day: {peak_day}  ·  updated {xml_escape(updated_str)} utc</text>
    <text x="{legend_x + 24.0:.1f}" y="{legend_y:.1f}" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" fill="{p['muted']}">Less</text>
    {''.join(legend_rects)}
    <text x="{legend_x + 99.0:.1f}" y="{legend_y:.1f}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" fill="{p['muted']}">More</text>

    <!-- Subtle animated bottom edge sheen (offset phase) -->
    <rect x="-180" y="204.5" width="180" height="1.5" fill="url(#border-sheen-{theme})">
      <animate attributeName="x" values="880;-180" dur="9.5s" repeatCount="indefinite" />
    </rect>
  </g>

  <rect x="0.5" y="0.5" width="879" height="205" rx="10" fill="none" stroke="{p['border']}" stroke-width="1" />
</svg>
"""


def render_metrics_svg(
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

    bar_x = 48.0
    bar_w = 784.0
    bar_y = 136.0
    bar_h = 6.0
    total_pct = sum(pct for _, pct in langs) or 1.0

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

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 268" width="880" height="268" role="img" aria-label="GitHub engineering metrics for {xml_escape(USERNAME)}: {total_contribs:,} contributions, {current_streak}d current streak, {longest_streak}d longest streak, {merged_prs} merged OSS PRs, {open_prs} open OSS PRs across {ext_repos} external repositories.">
  <defs>
    <linearGradient id="spark-fill-{theme}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{p['spark_top']}" stop-opacity="{p['spark_top_op']}" />
      <stop offset="100%" stop-color="{p['spark_top']}" stop-opacity="0" />
    </linearGradient>
    <linearGradient id="bar-sheen-{theme}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['ink']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{p['ink']}" stop-opacity="0.38" />
      <stop offset="100%" stop-color="{p['ink']}" stop-opacity="0" />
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

    {''.join(kpi_svg)}

    <line x1="48" y1="114" x2="832" y2="114" stroke="{p['divider']}" stroke-width="1" />

    <text x="48" y="130" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.4" fill="{p['muted']}">LANGUAGES ACROSS PUBLIC REPOS</text>
    <rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="3" fill="{p['track']}" />
    <g clip-path="url(#lang-bar-{theme})">
      {''.join(bar_rects)}
      <rect x="{bar_x - 120:.1f}" y="{bar_y:.1f}" width="120" height="{bar_h:.1f}" fill="url(#bar-sheen-{theme})">
        <animate attributeName="x" values="{bar_x - 120:.1f};{bar_x + bar_w + 20:.1f};{bar_x + bar_w + 20:.1f}" keyTimes="0;0.7;1" dur="6.5s" repeatCount="indefinite" />
      </rect>
    </g>
    {''.join(legend_items)}

    <text x="48" y="191" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.4" fill="{p['muted']}">WEEKLY CONTRIBUTION CADENCE (52W)</text>
    <text x="832" y="191" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" fill="{p['muted']}">updated {xml_escape(updated_str)} utc</text>
    <line x1="48" y1="240" x2="832" y2="240" stroke="{p['divider']}" stroke-width="1" />
    <path d="{area_d}" fill="url(#spark-fill-{theme})" />
    <path d="{line_d}" fill="none" stroke="{p['spark_line']}" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round" />
    <!-- Subtle traveling signal dot riding the 52-week curve -->
    <circle r="2.2" fill="{p['ink']}" opacity="0.9">
      <animateMotion dur="7.5s" repeatCount="indefinite" path="{line_d}" />
      <animate attributeName="opacity" values="0;0.9;0.9;0" keyTimes="0;0.06;0.92;1" dur="7.5s" repeatCount="indefinite" />
    </circle>
    <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="2.8" fill="{p['ink']}" />
    <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="2.8" fill="none" stroke="{p['spark_line']}" stroke-width="1">
      <animate attributeName="r" values="2.8;8;8" keyTimes="0;0.7;1" dur="3s" repeatCount="indefinite" />
      <animate attributeName="opacity" values="0.7;0;0" keyTimes="0;0.7;1" dur="3s" repeatCount="indefinite" />
    </circle>
  </g>

  <rect x="0.5" y="0.5" width="879" height="267" rx="10" fill="none" stroke="{p['border']}" stroke-width="1" />
</svg>
"""


def build_profile_json(
    user: dict,
    total_contribs: int,
    active_days: int,
    peak_day: int,
    current_streak: int,
    longest_streak: int,
    prs: dict,
    langs: list[tuple[str, float]],
    updated_str: str,
) -> dict:
    return {
        "schema": "https://schema.org/Person",
        "name": user.get("name") or "Arnav Sagar",
        "handle": USERNAME,
        "profile_url": f"https://github.com/{USERNAME}",
        "bio": user.get("bio") or "",
        "affiliation": user.get("company") or "Delhi Technological University (DTU)",
        "location": user.get("location") or "Delhi, India",
        "email": user.get("email") or "arnavsagar_se24b01_038@dtu.ac.in",
        "social": [s["url"] for s in (user.get("socialAccounts", {}).get("nodes") or []) if s.get("url")],
        "updated_utc": updated_str,
        "metrics": {
            "contributions_1y": total_contribs,
            "active_days_1y": active_days,
            "peak_day_contributions": peak_day,
            "current_streak_days": current_streak,
            "longest_streak_days": longest_streak,
            "external_prs_merged": prs["merged"],
            "external_prs_open": prs["open"],
            "external_prs_closed": prs["closed"],
            "external_repositories_contributed": prs["external_repos"],
        },
        "top_languages": [
            {"language": name, "share_pct": round(pct, 2)} for name, pct in langs
        ],
        "open_source_contributions": {
            "merged_by_repo": prs["merged_by_repo"],
            "open_by_repo": prs["open_by_repo"],
            "recent_merged_prs": prs["recent_merged"],
        },
        "focus_areas": [
            "Backend Systems & Distributed Ledgers",
            "LLM Routing, Gateways & Inference Tooling",
            "Hybrid RAG & Evaluation Pipelines",
            "Applied Computer Vision & Edge AI",
            "Open-Source Software",
        ],
    }


REPO_HIGHLIGHTS: dict[str, str] = {
    "lakshaychhaba0001-sys/openbench-ai": (
        "Native Google Gemini & Anthropic Messages adapters, wheel dataset packaging, "
        "near-duplicate search speedup, token/cost run diffs, JSONL Unicode fix, Hindi dataset, issue forms"
    ),
    "cassandra/home-information": (
        "Event dedup across security boundaries, SensorHistory cold-start dedup, "
        "antinode lifecycle hooks, touch gesture fix, full-screen camera toggle"
    ),
    "Brdx47/Ads-Spy": (
        "Helper APIs (`advertiser_ad_count`, `active_ads`, `ended_ads`), "
        "sample dataset, docstring examples"
    ),
    "EvolvingLMMs-Lab/the-harness": "Added Discord Bot and Telegram Bot channel packages",
    "mlflow/mlflow": "Validate trace existence in `link_prompts_to_trace` (fixes `#24067`)",
    "selimfirat/pysad": "Input validation for `num_instances`, `num_features`, and `magnitude`",
    "BerriAI/litellm": (
        "Configurable router input truncation, `DELETE /v1/videos/{video_id}` proxy route, "
        "Redis budget spend eviction"
    ),
    "exmergo/dex": "Schedule derivation scaling for deep chains/large schemas, non-BMP round-tripping",
    "pytorch/pytorch": "AOTAutograd: preserve forward output subclass `SymInt` slots on mid-trace specialization",
    "vllm-project/vllm": "Speculative Decoding: disable `ReplaySSM` for standalone draft models",
    "keras-team/keras-hub": "ViT Hugging Face converter weight prefix handling for unprefixed checkpoints",
    "allenai/Olmo-core": "`DionConfig` / `NorMuonConfig` fixes, 3D+ param flattening, and `Dion3Config`",
    "openclaw/openclaw": "Non-blocking chat automation badge updates",
    "IFCA-Advanced-Computing/frouros": "Added Optimistic ADWIN drift detector",
    "interviewstreet/hiring-agent": "Impact-weighted OSS evidence engine (GraphQL + REST fallback)",
    "wwrechard/pydlm": "Dynamic-component feature normalization docs",
    "thedatumorg/TSB-AD": "Benchmark dataset provenance docs",
}

NOTABLE_REPOS = [
    "mlflow/mlflow",
    "EvolvingLMMs-Lab/the-harness",
    "pytorch/pytorch",
    "vllm-project/vllm",
    "BerriAI/litellm",
    "keras-team/keras-hub",
    "allenai/Olmo-core",
]


def md_escape_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def format_repo_summary(repo: str, titles: list[str]) -> str:
    if repo in REPO_HIGHLIGHTS:
        return md_escape_cell(REPO_HIGHLIGHTS[repo])
    if not titles:
        return "Open-source contribution"
    shown = [t.strip() for t in titles[:2] if t.strip()]
    summary = "; ".join(shown)
    if len(summary) > 150:
        summary = summary[:147].rstrip() + "..."
    return md_escape_cell(summary)


def build_oss_table(counts: dict[str, int], titles_map: dict[str, list[str]], state_query: str) -> str:
    if not counts:
        return "_No entries yet._"
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].lower()))
    lines = [
        "| Repository | PRs | Summary |",
        "| :--- | :---: | :--- |",
    ]
    for repo, count in ranked:
        url = f"https://github.com/{repo}/pulls?q=author%3A{USERNAME}+{state_query}"
        summary = format_repo_summary(repo, titles_map.get(repo, []))
        lines.append(f"| [`{repo}`]({url}) | {count} | {summary} |")
    return "\n".join(lines)


def replace_marker(content: str, name: str, body: str) -> str:
    start = f"<!-- AUTO:{name}:START -->"
    end = f"<!-- AUTO:{name}:END -->"
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.DOTALL)
    replacement = f"{start}\n{body}\n{end}"
    if not pattern.search(content):
        return content
    return pattern.sub(lambda _: replacement, content, count=1)


def update_readme(
    readme_path: Path,
    total_contribs: int,
    current_streak: int,
    longest_streak: int,
    prs: dict,
    updated_str: str,
) -> bool:
    """Update marked auto-sync blocks in README.md. Return True if file changed."""
    if not readme_path.exists():
        return False

    original = readme_path.read_text(encoding="utf-8")
    updated = original

    all_active_repos = set(prs["merged_by_repo"]) | set(prs["open_by_repo"])
    notable = [r for r in NOTABLE_REPOS if r in all_active_repos]
    notable_str = ", ".join(f"`{r}`" for r in notable) if notable else "multiple upstream codebases"

    oss_bullet = (
        f"- **Open-source footprint:** **{prs['merged']} merged PRs** and "
        f"**{prs['open']} open PRs** across **{prs['external_repos']} external repositories**"
        f" (including {notable_str})"
    )
    updated = replace_marker(updated, "OSS_BULLET", oss_bullet)

    metrics_alt = (
        f"GitHub engineering metrics for Arnav Sagar ({USERNAME}): "
        f"{total_contribs:,} contributions in the last year, "
        f"{current_streak}-day current streak, {longest_streak}-day longest streak, "
        f"{prs['merged']} merged external OSS pull requests, "
        f"{prs['open']} open pull requests across {prs['external_repos']} external repositories, "
        f"plus language breakdown and 52-week weekly activity sparkline."
    )
    metrics_block = (
        f'<div align="center">\n'
        f'  <picture>\n'
        f'    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/{USERNAME}/{USERNAME}/output/metrics-dark.svg" />\n'
        f'    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/{USERNAME}/{USERNAME}/output/metrics-light.svg" />\n'
        f'    <img alt="{xml_escape(metrics_alt)}" src="https://raw.githubusercontent.com/{USERNAME}/{USERNAME}/output/metrics-dark.svg" width="100%" />\n'
        f'  </picture>\n'
        f'</div>'
    )
    updated = replace_marker(updated, "METRICS_BLOCK", metrics_block)

    stats_caption = (
        f'<p align="center">\n'
        f'  <sub>\n'
        f'    {total_contribs:,} contributions in the last year &nbsp;·&nbsp; '
        f'{prs["merged"]} merged / {prs["open"]} open external OSS PRs &nbsp;·&nbsp; '
        f'{prs["external_repos"]} external repositories &nbsp;·&nbsp; '
        f'updated {updated_str} &nbsp;·&nbsp; '
        f'live data in <a href="https://raw.githubusercontent.com/{USERNAME}/{USERNAME}/output/profile.json"><code>profile.json</code></a>\n'
        f'  </sub>\n'
        f'</p>'
    )
    updated = replace_marker(updated, "STATS_CAPTION", stats_caption)

    total_prs = prs["merged"] + prs["open"] + prs["closed"]
    merged_table = build_oss_table(prs["merged_by_repo"], prs.get("titles_merged", {}), "is%3Amerged")
    open_table = build_oss_table(prs["open_by_repo"], prs.get("titles_open", {}), "is%3Aopen")
    oss_section = (
        f"**{prs['merged']} merged PRs** and **{prs['open']} open PRs** across "
        f"**{prs['external_repos']} external repositories** "
        f"({total_prs} total pull requests, excluding forks/personal repos).\n\n"
        f"#### Merged Contributions\n\n"
        f"{merged_table}\n\n"
        f"#### Active Pull Requests (In Review)\n\n"
        f"{open_table}"
    )
    updated = replace_marker(updated, "OSS_SECTION", oss_section)

    if updated != original:
        readme_path.write_text(updated, encoding="utf-8")
        return True
    return False


def main() -> int:
    if not TOKEN:
        print("Error: GITHUB_TOKEN is required", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    user = graphql(PROFILE_QUERY, {"login": USERNAME})["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    total_contribs = int(cal["totalContributions"])
    weeks = cal["weeks"]

    days = [d for w in weeks for d in w["contributionDays"]]
    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    peak_day = max((d["contributionCount"] for d in days), default=0)
    current_streak, longest_streak = compute_streaks(days)

    prs = fetch_external_prs(USERNAME)
    langs = aggregate_languages(user["repositories"]["nodes"], top_n=5)
    updated_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for theme in ("dark", "light"):
        metrics_svg = render_metrics_svg(
            theme=theme,
            total_contribs=total_contribs,
            current_streak=current_streak,
            longest_streak=longest_streak,
            merged_prs=prs["merged"],
            open_prs=prs["open"],
            ext_repos=prs["external_repos"],
            langs=langs,
            weekly=weekly,
            updated_str=updated_str,
        )
        m_path = OUT_DIR / f"metrics-{theme}.svg"
        m_path.write_text(metrics_svg, encoding="utf-8")
        print(f"Wrote {m_path}")

        contrib_svg = render_contributions_svg(
            theme=theme,
            weeks=weeks,
            total_contribs=total_contribs,
            current_streak=current_streak,
            longest_streak=longest_streak,
            updated_str=updated_str,
        )
        c_path = OUT_DIR / f"contributions-{theme}.svg"
        c_path.write_text(contrib_svg, encoding="utf-8")
        print(f"Wrote {c_path}")

    profile_json = build_profile_json(
        user=user,
        total_contribs=total_contribs,
        active_days=active_days,
        peak_day=peak_day,
        current_streak=current_streak,
        longest_streak=longest_streak,
        prs=prs,
        langs=langs,
        updated_str=updated_str,
    )
    j_path = OUT_DIR / "profile.json"
    j_path.write_text(json.dumps(profile_json, indent=2), encoding="utf-8")
    print(f"Wrote {j_path}")

    readme_path = Path(os.environ.get("README_PATH", "README.md"))
    if os.environ.get("UPDATE_README", "1") == "1":
        changed = update_readme(
            readme_path=readme_path,
            total_contribs=total_contribs,
            current_streak=current_streak,
            longest_streak=longest_streak,
            prs=prs,
            updated_str=updated_str,
        )
        print(f"README updated: {changed}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
