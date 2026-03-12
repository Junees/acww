"""
Scrapes fish and bug data from Nookipedia for Animal Crossing: Wild World.
Outputs site/data/fish.json and site/data/bugs.json.

Month availability is encoded in the "Months" column as 12 colored spans
(JFMAMJJASOND). Blue = available, grey = not available.
"""

import json
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "acww-critter-calendar/1.0 (educational project)"}

FISH_URL = "https://nookipedia.com/wiki/Fish/Wild_World"
BUGS_URL = "https://nookipedia.com/wiki/Bug/Wild_World"

# Active month colors used by Nookipedia (fish=blue, bugs=green)
ACTIVE_COLORS = {"#50b3d4", "#77ac3f"}


def fetch(url: str) -> BeautifulSoup:
    print(f"Fetching {url} ...")
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return BeautifulSoup(r.text, "lxml")


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_price(text: str) -> int:
    digits = re.sub(r"[^\d]", "", text)
    return int(digits) if digits else 0


def parse_months(cell) -> list[int]:
    """
    Parse the Months cell.
    Structure: outer <span style="color:#DFDFDF"> containing 12 inner spans,
    one per month (JFMAMJJASOND). Active months use a colored span.
    """
    outer = cell.find("span", style=True)
    if outer is None:
        return []
    # Direct child spans only (the 12 month letters)
    inner_spans = outer.find_all("span", style=True, recursive=False)
    months = []
    for i, span in enumerate(inner_spans):
        if i >= 12:
            break
        style = span.get("style", "")
        color = ""
        for part in style.split(";"):
            part = part.strip()
            if part.lower().startswith("color:"):
                color = part.split(":", 1)[1].strip().lower()
        if color in ACTIVE_COLORS:
            months.append(i + 1)
    return months


def parse_critter_table(soup: BeautifulSoup, critter_type: str) -> list[dict]:
    """Parse the sortable critter table from a Nookipedia Wild World page."""
    table = soup.find("table", class_="sortable")
    if not table:
        raise ValueError(f"Could not find sortable table on {critter_type} page")

    rows = table.find_all("tr")
    # Parse header row to find column indices
    header_cells = rows[0].find_all(["th", "td"])
    col_map = {}
    for i, cell in enumerate(header_cells):
        name = clean(cell.get_text()).lower()
        col_map[name] = i

    # Resolve columns
    name_col = col_map.get("name", 1)
    icon_col = col_map.get("icon", 2)
    price_col = col_map.get("sell price", col_map.get("price", 3))
    loc_col = col_map.get("location", 5)
    months_col = col_map.get("months", 8)

    # Fish-specific: "shadow size"; bug-specific: "time"
    shadow_col = col_map.get("shadow size") if critter_type == "fish" else None
    time_col = col_map.get("time", col_map.get("times"))
    # Bugs have time at col 7
    if time_col is None:
        time_col = 7 if critter_type == "bug" else 6

    results = []
    for row in rows[1:]:
        cells = row.find_all(["th", "td"])
        if not cells or len(cells) < months_col + 1:
            continue
        # Skip sub-header rows
        if all(c.name == "th" for c in cells):
            continue

        def cell_text(idx):
            if idx is None or idx >= len(cells):
                return ""
            return clean(cells[idx].get_text())

        def cell_icon(idx):
            if idx is None or idx >= len(cells):
                return ""
            img = cells[idx].find("img")
            return img["src"] if img and img.get("src") else ""

        name = cell_text(name_col)
        if not name:
            continue

        months = parse_months(cells[months_col])

        entry = {
            "name": name,
            "icon": cell_icon(icon_col),
            "sell_price": parse_price(cell_text(price_col)),
            "location": cell_text(loc_col) or "Unknown",
            "times": cell_text(time_col) or "All day",
            "months": months,
        }
        if critter_type == "fish" and shadow_col is not None:
            entry["shadow_size"] = cell_text(shadow_col) or "Unknown"

        results.append(entry)

    return results


def main():
    out_dir = Path("site/data")
    out_dir.mkdir(parents=True, exist_ok=True)

    fish_soup = fetch(FISH_URL)
    bugs_soup = fetch(BUGS_URL)

    fish = parse_critter_table(fish_soup, "fish")
    bugs = parse_critter_table(bugs_soup, "bug")

    fish_path = out_dir / "fish.json"
    bugs_path = out_dir / "bugs.json"

    fish_path.write_text(json.dumps(fish, indent=2, ensure_ascii=False))
    bugs_path.write_text(json.dumps(bugs, indent=2, ensure_ascii=False))

    print(f"\nWrote {len(fish)} fish  → {fish_path}")
    print(f"Wrote {len(bugs)} bugs  → {bugs_path}")

    if len(fish) < 10:
        print("WARNING: Very few fish entries found!")
    if len(bugs) < 10:
        print("WARNING: Very few bug entries found!")


if __name__ == "__main__":
    main()
