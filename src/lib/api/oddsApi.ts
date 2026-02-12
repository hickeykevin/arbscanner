import axios from "axios";
import { ArbOpportunity } from "@/lib/types";
import { decimalToAmerican } from "@/lib/core/calculator";

// Types matching the raw API response from Odds-API.io
interface ApiArbResponse {
    event: {
        id: string | number;
        name: string;
        start: string;
        league: { name: string } | string; // API docs show string in example, but interface might be object. Let's handle both.
        sport: string;
        home: string;
        away: string;
        date: string; // "2026-02-07T14:48:38.257Z"
    };
    legs: {
        bookmaker: string;
        price: number;
        odds: number; // Docs say 'odds' in legs
        label: string;
        side: string; // e.g. 'home', 'away'
        market_key: string;
        market_type: string;
    }[];
    profitMargin: number; // Docs say profitMargin (camelCase)
    id: string; // Arb ID
    createdAt: string;
}

export const fetchArbitrageOpportunities = async (): Promise<ArbOpportunity[]> => {
    try {
        // We call our own Next.js API route as a proxy
        const response = await axios.get("/api/arbitrage");

        // Normalize data
        const data = response.data;
        if (!Array.isArray(data)) {
            console.error("Unexpected API response format:", data);
            return [];
        }

        return data.map((arb: any) => {
            // Mapping based on verified docs: https://docs.odds-api.io/api-reference/arbitrage-bets/get-arbitrage-betting-opportunities

            // Event Details
            const eventObj = arb.event || {};
            const homeTeam = eventObj.home || eventObj.home_team || "Unknown Home";
            const awayTeam = eventObj.away || eventObj.away_team || "Unknown Away";

            // League can be a string or object depending on endpoint/version, safest to check
            const league = typeof eventObj.league === 'object' ? eventObj.league?.name : eventObj.league;

            // Smart Market Naming Helper
            const getSmartMarketName = (sport: string, market: string): string => {
                if (!market.includes("Totals")) return market;

                const s = sport.toLowerCase();
                if (s.includes("basketball") || s.includes("nba") || s.includes("ncaa")) return "Total Points";
                if (s.includes("soccer") || s.includes("football")) return "Total Goals";
                if (s.includes("hockey") || s.includes("nhl")) return "Total Goals";
                if (s.includes("baseball") || s.includes("mlb")) return "Total Runs";
                if (s.includes("tennis")) return "Total Games";
                if (s.includes("mma") || s.includes("ufc")) return "Total Rounds";
                if (s.includes("american football") || s.includes("nfl")) return "Total Points";

                return "Total Score"; // Default fallback
            };

            // Market Naming
            const marketObj = arb.market || {};
            let marketBaseName = marketObj.name || "Moneyline";
            const handicap = marketObj.hdp;

            // Enhance "Totals" with specific context
            if (marketBaseName === "Totals") {
                marketBaseName = getSmartMarketName(eventObj.sport || "", marketBaseName);
            }

            // If handicap exists, append it to market name for clarity (e.g. "Total Points 210.5")
            // Unless it's already in the name
            const marketName = (handicap && !marketBaseName.includes(String(handicap)))
                ? `${marketBaseName} ${handicap}`
                : marketBaseName;

            return {
                id: arb.id || `${eventObj.id}-${Date.now()}`,
                event: {
                    id: String(eventObj.id) || "unknown",
                    sport: eventObj.sport || "Unknown Sport",
                    league: league || "Unknown League",
                    homeTeam: homeTeam,
                    awayTeam: awayTeam,
                    startDate: eventObj.date || eventObj.start || new Date().toISOString()
                },
                market: marketName,
                profitPercent: arb.profitMargin || 0,
                timestamp: arb.updatedAt || new Date().toISOString(),
                outcomes: arb.legs.map((leg: any) => {
                    // Docs show 'odds' property. 'price' might also exist.
                    const priceVal = leg.odds !== undefined ? leg.odds : leg.price;
                    const price = Number(priceVal);

                    // Determine Outcome Name
                    let outcomeName = leg.label;
                    if (!outcomeName) {
                        if (leg.side === 'home') outcomeName = homeTeam;
                        else if (leg.side === 'away') outcomeName = awayTeam;
                        else if (leg.side === 'draw') outcomeName = "Draw";
                        else if (leg.side === 'over') outcomeName = handicap ? `Over ${handicap}` : "Over";
                        else if (leg.side === 'under') outcomeName = handicap ? `Under ${handicap}` : "Under";
                        else outcomeName = leg.side || "Unknown";
                    }

                    return {
                        name: outcomeName,
                        price: isNaN(price) ? 0 : decimalToAmerican(price),
                        priceFormat: 'american', // Convert to American for UI
                        sportsbookId: leg.bookmaker, // Docs show 'bookmaker'
                        impliedProbability: price > 0 ? (1 / price) * 100 : 0,
                        link: leg.href // Direct link to bet from API
                    };
                })
            };
        });

    } catch (error) {
        console.error("Failed to fetch arbs:", error);
        return [];
    }
};
