import argparse
import csv
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.edge.options import Options


CATEGORY_RULES = [
    (
        "AI / Tech",
        "AI Tools / Agent",
        [
            "ai",
            "agent",
            "llm",
            "gpt",
            "openai",
            "anthropic",
            "model",
            "workspace",
            "automation",
            "autopilot",
            "machine learning",
            "artificial intelligence",
        ],
    ),
    (
        "Software / Engineering",
        "Developer / Builder",
        [
            "engineer",
            "developer",
            "programmer",
            "software",
            "coding",
            "build",
            "builder",
            "oss",
            "open source",
            "founder engineer",
            "infra",
            "devtools",
        ],
    ),
    (
        "Startup / Product",
        "Founder / Product / Growth",
        [
            "founder",
            "startup",
            "product",
            "growth",
            "operator",
            "pm",
            "saas",
            "community",
            "marketing",
            "business",
        ],
    ),
    (
        "Crypto / Web3",
        "Crypto",
        [
            "crypto",
            "web3",
            "blockchain",
            "defi",
            "nft",
            "bitcoin",
            "ethereum",
            "solana",
        ],
    ),
    (
        "Investing / Finance",
        "Investor / Finance",
        [
            "investor",
            "investing",
            "vc",
            "venture",
            "capital",
            "macro",
            "finance",
            "trader",
            "stocks",
            "market",
            "portfolio",
        ],
    ),
    (
        "Sports",
        "Football / FPL / Team Media",
        [
            "arsenal",
            "fpl",
            "football",
            "soccer",
            "nba",
            "nfl",
            "premier league",
            "ravens",
            "fc",
            "sport",
            "sports",
            "basketball",
        ],
    ),
    (
        "Gaming / Streaming",
        "Gaming / Creator",
        [
            "streamer",
            "streaming",
            "gaming",
            "twitch",
            "videographer",
            "editor",
            "esports",
        ],
    ),
    (
        "Media / Research",
        "Writer / Analyst / Media",
        [
            "writer",
            "journalist",
            "analyst",
            "research",
            "newsletter",
            "podcast",
            "commentary",
            "media",
            "host",
            "co-host",
        ],
    ),
    (
        "Design / Creative",
        "Design / Creative",
        [
            "designer",
            "design",
            "creative",
            "artist",
            "illustrator",
            "brand",
            "visual",
            "motion",
        ],
    ),
]


SKIP_BIO_LINES = {
    "following",
    "follow",
    "followed",
    "关注中",
    "已关注",
    "正在关注",
}


@dataclass
class UserRecord:
    screen_name: str
    display_name: str
    bio: str
    category: str
    subcategory: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scrape X following list and export CSV.")
    parser.add_argument("--username", default="lilcwl", help="X username without @")
    parser.add_argument(
        "--output",
        default="following_classified.csv",
        help="Output CSV path",
    )
    parser.add_argument(
        "--max-stable-rounds",
        type=int,
        default=6,
        help="Stop after this many scroll rounds without new users",
    )
    parser.add_argument(
        "--max-rounds",
        type=int,
        default=200,
        help="Hard stop for scroll rounds",
    )
    parser.add_argument(
        "--pause",
        type=float,
        default=2.0,
        help="Pause between scrolls in seconds",
    )
    return parser.parse_args()


def build_driver() -> webdriver.Edge:
    user_data_dir = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data")
    options = Options()
    options.add_argument(f"--user-data-dir={user_data_dir}")
    options.add_argument("--profile-directory=Default")
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,2600")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")
    options.add_argument("--disable-dev-shm-usage")
    return webdriver.Edge(options=options)


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def parse_card_text(raw_text: str, fallback_handle: str) -> tuple[str, str]:
    lines = [line.strip() for line in (raw_text or "").splitlines() if line.strip()]
    handle_index = next((i for i, line in enumerate(lines) if line.startswith("@")), None)
    if handle_index is None:
        return fallback_handle, ""

    display_name = normalize_space(" ".join(lines[:handle_index])) or fallback_handle
    bio_lines = []
    for line in lines[handle_index + 1 :]:
        lowered = line.lower()
        if lowered in SKIP_BIO_LINES:
            continue
        bio_lines.append(line)
    bio = normalize_space(" ".join(bio_lines))
    return display_name, bio


def classify_user(display_name: str, screen_name: str, bio: str) -> tuple[str, str]:
    text = f"{display_name} {screen_name} {bio}".lower()
    token_set = set(re.findall(r"[a-z0-9+#@._-]+", text))

    def matches(keyword: str) -> bool:
        keyword = keyword.lower()
        if " " in keyword:
            return keyword in text
        return keyword in token_set

    for category, subcategory, keywords in CATEGORY_RULES:
        if any(matches(keyword) for keyword in keywords):
            return category, subcategory
    return "Other", "General / Unclear"


def collect_visible_cards(driver: webdriver.Edge) -> list[dict]:
    return driver.execute_script(
        r"""
const cards = Array.from(document.querySelectorAll('[data-testid="UserCell"]'));
return cards.map((card) => {
  const links = Array.from(card.querySelectorAll('a[href^="/"]'))
    .map((a) => a.getAttribute('href'))
    .filter(Boolean);
  let handle = "";
  for (const href of links) {
    if (/^\/[A-Za-z0-9_]{1,20}$/.test(href)) {
      handle = href.slice(1);
      break;
    }
  }
  return {
    handle,
    text: card.innerText || "",
  };
});
"""
    )


def ensure_logged_in(driver: webdriver.Edge, username: str) -> None:
    driver.get(f"https://x.com/{username}/following")
    time.sleep(10)
    body_text = driver.execute_script("return document.body ? document.body.innerText : ''")
    if "登录" in body_text and "注册" in body_text:
        raise RuntimeError("Edge profile did not load an authenticated X session.")


def scrape_following(driver: webdriver.Edge, username: str, max_rounds: int, max_stable_rounds: int, pause: float) -> list[UserRecord]:
    ensure_logged_in(driver, username)

    users: dict[str, UserRecord] = {}
    stable_rounds = 0
    last_count = 0

    for round_idx in range(max_rounds):
        for card in collect_visible_cards(driver):
            screen_name = normalize_space(card.get("handle", ""))
            if not screen_name:
                continue
            display_name, bio = parse_card_text(card.get("text", ""), screen_name)
            category, subcategory = classify_user(display_name, screen_name, bio)
            users[screen_name.lower()] = UserRecord(
                screen_name=screen_name,
                display_name=display_name,
                bio=bio,
                category=category,
                subcategory=subcategory,
            )

        current_count = len(users)
        print(f"round={round_idx + 1} users={current_count}")
        sys.stdout.flush()

        if current_count == last_count:
            stable_rounds += 1
        else:
            stable_rounds = 0
        last_count = current_count

        if stable_rounds >= max_stable_rounds:
            break

        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(pause)

    return sorted(
        users.values(),
        key=lambda item: (
            item.category.lower(),
            item.subcategory.lower(),
            item.screen_name.lower(),
        ),
    )


def write_csv(records: list[UserRecord], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "screen_name",
                "display_name",
                "bio",
                "category",
                "subcategory",
            ],
        )
        writer.writeheader()
        for item in records:
            writer.writerow(
                {
                    "screen_name": item.screen_name,
                    "display_name": item.display_name,
                    "bio": item.bio,
                    "category": item.category,
                    "subcategory": item.subcategory,
                }
            )


def main() -> int:
    args = parse_args()
    output_path = Path(args.output).resolve()
    driver = build_driver()
    try:
        records = scrape_following(
            driver,
            username=args.username,
            max_rounds=args.max_rounds,
            max_stable_rounds=args.max_stable_rounds,
            pause=args.pause,
        )
    finally:
        driver.quit()

    write_csv(records, output_path)
    print(f"saved {len(records)} rows to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
