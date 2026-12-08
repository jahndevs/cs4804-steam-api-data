# CS4804 - Steam Game Data Collection
This is apart of a larger CS4804 Data Visualization project. This code collects data on top 10,000 Steam games (ranked by # of user reviews). It will be used to design and create creative visualizations!

## Different Data Sources
While researching, impossible to gather all the data we needed from one source so we used 3 different ones.

1. **Stem Store Search** - every game with a review score with its review count and % positive.
2. **SteamSpy API** - owner estimate, positive/negative reviews, playtime, peak players (CCU), price, user tags, languages
3. **Steam Store API** - release date, genres, Metacritic score, categories, platforms, is_free, required age, type (drops non-games in script, only use for this really)

## The Process
- Steps 2 and 3 run in parallel with rate limits being respected.
- 10K games takes ~5.5-6 hours average.

To run after installing requirements.txt, just run `python fetch_steam_data.py`

## Excel Output
We wanted an excel output format to be able to view easily in Google Sheets or Excel.

It is formatted as such:
`games` (one row per game), `game_genres`, and `game_tags` (one row per game-genre / game-tag pair), `genre_summary` (medians per genre).

## Some Data Issues
- ~18% of gams have no SteamSpy data (I see it's mostly new releases when queried)
- Playtime extreme outliers lol (Mortal Online 2 has 13,517 hours)
