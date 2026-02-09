"use client";

import React, { useEffect, useState } from "react";
import { ArbOpportunity } from "@/lib/types";
import { fetchArbitrageOpportunities } from "@/lib/api/oddsApi";
import { ArbRow } from "./ArbRow";
import { Button } from "@/components/ui/button";

import { Select } from "@/components/ui/select";

// ... existing imports

export function ArbTable() {
    const [opportunities, setOpportunities] = useState<ArbOpportunity[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [leagueFilter, setLeagueFilter] = useState<string>("all");

    const loadData = async () => {
        setLoading(true);
        setError(null);
        try {
            const data = await fetchArbitrageOpportunities();
            setOpportunities(data);
        } catch (err) {
            setError("Failed to fetch opportunities. Check your API key or try again later.");
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        loadData();
    }, []);

    // Extract unique leagues
    const leagues = Array.from(new Set(opportunities.map(o => o.event.league))).sort();

    // Filter Logic
    const filteredOpportunities = opportunities.filter(o =>
        leagueFilter === "all" || o.event.league === leagueFilter
    );

    // ... useEffect and loading/error states

    // Note for existing "if (opportunities.length === 0)" check:
    // It should check against raw `opportunities`, not filtered, to show "No Arbitrage Found" vs "No results for this filter"
    if (!loading && opportunities.length === 0) {
        // ... (existing empty state)
    }

    return (
        <div className="space-y-4">
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-4">
                <div className="flex gap-2 w-full sm:w-auto">
                    <Button variant="outline" size="sm" onClick={loadData} disabled={loading}>
                        {loading ? "Refreshing..." : "Refresh Odds"}
                    </Button>

                    <div className="w-48">
                        <Select
                            value={leagueFilter}
                            onChange={(e) => setLeagueFilter(e.target.value)}
                            disabled={loading}
                        >
                            <option value="all">All Leagues</option>
                            {leagues.map(league => (
                                <option key={league} value={league}>{league}</option>
                            ))}
                        </Select>
                    </div>
                </div>

                <span className="text-xs text-muted-foreground">Found {filteredOpportunities.length} opportunities</span>
            </div>

            {filteredOpportunities.length === 0 && opportunities.length > 0 ? (
                <div className="text-center py-8 text-muted-foreground">
                    No arbs found for this league.
                </div>
            ) : (
                filteredOpportunities.map((arb) => (
                    <ArbRow key={arb.id} arb={arb} />
                ))
            )}
        </div>
    );
}
