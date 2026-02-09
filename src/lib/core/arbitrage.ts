import { ArbOpportunity, Event, Outcome } from "@/lib/types";
import { americanToDecimal } from "./calculator";

interface OddsData {
    sportsbook: string;
    market: string;
    outcomes: { name: string; price: number }[];
}

export const findArbitrageOpportunities = (
    event: Event,
    allOdds: OddsData[]
): ArbOpportunity[] => {
    const opportunities: ArbOpportunity[] = [];

    // 1. Group by Market (e.g., Moneyline)
    // For simplicity, we assume allOdds are for the same market type for now
    // or we filter them. Let's assume 'Moneyline' is the target.

    const moneylineOdds = allOdds.filter((o) => o.market === "Moneyline");
    if (moneylineOdds.length < 2) return [];

    // 2. Find Best Odds for Home and Best Odds for Away
    let bestHomePrice = -Infinity;
    let bestHomeBook = "";
    let bestAwayPrice = -Infinity;
    let bestAwayBook = "";

    moneylineOdds.forEach((bookOdds) => {
        const homeOutcome = bookOdds.outcomes.find((o) => o.name === event.homeTeam);
        const awayOutcome = bookOdds.outcomes.find((o) => o.name === event.awayTeam);

        if (homeOutcome && homeOutcome.price > bestHomePrice) {
            bestHomePrice = homeOutcome.price;
            bestHomeBook = bookOdds.sportsbook;
        }

        if (awayOutcome && awayOutcome.price > bestAwayPrice) {
            bestAwayPrice = awayOutcome.price;
            bestAwayBook = bookOdds.sportsbook;
        }
    });

    // 3. Calculate Arbitrage
    if (bestHomePrice !== -Infinity && bestAwayPrice !== -Infinity) {
        const decHome = americanToDecimal(bestHomePrice);
        const decAway = americanToDecimal(bestAwayPrice);
        const impliedProb = (1 / decHome) + (1 / decAway);

        if (impliedProb < 1) {
            const profitPercent = ((1 / impliedProb) - 1) * 100;

            opportunities.push({
                id: `${event.id}-moneyline-arb`,
                event: event,
                market: "Moneyline",
                profitPercent: Number(profitPercent.toFixed(2)),
                timestamp: new Date().toISOString(),
                outcomes: [
                    {
                        name: event.homeTeam,
                        price: bestHomePrice,
                        priceFormat: 'american',
                        sportsbookId: bestHomeBook,
                        impliedProbability: (1 / decHome) * 100
                    },
                    {
                        name: event.awayTeam,
                        price: bestAwayPrice,
                        priceFormat: 'american',
                        sportsbookId: bestAwayBook,
                        impliedProbability: (1 / decAway) * 100
                    }
                ]
            });
        }
    }

    return opportunities;
};
