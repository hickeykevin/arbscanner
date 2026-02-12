import requests
import json
import time

# FanDuel API Config
API_KEY = "FhMFpcPWXMeyZxOx"
LIST_URL = "https://api.sportsbook.fanduel.com/sbapi/content-managed-page"
EVENT_URL = "https://api.sportsbook.fanduel.com/sbapi/event-page"

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "x-sportsbook-region": "ma",
    "x-sportsbook-client-id": "sportsbook",
}

def get_fd_player_points():
    try:
        # 1. Fetch NBA slate to get event IDs
        print("Fetching NBA games list from FanDuel...")
        params = {
            "page": "CUSTOM",
            "customPageId": "nba",
            "pbHorizontal": "false",
            "_ak": API_KEY,
            "timezone": "America/New_York"
        }
        response = requests.get(LIST_URL, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        events = data.get("attachments", {}).get("events", {})
        # Filter for actual games (names containing '@' or 'at')
        game_events = {id: ev for id, ev in events.items() if '@' in ev.get('name', '') or ' at ' in ev.get('name', '')}
        event_ids = list(game_events.keys())

        if not event_ids:
             print("No NBA games found.")
             # Print sample names to see what we have
             print(f"Sample event names: {[ev.get('name') for ev in list(events.values())[:5]]}")
             return

        print(f"Found {len(event_ids)} games: {[game_events[id].get('name') for id in event_ids]}")
        print(f"\n{'PLAYER':<30} | {'LINE':<12} | {'ODDS':<10}")
        print("-" * 60)

        # 2. Iterate through events and fetch player points
        for event_id in event_ids:
            # print(f"Fetching points for event {event_id}...")
            event_params = {
                "_ak": API_KEY,
                "eventId": event_id,
                "tab": "player-points",
                "useCombinedTouchdownsVirtualMarket": "true",
                "useQuickBets": "true"
            }
            
            try:
                e_response = requests.get(EVENT_URL, params=event_params, headers=headers, timeout=10)
                e_response.raise_for_status()
                e_data = e_response.json()
                
                attachments = e_data.get("attachments", {})
                markets = attachments.get("markets", {})
                selections = attachments.get("selections", {})
                
                for m_id, market in markets.items():
                    m_type = market.get("marketType", "")
                    if m_type.startswith("PLAYER_") and m_type.endswith("_TOTAL_POINTS"):
                        market_name = market.get("marketName") or market.get("name")
                        
                        # Get selections from 'runners' list
                        runners = market.get("runners", [])
                        for runner in runners:
                            full_runner_name = runner.get("runnerName") or runner.get("name")
                            # The runnerName is often "Player Name Over" or "Player Name Under"
                            # We can extract the label and clean the player name
                            label = "Over" if " Over" in full_runner_name else "Under" if " Under" in full_runner_name else full_runner_name
                            player_name = full_runner_name.replace(" Over", "").replace(" Under", "").strip()
                            
                            line = runner.get("handicap")
                            
                            # Get odds
                            odds_obj = runner.get("winRunnerOdds", {}).get("americanDisplayOdds", {})
                            odds = odds_obj.get("americanOdds")
                            if odds is None:
                                odds = "N/A"
                            else:
                                odds = f"+{odds}" if odds > 0 else str(odds)

                            print(f"{player_name:<30} | {label} {line:<6} | {odds:<10}")
                
            except Exception as e:
                # print(f"Error fetching points for event {event_id}: {e}")
                pass

    except Exception as e:
        print(f"Error fetching FanDuel data: {e}")

if __name__ == "__main__":
    get_fd_player_points()
