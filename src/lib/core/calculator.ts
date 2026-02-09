export const americanToDecimal = (american: number): number => {
    if (american > 0) {
        return 1 + american / 100;
    } else {
        return 1 + 100 / Math.abs(american);
    }
};

export const decimalToAmerican = (decimal: number): number => {
    if (decimal >= 2) {
        return Math.round((decimal - 1) * 100);
    } else {
        return Math.round(-100 / (decimal - 1));
    }
};

export const calculateImpliedProbability = (americanOdds: number): number => {
    const decimal = americanToDecimal(americanOdds);
    return (1 / decimal) * 100;
};

export const calculateArbProfit = (odds1: number, odds2: number): number => {
    const prob1 = 1 / americanToDecimal(odds1);
    const prob2 = 1 / americanToDecimal(odds2);
    const totalProb = prob1 + prob2;

    // If total probability < 1, there is an arb
    // Profit % = (1 / TotalProb) - 1
    if (totalProb < 1) {
        return ((1 / totalProb) - 1) * 100;
    }
    return 0;
};
