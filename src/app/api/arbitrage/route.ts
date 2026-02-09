import { NextResponse } from "next/server";
import axios from "axios";

// This runs on the server, so it can access process.env.ODDS_IO_API_KEY
export const dynamic = 'force-dynamic'; // Prevent caching
const API_KEY = process.env.ODDS_IO_API_KEY;
const BASE_URL = "https://api.odds-api.io/v3/arbitrage-bets";

export async function GET(request: Request) {
    if (!API_KEY) {
        return NextResponse.json(
            { error: "Configuration Error: ODDS_IO_API_KEY is missing on the server." },
            { status: 500 }
        );
    }

    try {
        // FREE PLAN LIMIT: Max 2 bookmakers.
        // If we send more, we get 403 Forbidden.
        // We will stick to the 2 most popular US books for the free plan.
        // Users on paid plans can uncomment the extended list.

        // const bookmakers = "DraftKings,FanDuel,BetMGM,Caesars,BetRivers,Bovada,BetOnline.ag"; // PAID PLAN
        const bookmakers = "DraftKings,FanDuel"; // FREE PLAN SAFE LIST

        // Call the external API from the server
        const response = await axios.get(BASE_URL, {
            params: {
                apiKey: API_KEY, // Query param
                bookmakers: bookmakers,
                includeEventDetails: "true", // Required to get team names/league
            },
            headers: {
                "Content-Type": "application/json",
            },
        });

        return NextResponse.json(response.data);
    } catch (error: any) {
        console.error("Odds-API.io Proxy Error:", error.response?.data || error.message);

        // Forward the specific error from upstream
        if (error.response) {
            // If it's a 403, it's likely a plan limit. We'll add a helpful message.
            if (error.response.status === 403) {
                return NextResponse.json({
                    error: "Access Denied (403). You may be exceeding your plan's bookmaker limit (Free plan max 2) or the Arbitrage endpoint is not included in your plan.",
                    details: error.response.data
                }, { status: 403 });
            }
            return NextResponse.json(error.response.data, { status: error.response.status });
        }

        return NextResponse.json({ error: "Failed to fetch data from Odds-API.io" }, { status: 500 });
    }
}
