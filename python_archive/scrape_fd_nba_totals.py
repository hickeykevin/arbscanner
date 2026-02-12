import requests
import json

# FanDuel API Config
API_KEY = "FhMFpcPWXMeyZxOx"
URL = "https://api.sportsbook.fanduel.com/sbapi/content-managed-page"

params = {
    "page": "CUSTOM",
    "customPageId": "nba",
    "pbHorizontal": "false",
    "_ak": API_KEY,
    "timezone": "America/New_York"
}

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "x-sportsbook-region": "ma",
    "x-sportsbook-client-id": "sportsbook",
}

def get_fd_nba_totals():
    try:
        print("Fetching NBA totals from FanDuel...")
        response = requests.get(URL, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        attachments = data.get("attachments", {})
        events = attachments.get("events", {})
        markets = attachments.get("markets", {})
        selections = attachments.get("selections", {})

        print(f"Found {len(events)} games.")
        print(f"\n{'GAME':<50} | {'LINE':<6} | {'ODDS (O/U)':<15}")
        print("-" * 75)

        # Iterate through events
        for event_id, event in events.items():
            event_name = event.get("name")
            
            # Find the "Total Points" market for this event
            total_market = None
            for m_id, market in markets.items():
                if str(market.get("eventId")) == str(event_id) and market.get("marketType") == "TOTAL_POINTS_(OVER/UNDER)":
                    total_market = market
                    break
            
            if total_market:
                m_id = total_market.get("marketId")
                line = total_market.get("currentLine")
                
                over_odds = "N/A"
                under_odds = "N/A"
                
                # Find selections for this market
                for s_id, selection in selections.items():
                    if str(selection.get("marketId")) == str(m_id):
                        name = selection.get("name")
                        odds = selection.get("displayOdds", {}).get("american", "N/A")
                        
                        if name == "Over":
                            over_odds = odds
                        elif name == "Under":
                            under_odds = odds
                
                print(f"{event_name:<50} | {str(line):<6} | O {over_odds} / U {under_odds}")

    except Exception as e:
        print(f"Error fetching FanDuel data: {e}")

if __name__ == "__main__":
    get_fd_nba_totals()
