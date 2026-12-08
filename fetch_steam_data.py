import html
import re
import time

import pandas as pd
import requests

NUM_GAMES = 10000

SEARCH_URL = "https://store.steampowered.com/search/results/"
SPY_URL = "https://steamspy.com/api.php"
STORE_URL = "https://store.steampowered.com/api/appdetails"
OUTPUT_FILE = "data/steam_games.xlsx"


def get_json(url, params):
    """GET request that returns JSON. If we get rate limited, wait and try again."""
    for _ in range(5):
        try:
            data = requests.get(url, params=params, timeout=30).json()
            # store API returns null when rate limited
            if data is not None:  
                return data
        except (requests.RequestException, ValueError):
            pass
        print("  request failed, waiting 60 seconds...")
        time.sleep(60)
    return {}


def get_game_list():
    """Go through every page of Steam search and keep the games with the most reviews."""
    games = {}
    start = 0
    total = 1
    while start < total:
        data = get_json(SEARCH_URL, {"start": start, "count": 100, "sort_by": "Reviews_DESC",
                                     "category1": 998, "infinite": 1, "cc": "us", "l": "english"})
        total = data["total_count"]

        # each result is an <a> tag with the appid, name and a review tooltip
        rows = re.findall(r'data-ds-appid="(\d+)"(.*?)</a>', data["results_html"], re.S)
        for appid, body in rows:
            name = re.search(r'<span class="title">([^<]*)</span>', body)
            reviews = re.search(r'of the ([\d,]+) user reviews', html.unescape(body))
            games[appid] = {
                "appid": int(appid),
                "name": html.unescape(name.group(1)) if name else None,
                "review_count": int(reviews.group(1).replace(",", "")) if reviews else 0,
            }

        start += 100
        print(f"Search page {start // 100} of {(total + 99) // 100}")
        time.sleep(1)

    games = sorted(games.values(), key=lambda g: g["review_count"], reverse=True)
    return games[:NUM_GAMES]


def main():
    games = get_game_list()

    rows, genre_rows, tag_rows = [], [], []
    for rank, game in enumerate(games, 1):
        appid = game["appid"]
        print(f"{rank}/{len(games)}  {game['name']}")

        spy = get_json(SPY_URL, {"request": "appdetails", "appid": appid})
        store = get_json(STORE_URL, {"appids": appid, "cc": "us", "l": "en"})
        store = store.get(str(appid), {}).get("data", {})
        time.sleep(1.6) 

        if store.get("type", "game") != "game":
            continue

        genres = [g["description"] for g in store.get("genres", [])]
        tags = list(spy.get("tags") or {})[:10]
        pos = spy.get("positive") or 0
        neg = spy.get("negative") or 0
        owners = spy.get("owners", "")
        low, high = [int(x.replace(",", "")) for x in owners.split("..")] if owners else (None, None)

        rows.append({
            "appid": appid,
            "name": game["name"],
            "developer": spy.get("developer"),
            "publisher": spy.get("publisher"),
            "release_date": store.get("release_date", {}).get("date"),
            "genres": ", ".join(genres),
            "primary_genre": genres[0] if genres else None,
            "top_tags": ", ".join(tags),
            "price_usd": int(spy.get("price") or 0) / 100,
            "initial_price_usd": int(spy.get("initialprice") or 0) / 100,
            "is_free": store.get("is_free"),
            "owners_range": owners,
            "owners_low": low,
            "owners_high": high,
            "owners_mid": (low + high) / 2 if low is not None else None,
            "positive_reviews": pos,
            "negative_reviews": neg,
            "total_reviews": pos + neg,
            "positive_ratio": round(pos / (pos + neg), 4) if pos + neg else None,
            "metacritic": store.get("metacritic", {}).get("score"),
            "recommendations": store.get("recommendations", {}).get("total"),
            "avg_playtime_hrs": round((spy.get("average_forever") or 0) / 60, 1),
            "median_playtime_hrs": round((spy.get("median_forever") or 0) / 60, 1),
            "peak_ccu": spy.get("ccu"),
            "required_age": store.get("required_age"),
            "windows": store.get("platforms", {}).get("windows"),
            "mac": store.get("platforms", {}).get("mac"),
            "linux": store.get("platforms", {}).get("linux"),
            "categories": ", ".join(c["description"] for c in store.get("categories", [])),
            "num_languages": len(spy.get("languages", "").split(",")) if spy.get("languages") else 0,
            "review_rank": rank,
            "store_url": f"https://store.steampowered.com/app/{appid}",
        })
        for genre in genres:
            genre_rows.append({"appid": appid, "name": game["name"], "genre": genre})
        for tag in tags:
            tag_rows.append({"appid": appid, "name": game["name"], "tag": tag, "votes": spy["tags"][tag]})

    games_df = pd.DataFrame(rows)
    genres_df = pd.DataFrame(genre_rows)
    tags_df = pd.DataFrame(tag_rows)

    dates = pd.to_datetime(games_df["release_date"], format="mixed", errors="coerce")
    games_df["release_date"] = dates.dt.date
    games_df.insert(5, "release_year", dates.dt.year)

    # averages for each genre
    summary_df = (genres_df.merge(games_df, on=["appid", "name"])
                  .groupby("genre")
                  .agg(num_games=("appid", "count"),
                       median_price_usd=("price_usd", "median"),
                       median_owners=("owners_mid", "median"),
                       median_positive_ratio=("positive_ratio", "median"),
                       median_playtime_hrs=("median_playtime_hrs", "median"),
                       avg_metacritic=("metacritic", "mean"))
                  .round(3)
                  .sort_values("num_games", ascending=False)
                  .reset_index())

    with pd.ExcelWriter(OUTPUT_FILE) as writer:
        games_df.to_excel(writer, sheet_name="games", index=False)
        genres_df.to_excel(writer, sheet_name="game_genres", index=False)
        tags_df.to_excel(writer, sheet_name="game_tags", index=False)
        summary_df.to_excel(writer, sheet_name="genre_summary", index=False)

    print(f"Done! Saved {len(games_df)} games to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
