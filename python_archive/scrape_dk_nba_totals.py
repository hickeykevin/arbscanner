import requests
import json
import time

# URLs and Headers
# This is the exact endpoint for "Game Lines" (Spread, Total, Moneyline) for NBA (League ID 42648)
url = "https://sportsbook-nash.draftkings.com/sites/US-MA-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets"

# Query parameters carefully replicated from browser inspection
params = {
    "isBatchable": "false",
    "templateVars": "42648,4511", # LeagueId, SubcategoryId (4511 = Game Lines)
    "eventsQuery": "$filter=leagueId eq '42648' AND clientMetadata/Subcategories/any(s: s/Id eq '4511')",
    "marketsQuery": "$filter=clientMetadata/subCategoryId eq '4511' AND tags/all(t: t ne 'SportcastBetBuilder')",
    "include": "Events",
    "entity": "events"
}

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Origin": "https://sportsbook.draftkings.com",
    "Referer": "https://sportsbook.draftkings.com/",
}

def get_nba_totals():
    try:
        print(f"Fetching data from DraftKings API...")
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        # 1. Parse Events (Games) to map EventId -> Game Name
        events_map = {}
        if "events" in data:
            for event in data["events"]:
                try:
                    # maintain compatibility if key is strictly capitalized or not
                    event_id = event.get("eventId") or event.get("id")
                    name = event.get("name")
                    status = event.get("eventStatus", {}).get("state")
                    if event_id:
                         events_map[event_id] = {"name": name, "status": status}
                except Exception as e:
                    print(f"Error parsing event: {e}")
                
        print(f"Found {len(events_map)} games.")

        # 2. Parse Markets and Selections
        if "markets" not in data:
            print("No markets found in response.")
            return

        # Attempt to map markets to events and organize selections
        market_to_event = {}
        markets = {}
        
        if "markets" in data:
            for market in data["markets"]:
                m_id = market.get("id")
                e_id = market.get("eventId")
                name = market.get("name") # e.g. "Total"
                line = market.get("line") # Sometimes here
                
                if m_id and e_id:
                    market_to_event[m_id] = e_id
                    markets[m_id] = {"name": name, "line": line, "selections": []}

        # Associate selections with markets
        if "selections" in data:
            for selection in data["selections"]:
                m_id = selection.get("marketId")
                if m_id in markets:
                    markets[m_id]["selections"].append(selection)

        # Iterate events and find totals
        print("\n--- NBA TOTALS ---")
        print(f"{'GAME':<40} | {'LINE':<6} | {'ODDS (O/U)':<15}")
        print("-" * 65)

        for event_id, event_info in events_map.items():
            # Find markets for this event
            event_markets = [m for m_id, m in markets.items() if market_to_event.get(m_id) == event_id]
            
            # Look for "Total" market
            found_total = False
            for market in event_markets:
                # DraftKings sometimes calls it "Total" or "Game Total"
                if market["name"] in ["Total", "Game Total"]:
                    line = market.get("line")
                    if line is None:
                        line = "N/A"
                        
                    over_odds = "N/A"
                    under_odds = "N/A"
                    
                    for sel in market["selections"]:
                        label = sel.get("label")
                        
                        # Get display odds (American)
                        odds = "N/A"
                        if "displayOdds" in sel:
                             odds = sel["displayOdds"].get("american")
                        elif "trueOdds" in sel:
                             odds = f"{sel['trueOdds']:.2f}"
                        
                        # The line is often in the selection 'points' field if not in market
                        if "points" in sel and line == "N/A":
                             line = sel["points"]
                        elif "line" in sel and line == "N/A":
                             line = sel["line"]

                        if label == "Over":
                            over_odds = odds
                        elif label == "Under":
                            under_odds = odds
                            
                    print(f"{event_info['name']:<40} | {str(line):<6} | O {over_odds} / U {under_odds}")
                    found_total = True
            
            if not found_total:
                 # print(f"No total found for {event_info['name']}")
                 pass

    except requests.exceptions.RequestException as e:
        print(f"Error fetching data: {e}")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    get_nba_totals()
