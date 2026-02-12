import requests
import json

# Configuration
# NBA League ID: 42648
LEAGUE_ID = "42648"
# Subcategory: Player Points (found via research)
SUBCATEGORY_ID = "12488" 

# League-wide endpoint is more robust than single event endpoint
url = "https://sportsbook-nash.draftkings.com/sites/US-MA-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets"

params = {
    "isBatchable": "false",
    "templateVars": f"{LEAGUE_ID},{SUBCATEGORY_ID}",
    "eventsQuery": f"$filter=leagueId eq '{LEAGUE_ID}' AND clientMetadata/Subcategories/any(s: s/Id eq '{SUBCATEGORY_ID}')",
    "marketsQuery": f"$filter=clientMetadata/subCategoryId eq '{SUBCATEGORY_ID}' AND tags/all(t: t ne 'SportcastBetBuilder')",
    "include": "MarketSplits", 
    "entity": "markets"
}

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Origin": "https://sportsbook.draftkings.com",
    "Referer": "https://sportsbook.draftkings.com/leagues/basketball/nba",
}

def get_player_points():
    try:
        print(f"Fetching Player Points for all NBA games...")
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        selections = data.get("selections", [])
        markets = data.get("markets", [])
        
        if not selections:
            print("No player points selections found. The games might not have player props available yet.")
            return

        # Map MarketId -> Market Name (Player Name)
        market_map = {}
        for market in markets:
            market_map[market["id"]] = market["name"]

        print(f"\n{'PLAYER':<30} | {'LINE':<12} | {'ODDS':<10}")
        print("-" * 60)

        # Iterate selections and map back to market name
        # We'll group by player (market_name) to keep it clean
        for sel in selections:
            market_id = sel.get("marketId")
            if not market_id or market_id not in market_map:
                continue

            market_name = market_map[market_id]
            
            # Label (Over/Under)
            label = sel.get("label")
            odds = "N/A"
            line = "N/A"
            
            if "displayOdds" in sel:
                odds = sel["displayOdds"].get("american")
            elif "trueOdds" in sel:
                odds = f"{sel['trueOdds']:.2f}"
            
            # Line (Points)
            if "points" in sel:
                line = sel["points"]
            elif "line" in sel:
                 line = sel["line"]

            # Clean Name (Remove "Points O/U")
            clean_name = market_name.replace(" Points O/U", "").replace(" Points", "").strip()

            print(f"{clean_name:<30} | {label} {line:<6} | {odds:<10}")

        print(f"\nTotal selections found: {len(selections)}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    get_player_points()
