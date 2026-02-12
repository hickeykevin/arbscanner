import requests
import json

# --- Configuration ---
DK_TOTALS_URL = "https://sportsbook-nash.draftkings.com/sites/US-MA-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets"
FD_LIST_URL = "https://api.sportsbook.fanduel.com/sbapi/content-managed-page"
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
    if total_prob < 1:
        return ((1 / total_prob) - 1) * 100
    return (1 / total_prob - 1) * 100

def normalize_team(name):
    """Normalize team names for better matching (lowercase, strip, handle common variations)"""
    if not name: return ""
    name = name.lower().strip()
    
    # Common abbreviations and city-only names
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
        "toronto raptors": "raptors",
        "dal mavericks": "mavericks",
        "dallas mavericks": "mavericks",
        "phx suns": "suns",
        "phoenix suns": "suns",
        "hou rockets": "rockets",
        "houston rockets": "rockets",
        "ind pacers": "pacers",
        "indiana pacers": "pacers",
        "orl magic": "magic",
        "orlando magic": "magic"
    }
    
    # If the name is in replacements, return the value
    if name in replacements:
        return replacements[name]
    
    # Otherwise, try to extract the mascot name (last word)
    parts = name.split()
    if len(parts) > 0:
        return parts[-1]
        
    return name

# --- Data Fetching ---

def fetch_dk_totals():
    params = {
        "isBatchable": "false",
        "templateVars": "42648,4511",
        "eventsQuery": "$filter=leagueId eq '42648' AND clientMetadata/Subcategories/any(s: s/Id eq '4511')",
        "marketsQuery": "$filter=clientMetadata/subCategoryId eq '4511' AND tags/all(t: t ne 'SportcastBetBuilder')",
        "include": "Events",
        "entity": "events"
    }
    try:
        response = requests.get(DK_TOTALS_URL, params=params, headers=DK_HEADERS, timeout=10)
        data = response.json()
        
        events = {e.get('id'): e.get('name') for e in data.get('events', [])}
        markets = data.get('markets', [])
        selections = data.get('selections', [])
        
        results = {}
        for market in markets:
            if market.get('name') in ['Total', 'Game Total']:
                e_id = market.get('eventId')
                event_name = events.get(e_id)
                if not event_name: continue
                
                m_id = market.get('id')
                line = market.get('line')
                
                over_odds = None
                under_odds = None
                
                for sel in selections:
                    if sel.get('marketId') == m_id:
                        label = sel.get('label')
                        odds_str = sel.get('displayOdds', {}).get('american', '')
                        if not odds_str: continue
                        odds = int(odds_str.replace('−', '-').replace('+', ''))
                        
                        if label == 'Over': over_odds = odds
                        elif label == 'Under': under_odds = odds
                        if line is None: line = sel.get('points')
                
                if over_odds is not None and under_odds is not None:
                    results[event_name] = {
                        "line": line,
                        "over": over_odds,
                        "under": under_odds
                    }
        return results
    except Exception as e:
        print(f"Error fetching DK: {e}")
        return {}

def fetch_fd_totals():
    params = {
        "page": "CUSTOM",
        "customPageId": "nba",
        "pbHorizontal": "false",
        "_ak": FD_API_KEY,
        "timezone": "America/New_York"
    }
    try:
        response = requests.get(FD_LIST_URL, params=params, headers=FD_HEADERS, timeout=10)
        data = response.json()
        
        attachments = data.get("attachments", {})
        events = attachments.get("events", {})
        markets = attachments.get("markets", {})
        selections = attachments.get("selections", {})
        
        results = {}
        for e_id, event in events.items():
            event_name = event.get("name")
            
            total_market = None
            for m_id, market in markets.items():
                if str(market.get("eventId")) == str(e_id) and market.get("marketType") in ["TOTAL_POINTS_(OVER/UNDER)", "TOTAL_POINTS"]:
                    total_market = market
                    break
            
            if total_market:
                over_odds = None
                under_odds = None
                line = None
                
                # Get selections from 'runners' list
                runners = total_market.get("runners", [])
                for runner in runners:
                    name = runner.get("runnerName") or runner.get("name")
                    line = runner.get("handicap")
                    
                    # Get odds
                    odds_obj = runner.get("winRunnerOdds", {}).get("americanDisplayOdds", {})
                    odds = odds_obj.get("americanOdds")
                    
                    if name == "Over": over_odds = odds
                    elif name == "Under": under_odds = odds
                
                if over_odds is not None and under_odds is not None:
                    results[event_name] = {
                        "line": line,
                        "over": over_odds,
                        "under": under_odds
                    }
        return results
    except Exception as e:
        print(f"Error fetching FD: {e}")
        return {}

# --- Main Arbitrage Logic ---

def find_arbitrage():
    base_stake = 100
    print(f"Fetching totals from DraftKings...")
    dk_data = fetch_dk_totals()
    print(f"Fetching totals from FanDuel...")
    fd_data = fetch_fd_totals()
    
    print(f"\nComparing {len(dk_data)} DK games with {len(fd_data)} FD games...")
    print(f"Targeting guaranteed profit across markers.\n")
    
    # Track the single best opportunity found
    best_opportunity = None
    
    # Normalize and Match
    def get_match_key(name):
        parts = []
        if '@' in name: parts = name.split('@')
        elif 'at' in name: parts = name.split(' at ')
        elif 'vs' in name: parts = name.split(' vs ')
        
        if len(parts) == 2:
            team1 = normalize_team(parts[0])
            team2 = normalize_team(parts[1])
            return tuple(sorted([team1, team2]))
        return tuple([normalize_team(name)])

    fd_matches = {get_match_key(name): name for name in fd_data}
    
    print(f"{'GAME':<45} | {'BOOK':<10} | {'LINE':<6} | {'OVER':<8} | {'UNDER':<8}")
    print("-" * 85)
    
    found_any_arb = False
    for dk_name, dk_info in dk_data.items():
        dk_key = get_match_key(dk_name)
        if dk_key in fd_matches:
            fd_name = fd_matches[dk_key]
            fd_info = fd_data[fd_name]
            
            # Print Comparison Row
            print(f"{dk_name[:45]:<45} | DraftKings | {dk_info['line']:<6} | {dk_info['over']:<+8} | {dk_info['under']:<+8}")
            print(f"{' ':<45} | FanDuel    | {fd_info['line']:<6} | {fd_info['over']:<+8} | {fd_info['under']:<+8}")
            
            # Potential Matchups
            matchups = []
            
            # Scenario 1: DK Over / FD Under
            p1 = calculate_arb_profit(dk_info['over'], fd_info['under'])
            matchups.append({
                "game": dk_name,
                "overs": ("DraftKings", dk_info['over'], dk_info['line']),
                "unders": ("FanDuel", fd_info['under'], fd_info['line']),
                "profit": p1
            })
            
            # Scenario 2: FD Over / DK Under
            p2 = calculate_arb_profit(fd_info['over'], dk_info['under'])
            matchups.append({
                "game": fd_name,
                "overs": ("FanDuel", fd_info['over'], fd_info['line']),
                "unders": ("DraftKings", dk_info['under'], dk_info['line']),
                "profit": p2
            })

            for opp in matchups:
                # Track best overall
                if best_opportunity is None or opp['profit'] > best_opportunity['profit']:
                    best_opportunity = opp
                
                # If it's a real arb, show it immediately
                if opp['profit'] > 0:
                    found_any_arb = True
                    show_calculation_box(opp, base_stake, "ARBITRAGE OPPORTUNITY FOUND")
            
            # Check for Middles (if lines are different)
            if dk_info['line'] != fd_info['line']:
                print(f"   [MIDDLE OPPORTUNITY] Lines differ: DK {dk_info['line']} vs FD {fd_info['line']}")
            
            print("-" * 85)

    if not found_any_arb:
        print("\nNo pure arbitrage opportunities found at this moment.")
        if best_opportunity:
            print(f"\nDisplaying math for the best available opportunity ({best_opportunity['game']}):")
            show_calculation_box(best_opportunity, base_stake, "BEST AVAILABLE OPPORTUNITY")

def show_calculation_box(opp, base_stake, title):
    print("\n" + "╔" + "═" * 70 + "╗")
    print(f"║ {f'!!! {title} !!!':^68} ║")
    profit_str = f"Profit: {opp['profit']:.2f}%"
    print(f"║ {profit_str:^68} ║")
    print("╠" + "═" * 70 + "╣")
    
    # Calculation Details
    o_book, o_odds, o_line = opp['overs']
    u_book, u_odds, u_line = opp['unders']
    
    dec1 = american_to_decimal(o_odds)
    dec2 = american_to_decimal(u_odds)
    
    s1 = base_stake
    s2 = (s1 * dec1) / dec2
    total = s1 + s2
    payout = s1 * dec1
    profit = payout - total
    
    print(f"║ {f'Bet 1: {o_book} Over {o_line} @ {o_odds:+}':<34} | Stake: ${s1:<10.2f} ║")
    print(f"║ {f'Bet 2: {u_book} Under {u_line} @ {u_odds:+}':<34} | Stake: ${s2:<10.2f} ║")
    print(f"║ {'':<34} | TOTAL: ${total:<10.2f} ║")
    print(f"║ {'':<34} | PROFIT: ${profit:<9.2f} ║")
    print("╚" + "═" * 70 + "╝")

if __name__ == "__main__":
    find_arbitrage()
