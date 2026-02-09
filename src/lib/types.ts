export interface OddsApiEvent {
    id: string;
    home: string;
    away: string;
    league: string;
    sport: string;
    start: string; // ISO date
}

export interface OddsApiLeg {
    bookmaker: string;
    odds: number; // Decimal odds
    side: string; // e.g. 'home', 'away', 'draw'
    label: string; // e.g. 'Team A'
    directLink?: string;
}

export interface OddsApiArbitrage {
    id: string; // We might need to generate this if API doesn't provide unique ID per arb
    event: OddsApiEvent;
    legs: OddsApiLeg[];
    profitMargin: number;
    optimalStakes?: Record<string, number>; // If provided
    createdAt: string;
}

// Internal unified types for UI
export interface Outcome {
    name: string;
    price: number; // American or Decimal. We will standardize on Decimal for internal calculation or track type.
    priceFormat: 'decimal' | 'american';
    sportsbookId: string;
    impliedProbability?: number;
    link?: string;
}

export interface Event {
    id: string;
    sport: string;
    league: string;
    homeTeam: string;
    awayTeam: string;
    startDate: string;
}

export interface ArbOpportunity {
    id: string;
    event: Event;
    market: string;
    profitPercent: number;
    outcomes: Outcome[];
    timestamp: string;
}
