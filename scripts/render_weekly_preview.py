"""Render the weekly standings share card from the published scores (Pillow)."""
import json
import re
from collections import Counter
from hashlib import sha256
from html import escape
from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]


def font(size):
    return ImageFont.truetype(str(ROOT / "assets/fonts/barlow-condensed-extrabold.ttf"), size)


def main():
    data = json.loads((ROOT / "site_data/weekly_high_scores.json").read_text(encoding="utf-8"))
    latest = max(data["weeks"], key=lambda result: result["week"])
    teams = data["teams"]
    names = " / ".join(teams[key] for key in latest["winners"])
    score = f"{latest['score']:.2f}"
    week = latest["week"]
    wins = Counter(key for result in data["weeks"] for key in result["winners"])
    top = max(wins.values())
    leaders = ", ".join(teams[key] for key, count in wins.items() if count == top)
    title = f"Week {week} high score · {names} · {score} points"
    description = f"{data['season']} standings · {leaders} ({top} weekly {'win' if top == 1 else 'wins'})."

    image = Image.new("RGB", (1200, 630), "#f6f4ed")
    with Image.open(ROOT / "assets/annual-cover.webp") as cover:
        image.paste(ImageOps.fit(cover, (500, 630), centering=(0.53, 0.5)), (700, 0))
    draw = ImageDraw.Draw(image)
    ink, accent = "#1c2025", "#b83c24"
    draw.rectangle((0, 0, 699, 14), fill=ink)
    draw.rectangle((52, 52, 109, 99), fill=accent)
    draw.text((80, 75), "SER", font=font(32), anchor="mm", fill="white")
    draw.text((126, 75), "SEASON ENDING ROSTER", font=font(38), anchor="lm", fill=ink)
    draw.line((52, 129, 648, 129), fill=ink, width=2)
    draw.text((52, 160), f"WEEK {week}  /  WEEKLY HIGH SCORE", font=font(40), anchor="lt", fill=accent)
    draw.text((47, 229), score, font=font(161), anchor="lt", fill=ink)
    for size in range(74, 11, -2):
        face = font(size)
        lines = wrap(names, width=max(10, int(600 / (size * 0.48))))
        if len(lines) * (size + 4) <= 178 and all(draw.textlength(line, font=face) <= 596 for line in lines):
            break
    draw.multiline_text((52, 394), "\n".join(lines), font=face, fill=ink, spacing=2)
    asset = ROOT / "images/weekly-high-scores-annual.jpg"
    image.save(asset, quality=92, optimize=True)
    version = sha256(asset.read_bytes()).hexdigest()[:10]
    tags = {
        "title": title,
        "description": description,
        "image": f"https://seasonendingroster.com/images/{asset.name}?v={version}",
        "image:alt": title,
    }
    page = ROOT / "weekly-high-scores.html"
    html = page.read_text(encoding="utf-8")
    for key, value in tags.items():
        pattern = rf'(<meta property="og:{key}" content=")[^"]*(">)'
        html, count = re.subn(pattern, lambda m: m[1] + escape(value, quote=True) + m[2], html)
        if count != 1:
            raise ValueError(f"Expected one og:{key} tag")
    page.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
