import { Event, Outcome } from "@/lib/types";
import { findArbitrageOpportunities } from "@/lib/core/arbitrage";

const SPORTSBOOKS = [
    { id: "draftkings", name: "DraftKings" },
    { id: "fanduel", name: "FanDuel" },
    { id: "betmgm", name: "BetMGM" },
    { id: "caesars", name: "Caesars" },
    { id: "pointsbet", name: "PointsBet" },
];

function getRandomInt(min: number, max: number) {
    return Math.floor(Math.random() * (max - min + 1)) + min;
}

export const generateMockEvents = (count: number = 5): Event[] => {
    return Array.from({ length: count }).map((_, i) => ({
        id: `event-${i}`,
        sport: "Basketball",
        league: "NBA",
        homeTeam: i % 2 === 0 ? "Lakers" : "Celtics",
        awayTeam: i % 2 === 0 ? "Warriors" : "Heat",
        startDate: new Date(Date.now() + 86400000 * (i + 1)).toISOString(),
    }));
};

export const getMockArbitrageOpportunities = () => {
    const events = generateMockEvents(10);
    const allOpportunities = [];

    for (const event of events) {
        // Generate odds for this event across books
        // We intentionally rig some to be arbs
        // e.g. Book A: Home -110, Book B: Away +120 -> Arb!

        const oddsData = SPORTSBOOKS.map(book => {
            // Randomize odds slightly per book
            // Make DraftKings and FanDuel have divergent odds 30% of the time
            const isArbCandidate = Math.random() > 0.7;
            const isArbBook = book.id === 'draftkings' || book.id === 'fanduel';

            let homeOdds, awayOdds;

            if (isArbCandidate && isArbBook) {
                if (book.id === 'draftkings') {
                    homeOdds = -105; // Tight line
                    awayOdds = -115;
                } else {
                    // Create an arb with DK (DK Home -105, FD Away +125)
                    homeOdds = -130;
                    awayOdds = +125;
                }
            } else {
                // Normal market
                homeOdds = -110 + getRandomInt(-5, 5);
                awayOdds = -110 + getRandomInt(-5, 5);
            }

            return {
                sportsbook: book.id,
                market: "Moneyline",
                outcomes: [
                    { name: event.homeTeam, price: homeOdds },
                    { name: event.awayTeam, price: awayOdds }
                ]
            };
        });

        const arbs = findArbitrageOpportunities(event, oddsData);
        if (arbs.length > 0) {
            allOpportunities.push(...arbs);
        }
    }

    // Deduplicate or just return first few
    return allOpportunities;
};
