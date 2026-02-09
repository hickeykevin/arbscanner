"use client";

import React, { useState } from "react";
import { ArbOpportunity } from "@/lib/types";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { americanToDecimal } from "@/lib/core/calculator";

interface ArbRowProps {
    arb: ArbOpportunity;
}

import { Checkbox } from "@/components/ui/checkbox";

// ... existing imports

export function ArbRow({ arb }: ArbRowProps) {
    const [expanded, setExpanded] = useState(false);
    const [stake1, setStake1] = useState("100");
    const [roundToFive, setRoundToFive] = useState(false);

    // Calculator Logic
    const leg1 = arb.outcomes[0];
    const leg2 = arb.outcomes[1];

    const price1 = leg1.price;
    const price2 = leg2.price;

    const dec1 = leg1.priceFormat === 'american' ? americanToDecimal(price1) : price1;
    const dec2 = leg2.priceFormat === 'american' ? americanToDecimal(price2) : price2;

    const s1 = parseFloat(stake1) || 0;

    // Calculate required stake 2
    let s2Raw = (s1 * dec1) / dec2;

    // Apply rounding if checked
    if (roundToFive) {
        s2Raw = Math.round(s2Raw / 5) * 5;
    }
    const s2 = s2Raw;

    const totalStake = s1 + s2;

    // Calculate payouts for each scenario
    const payout1 = s1 * dec1;
    const payout2 = s2 * dec2;

    // Profit varies if stakes are rounded (not perfectly equalized)
    const profit1 = payout1 - totalStake;
    const profit2 = payout2 - totalStake;

    // Show the minimum guaranteed profit
    const minProfit = Math.min(profit1, profit2);
    const maxProfit = Math.max(profit1, profit2);

    const minRoi = (minProfit / totalStake) * 100;

    return (
        <Card className="overflow-hidden border-none bg-secondary/20 hover:bg-secondary/30 transition-colors">
            {/* ... existing card content ... */}
            <div className="flex flex-col md:flex-row items-center border-l-4 border-l-green-500">
                {/* Profit Section */}
                <div className="p-4 min-w-[120px] text-center">
                    <span className="block text-2xl font-bold text-green-500">{arb.profitPercent.toFixed(2)}%</span>
                    <span className="text-xs text-muted-foreground">Profit</span>
                </div>

                {/* Event Info */}
                <div className="flex-1 p-4 border-t md:border-t-0 md:border-l border-border/50">
                    <div className="flex items-center gap-2 mb-1">
                        <Badge variant="outline" className="text-[10px] uppercase tracking-wider">{arb.event.league}</Badge>
                        <span className="text-xs text-muted-foreground">{new Date(arb.event.startDate).toLocaleString()}</span>
                    </div>
                    <h3 className="font-semibold text-lg">{arb.event.homeTeam} vs {arb.event.awayTeam}</h3>
                    <p className="text-sm text-muted-foreground">{arb.market}</p>
                </div>

                {/* Odds Preview */}
                {!expanded && (
                    <div className="flex-1 w-full md:w-auto p-4 flex gap-4 overflow-x-auto">
                        {arb.outcomes.map((outcome, idx) => (
                            <div key={idx} className="flex-1 min-w-[140px] bg-background/50 rounded-lg p-3 border border-border/50 flex flex-col items-center justify-center text-center shadow-sm">
                                <span className="text-xs font-medium text-muted-foreground mb-1">{outcome.sportsbookId}</span>
                                <span className="font-bold text-lg">{outcome.name}</span>
                                <span className="text-xl font-mono text-primary mt-1">
                                    {outcome.priceFormat === 'american'
                                        ? (outcome.price > 0 ? `+${outcome.price}` : outcome.price)
                                        : (typeof outcome.price === 'number' ? outcome.price.toFixed(2) : outcome.price)
                                    }
                                </span>
                            </div>
                        ))}
                    </div>
                )}

                {/* Action */}
                <div className="p-4">
                    <Button onClick={() => setExpanded(!expanded)} variant={expanded ? "secondary" : "default"}>
                        {expanded ? "Close" : "Calculate"}
                    </Button>
                </div>
            </div>

            {/* Expanded Calculator */}
            {expanded && (
                <div className="border-t border-border/50 bg-background/50 p-6 animate-in slide-in-from-top-2">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                        {/* Inputs */}
                        <div className="space-y-4">
                            <div className="flex justify-between items-center mb-4">
                                <h4 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">Calculator</h4>
                                <div className="flex items-center space-x-2">
                                    <input
                                        type="checkbox"
                                        id={`round-${arb.id}`}
                                        checked={roundToFive}
                                        onChange={(e) => setRoundToFive(e.target.checked)}
                                        className="h-4 w-4 rounded border-gray-300 text-primary focus:ring-primary"
                                    />
                                    <label htmlFor={`round-${arb.id}`} className="text-xs font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70">
                                        Round to nearest $5
                                    </label>
                                </div>
                            </div>

                            {/* Leg 1 */}
                            <div className="flex items-center gap-4 bg-card p-4 rounded-lg border border-border">
                                <div className="flex-1">
                                    <span className="text-xs font-bold block mb-1 text-muted-foreground">{leg1.sportsbookId}</span>
                                    <span className="font-semibold">{leg1.name}</span>
                                </div>
                                <div className="text-right">
                                    <span className="block font-mono text-lg">
                                        {leg1.priceFormat === 'american'
                                            ? (price1 > 0 ? `+${price1}` : price1)
                                            : price1.toFixed(2)
                                        }
                                    </span>
                                </div>
                                <div className="w-32 flex flex-col gap-2">
                                    <div>
                                        <label className="text-[10px] text-muted-foreground block mb-1">Stake ($)</label>
                                        <Input
                                            type="number"
                                            value={stake1}
                                            onChange={(e) => setStake1(e.target.value)}
                                            className="text-right font-mono"
                                        />
                                    </div>
                                    <Button
                                        size="sm"
                                        className="w-full text-xs"
                                        disabled={!leg1.link}
                                        onClick={() => leg1.link && window.open(leg1.link, '_blank')}
                                    >
                                        Place Bet ↗
                                    </Button>
                                </div>
                            </div>

                            {/* Leg 2 */}
                            <div className="flex items-center gap-4 bg-card p-4 rounded-lg border border-border">
                                <div className="flex-1">
                                    <span className="text-xs font-bold block mb-1 text-muted-foreground">{leg2.sportsbookId}</span>
                                    <span className="font-semibold">{leg2.name}</span>
                                </div>
                                <div className="text-right">
                                    <span className="block font-mono text-lg">
                                        {leg2.priceFormat === 'american'
                                            ? (price2 > 0 ? `+${price2}` : price2)
                                            : price2.toFixed(2)
                                        }
                                    </span>
                                </div>
                                <div className="w-32 flex flex-col gap-2">
                                    <div>
                                        <label className="text-[10px] text-muted-foreground block mb-1">Stake ($)</label>
                                        <div className="h-10 px-3 py-2 rounded-md border border-input bg-secondary/50 text-right font-mono flex items-center justify-end">
                                            {s2.toFixed(2)}
                                        </div>
                                    </div>
                                    <Button
                                        size="sm"
                                        className="w-full text-xs"
                                        disabled={!leg2.link}
                                        onClick={() => leg2.link && window.open(leg2.link, '_blank')}
                                    >
                                        Place Bet ↗
                                    </Button>
                                </div>
                            </div>
                        </div>

                        {/* Summary */}
                        <div className="flex flex-col justify-center gap-4 border-l border-border/50 pl-8 md:pl-0 md:border-l-0">
                            <div className="grid grid-cols-2 gap-4">
                                <div className="bg-card p-4 rounded-lg text-center border border-border">
                                    <span className="text-xs text-muted-foreground block mb-1">Total Stake</span>
                                    <span className="text-xl font-bold">${totalStake.toFixed(2)}</span>
                                </div>
                                <div className="bg-card p-4 rounded-lg text-center border border-border">
                                    <span className="text-xs text-muted-foreground block mb-1">Total Payout</span>
                                    <span className="text-xl font-bold text-green-400">
                                        ${roundToFive ? `${payout1.toFixed(2)} - ${payout2.toFixed(2)}` : payout1.toFixed(2)}
                                    </span>
                                </div>
                            </div>

                            <div className="bg-green-500/10 border border-green-500/20 p-6 rounded-xl text-center">
                                <span className="block text-sm font-medium text-green-400 mb-1">
                                    {roundToFive ? "Estimated Profit Range" : "Guaranteed Profit"}
                                </span>
                                <span className="block text-4xl font-bold text-green-500">
                                    ${minProfit.toFixed(2)}
                                    {roundToFive && minProfit !== maxProfit && ` - $${maxProfit.toFixed(2)}`}
                                </span>
                                <span className="text-xs text-green-400/70 mt-2">
                                    {minRoi.toFixed(2)}% ROI
                                </span>
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </Card>
    );
}
