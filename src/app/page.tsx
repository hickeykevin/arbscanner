import { ArbTable } from "@/components/arbitrage/ArbTable";
import { Button } from "@/components/ui/button";

export default function Home() {
  return (
    <div className="min-h-screen bg-background">
      {/* Navbar */}
      <header className="border-b border-border bg-card/50 backdrop-blur-md sticky top-0 z-10">
        <div className="container mx-auto px-4 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="size-8 rounded-lg bg-green-500 flex items-center justify-center text-primary-foreground font-bold">
              AS
            </div>
            <span className="text-xl font-bold bg-clip-text text-transparent bg-linear-to-r from-green-400 to-blue-500">
              ArbScanner
            </span>
          </div>
          {/* <nav> and buttons removed for personal use */}
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold tracking-tight mb-2">Arbitrage Opportunities</h1>
            <p className="text-muted-foreground">
              Real-time sure bets from supported sportsbooks. Profit guaranteed.
            </p>
          </div>

        </div>

        {/* Arbitrage Feed */}
        <ArbTable />
      </main>
    </div>
  );
}
