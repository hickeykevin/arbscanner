import requests
import json
import time

# --- Configuration ---
DK_LIST_URL = "https://sportsbook-nash.draftkings.com/sites/US-MA-SB/api/sportscontent/controldata/league/v1/events"
DK_PROP_URL = "https://sportsbook-nash.draftkings.com/sites/US-MA-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets"
FD_LIST_URL = "https://api.sportsbook.fanduel.com/sbapi/content-managed-page"
FD_EVENT_URL = "https://api.sportsbook.fanduel.com/sbapi/event-page"
FD_API_KEY = "FhMFpcPWXMeyZxOx"

DK_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
}

FD_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "x-sportsbook-region": "ma",
    "x-sportsbook-client-id": "sportsbook",
}

# --- Utilities ---

def american_to_decimal(american):
    if american > 0:
        return 1 + american / 100
    else:
        return 1 + 100 / abs(american)

def calculate_arb_profit(odds1, odds2):
    dec1 = american_to_decimal(odds1)
    dec2 = american_to_decimal(odds2)
    prob1 = 1 / dec1
    prob2 = 1 / dec2
    total_prob = prob1 + prob2
    return (1 / total_prob - 1) * 100

def normalize_name(name):
    if not name: return ""
    name = name.lower().strip()
    # Remove suffixes
    suffixes = [" jr.", " sr.", " iii", " ii", " iv"]
    for s in suffixes:
        name = name.replace(s, "")
    # Remove punctuation
    name = name.replace(".", "").replace("'", "")
    return name

def normalize_team(name):
    if not name: return ""
    name = name.lower().strip()
    replacements = {
        "la lakers": "los lakers",
        "los angeles lakers": "lakers",
        "la clippers": "clippers",
        "los angeles clippers": "clippers",
        "phi 76ers": "76ers",
        "philadelphia 76ers": "76ers",
        "ny knicks": "knicks",
        "new york knicks": "knicks",
        "okc thunder": "thunder",
        "oklahoma city thunder": "thunder",
        "gs warriors": "warriors",
        "golden state warriors": "warriors",
        "sa spurs": "spurs",
        "san antonio spurs": "spurs",
        "mil bucks": "bucks",
        "milwaukee bucks": "bucks",
        "det pistons": "pistons",
        "detroit pistons": "pistons",
        "tor raptors": "raptors",
        "toronto raptors": "raptors"
    }
    if name in replacements: return replacements[name]
    return name.split()[-1] if name.split() else name

# --- Data Fetching ---

def fetch_dk_player_points():
    url = "https://sportsbook-nash.draftkings.com/sites/US-MA-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets"
    params = {
        "isBatchable": "false",
        "templateVars": "42648,12488",
        "eventsQuery": "$filter=leagueId eq '42648' AND clientMetadata/Subcategories/any(s: s/Id eq '12488')",
        "marketsQuery": "$filter=clientMetadata/subCategoryId eq '12488' AND tags/all(t: t ne 'SportcastBetBuilder')",
        "include": "MarketSplits", 
        "entity": "markets"
    }
    
    response = requests.get(url, params=params, headers=DK_HEADERS, timeout=10)
    response.raise_for_status()
    data = response.json()
    
    selections = data.get("selections", [])
    markets = data.get("markets", [])
    
    # Map MarketId -> Player Name
    market_map = {}
    for m in markets:
        market_map[m["id"]] = m["name"].replace(" Points O/U", "").replace(" Points", "").strip()
    
    player_data = {}
    for sel in selections:
        m_id = sel.get("marketId")
        if m_id not in market_map: continue
        
        player = market_map[m_id]
        p_key = normalize_name(player)
        
        label = sel.get("label")
        line = sel.get("points")
        odds_str = sel.get("displayOdds", {}).get("american", "")
        if not odds_str: continue
        odds = int(odds_str.replace('−', '-').replace('+', ''))
        
        if p_key not in player_data:
            player_data[p_key] = {"name": player, "props": {}}
        
        if line not in player_data[p_key]["props"]:
            player_data[p_key]["props"][line] = {}
        
        player_data[p_key]["props"][line][label] = odds
        
    return player_data

def fetch_fd_player_points():
    # First get event list
    params = {
        "page": "CUSTOM",
        "customPageId": "nba",
        "_ak": FD_API_KEY,
    }
    response = requests.get(FD_LIST_URL, params=params, headers=FD_HEADERS, timeout=10)
    data = response.json()
    events = data.get("attachments", {}).get("events", {})
    
    # Filter for games
    game_event_ids = [e_id for e_id, ev in events.items() if '@' in ev.get('name', '')]
    
    player_data = {}
    for e_id in game_event_ids:
        # Get event-page props
        e_params = {
            "eventId": e_id,
            "tab": "player-points",
            "_ak": FD_API_KEY
        }
        try:
            res = requests.get(FD_EVENT_URL, params=e_params, headers=FD_HEADERS, timeout=10)
            e_data = res.json()
            
            attachments = e_data.get("attachments", {})
            markets = attachments.get("markets", {})
            
            for m_id, m in markets.items():
                m_type = m.get("marketType", "")
                if m_type.startswith("PLAYER_") and m_type.endswith("_TOTAL_POINTS"):
                    # Handicap can be on market or on runners
                    line = m.get("handicap")
                    runners = m.get("runners", [])
                    
                    if line is None and runners:
                        line = runners[0].get("handicap")
                    
                    if line is None: continue
                    
                    if runners:
                        full_name = runners[0].get("runnerName", "")
                        player = full_name.replace(" Over", "").replace(" Under", "").strip()
                        p_key = normalize_name(player)
                        
                        if p_key not in player_data:
                            player_data[p_key] = {"name": player, "props": {}}
                        
                        if line not in player_data[p_key]["props"]:
                            player_data[p_key]["props"][line] = {}
                        
                        for r in runners:
                            label = "Over" if "Over" in r.get("runnerName", "") else "Under"
                            odds = r.get("winRunnerOdds", {}).get("americanDisplayOdds", {}).get("americanOdds")
                            if odds:
                                player_data[p_key]["props"][line][label] = odds
        except:
            continue
    return player_data

# --- Main Arbitrage Logic ---

def find_arbitrage():
    base_stake = 100
    print("Fetching player points from DraftKings...")
    try:
        dk_all = fetch_dk_player_points()
    except Exception as e:
        print(f"DK Fetch Error: {e}")
        dk_all = {}
        
    print("Fetching player points from FanDuel...")
    try:
        fd_all = fetch_fd_player_points()
    except Exception as e:
        print(f"FD Fetch Error: {e}")
        fd_all = {}
        
    print(f"\nComparing {len(dk_all)} DK players with {len(fd_all)} FD players...\n")
    
    print(f"{'PLAYER':<25} | {'BOOK':<10} | {'LINE':<6} | {'OVER':<8} | {'UNDER':<8}")
    print("-" * 70)
    
    best_opportunity = None
    found_any = False
    for p_key, dk_player in dk_all.items():
        if p_key in fd_all:
            fd_player = fd_all[p_key]
            
            # Compare all lines
            for dk_line, dk_odds in dk_player["props"].items():
                for fd_line, fd_odds in fd_player["props"].items():
                    if dk_line is None or fd_line is None: continue
                    
                    # Convert to float for safer comparison
                    try:
                        dkl = float(dk_line)
                        fdl = float(fd_line)
                    except:
                        continue

                    # Matching Line Arbitrage
                    if abs(dkl - fdl) < 0.01:
                        matchups = []
                        
                        # DK Over / FD Under
                        if "Over" in dk_odds and "Under" in fd_odds:
                            matchups.append({
                                "player": dk_player["name"],
                                "type": "DK O / FD U",
                                "overs": ("DraftKings", dk_odds["Over"], dk_line),
                                "unders": ("FanDuel", fd_odds["Under"], fd_line),
                                "profit": calculate_arb_profit(dk_odds["Over"], fd_odds["Under"])
                            })
                        
                        # FD Over / DK Under
                        if "Over" in fd_odds and "Under" in dk_odds:
                            matchups.append({
                                "player": dk_player["name"],
                                "type": "FD O / DK U",
                                "overs": ("FanDuel", fd_odds["Over"], fd_line),
                                "unders": ("DraftKings", dk_odds["Under"], dk_line),
                                "profit": calculate_arb_profit(fd_odds["Over"], dk_odds["Under"])
                            })
                        
                        for opp in matchups:
                            # Update best opportunity
                            if best_opportunity is None or float(opp['profit']) > float(best_opportunity['profit']):
                                best_opportunity = opp
                                # print(f"DEBUG: New Best - {opp['player']} ({opp['profit']:.2f}%)")
                                
                            if opp['profit'] > 0:
                                show_arb(opp, base_stake, "PLAYER PROP ARBITRAGE FOUND")
                                found_any = True

    if not found_any:
        print("\nNo pure arbitrage opportunities found for player points at this moment.")
        if best_opportunity:
             print(f"\nDisplaying math for the best available opportunity ({best_opportunity['player']}):")
             show_arb(best_opportunity, base_stake, "BEST AVAILABLE OPPORTUNITY")

def show_arb(opp, base_stake, title):
    # Unpack
    player = opp['player']
    o_book, o_odds, o_line = opp['overs']
    u_book, u_odds, u_line = opp['unders']
    profit = opp['profit']

    print("\n" + "╔" + "═" * 70 + "╗")
    print(f"║ {f'!!! {title} !!!':^68} ║")
    print(f"║ {player:^68} ║")
    profit_str = f"Profit: {profit:.2f}%"
    print(f"║ {profit_str:^68} ║")
    print("╠" + "═" * 70 + "╣")
    
    dec1 = american_to_decimal(o_odds)
    dec2 = american_to_decimal(u_odds)
    
    s1 = base_stake
    s2 = (s1 * dec1) / dec2
    total = s1 + s2
    payout = s1 * dec1
    net_profit = payout - total
    
    print(f"║ {f'Bet 1: {o_book} Over {o_line} @ {o_odds:+}':<34} | Stake: ${s1:<10.2f} ║")
    print(f"║ {f'Bet 2: {u_book} Under {o_line} @ {u_odds:+}':<34} | Stake: ${s2:<10.2f} ║")
    print(f"║ {'':<34} | TOTAL: ${total:<10.2f} ║")
    print(f"║ {'':<34} | PROFIT: ${net_profit:<9.2f} ║")
    print("╚" + "═" * 70 + "╝")

if __name__ == "__main__":
    find_arbitrage()
