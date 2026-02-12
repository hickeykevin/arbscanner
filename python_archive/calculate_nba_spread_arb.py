import requests
import json

# --- Configuration ---
DK_LIST_URL = "https://sportsbook-nash.draftkings.com/sites/US-MA-SB/api/sportscontent/controldata/league/v1/events"
DK_URL = "https://sportsbook-nash.draftkings.com/sites/US-MA-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets"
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
    return (1 / total_prob - 1) * 100

def normalize_team(name):
    if not name: return ""
    name = name.lower().strip()
    
    replacements = {
        "la lakers": "lakers",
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
        "golden state warrior": "warriors", # handle singular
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
    
    if name in replacements:
        return replacements[name]
    
    parts = name.split()
    if len(parts) > 0:
        res = parts[-1]
        if res.endswith('s'):
            return res[:-1] # strip s for internal matching
        return res
        
    return name

# --- Data Fetching ---

def fetch_dk_spreads():
    params = {
        "isBatchable": "false",
        "templateVars": "42648,4511",
        "eventsQuery": "$filter=leagueId eq '42648' AND clientMetadata/Subcategories/any(s: s/Id eq '4511')",
        "marketsQuery": "$filter=clientMetadata/subCategoryId eq '4511' AND tags/all(t: t ne 'SportcastBetBuilder')",
        "include": "Events",
        "entity": "events"
    }
    try:
        response = requests.get(DK_URL, params=params, headers=DK_HEADERS, timeout=10)
        data = response.json()
        
        events = {e.get('id'): e.get('name') for e in data.get('events', [])}
        markets = data.get('markets', [])
        selections = data.get('selections', [])
        
        results = {}
        for market in markets:
            if market.get('name') == 'Spread':
                e_id = market.get('eventId')
                event_name = events.get(e_id)
                if not event_name: continue
                
                m_id = market.get('id')
                
                event_spreads = {}
                for sel in selections:
                    if sel.get('marketId') == m_id:
                        team = sel.get('label')
                        points = sel.get('points')
                        odds_str = sel.get('displayOdds', {}).get('american', '')
                        if not odds_str: continue
                        odds = int(odds_str.replace('−', '-').replace('+', ''))
                        
                        event_spreads[normalize_team(team)] = {
                            "team": team,
                            "line": points,
                            "odds": odds
                        }
                
                if len(event_spreads) == 2:
                    results[event_name] = event_spreads
        return results
    except Exception as e:
        print(f"Error fetching DK: {e}")
        return {}

def fetch_fd_spreads():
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
        
        results = {}
        for e_id, event in events.items():
            event_name = event.get("name")
            
            spread_market = None
            for m_id, market in markets.items():
                if str(market.get("eventId")) == str(e_id) and market.get("marketType") == "MATCH_HANDICAP_(2-WAY)":
                    spread_market = market
                    break
            
            if spread_market:
                event_spreads = {}
                runners = spread_market.get("runners", [])
                for runner in runners:
                    name = runner.get("runnerName") or runner.get("name")
                    line = runner.get("handicap")
                    odds_obj = runner.get("winRunnerOdds", {}).get("americanDisplayOdds", {})
                    odds = odds_obj.get("americanOdds")
                    
                    # Deduce team name (runners often look like "Team Name -1.5" or just "Team Name")
                    # But it seems FD might have the team name separately or we can clean it.
                    # Based on research output: Runner: USA Stripes (-1.5) @ -113
                    # We need to extract the team name from "Team Name (Line)" or similar.
                    # Actually FD runners often have a 'name' that is just the team.
                    
                    team_clean = name
                    if "(" in name:
                        team_clean = name.split("(")[0].strip()
                    elif " At " in name: # Handle the "Team At Team" format if it appears in runner name
                        pass 
                    
                    event_spreads[normalize_team(team_clean)] = {
                        "team": team_clean,
                        "line": line,
                        "odds": odds
                    }
                
                if len(event_spreads) == 2:
                    results[event_name] = event_spreads
        return results
    except Exception as e:
        print(f"Error fetching FD: {e}")
        return {}

# --- Main Arbitrage Logic ---

def find_arbitrage():
    base_stake = 100
    print(f"Fetching spreads from DraftKings...")
    dk_data = fetch_dk_spreads()
    print(f"Fetching spreads from FanDuel...")
    fd_data = fetch_fd_spreads()
    
    print(f"\nComparing {len(dk_data)} DK games with {len(fd_data)} FD games...")
    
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
    
    print(f"{'GAME':<45} | {'BOOK':<10} | {'TEAM 1':<20} | {'LINE':<6} | {'ODDS':<8}")
    print("-" * 105)
    
    found_any_arb = False
    for dk_name, dk_teams in dk_data.items():
        dk_key = get_match_key(dk_name)
        if dk_key in fd_matches:
            fd_name = fd_matches[dk_key]
            fd_teams = fd_data[fd_name]
            
            # Print Comparison Rows
            teams = list(dk_teams.keys())
            t1, t2 = teams[0], teams[1]
            
            print(f"{dk_name[:45]:<45} | DraftKings | {dk_teams[t1]['team'][:20]:<20} | {dk_teams[t1]['line']:<6} | {dk_teams[t1]['odds']:<+8}")
            print(f"{' ':<45} |            | {dk_teams[t2]['team'][:20]:<20} | {dk_teams[t2]['line']:<6} | {dk_teams[t2]['odds']:<+8}")
            
            if t1 in fd_teams and t2 in fd_teams:
                print(f"{' ':<45} | FanDuel    | {fd_teams[t1]['team'][:20]:<20} | {fd_teams[t1]['line']:<6} | {fd_teams[t1]['odds']:<+8}")
                print(f"{' ':<45} |            | {fd_teams[t2]['team'][:20]:<20} | {fd_teams[t2]['line']:<6} | {fd_teams[t2]['odds']:<+8}")
                
                # Check for Arbitrage: Opposite teams on opposite books
                # Case 1: DK Team 1 / FD Team 2
                # Note: Spread must match for "pure" arbitrage, or we identify "middles"
                
                for my_team, other_team in [(t1, t2), (t2, t1)]:
                    # Pure Arb: Same line, positive total profit
                    if dk_teams[my_team]['line'] == (fd_teams[my_team]['line'] if my_team in fd_teams else None):
                        p = calculate_arb_profit(dk_teams[my_team]['odds'], fd_teams[other_team]['odds'])
                        
                        opp = {
                            "game": dk_name,
                            "profit": p,
                            "leg1": ("DraftKings", dk_teams[my_team]['team'], dk_teams[my_team]['line'], dk_teams[my_team]['odds']),
                            "leg2": ("FanDuel", fd_teams[other_team]['team'], fd_teams[other_team]['line'], fd_teams[other_team]['odds'])
                        }
                        
                        if best_opportunity is None or p > best_opportunity['profit']:
                            best_opportunity = opp
                        
                        if p > 0:
                            found_any_arb = True
                            show_calculation_box(opp, base_stake, "SPREAD ARBITRAGE FOUND")
                    
                    # Middle Check: different lines
                    # If DK Team 1 +6.5 and FD Team 2 -5.5
                    # This is a 1 point middle.
                    elif dk_teams[my_team]['line'] != (fd_teams[my_team]['line'] if my_team in fd_teams else None):
                         # Logic for potential middle could be added here
                         pass

            print("-" * 105)

    if not found_any_arb:
        print("\nNo pure spread arbitrage opportunities found at this moment.")
        if best_opportunity:
            print(f"\nDisplaying math for the best available spread opportunity ({best_opportunity['game']}):")
            show_calculation_box(best_opportunity, base_stake, "BEST AVAILABLE SPREAD OPPORTUNITY")

def show_calculation_box(opp, base_stake, title):
    print("\n" + "╔" + "═" * 70 + "╗")
    print(f"║ {f'!!! {title} !!!':^68} ║")
    profit_str = f"Profit: {opp['profit']:.2f}%"
    print(f"║ {profit_str:^68} ║")
    print("╠" + "═" * 70 + "╣")
    
    b1, t1, l1, o1 = opp['leg1']
    b2, t2, l2, o2 = opp['leg2']
    
    dec1 = american_to_decimal(o1)
    dec2 = american_to_decimal(o2)
    
    s1 = base_stake
    s2 = (s1 * dec1) / dec2
    total = s1 + s2
    payout = s1 * dec1
    profit = payout - total
    
    print(f"║ {f'Bet 1: {b1} {t1} {l1:+} @ {o1:+}':<34} | Stake: ${s1:<10.2f} ║")
    print(f"║ {f'Bet 2: {b2} {t2} {l2:+} @ {o2:+}':<34} | Stake: ${s2:<10.2f} ║")
    print(f"║ {'':<34} | TOTAL: ${total:<10.2f} ║")
    print(f"║ {'':<34} | PROFIT: ${profit:<9.2f} ║")
    print("╚" + "═" * 70 + "╝")

if __name__ == "__main__":
    find_arbitrage()
