const pairs = [
  { symbol: 'XAU/USD', price: '2,345.67', change: '+0.42%' },
  { symbol: 'XAG/USD', price: '27.34', change: '-0.18%' },
  { symbol: 'EUR/USD', price: '1.0845', change: '+0.11%' },
  { symbol: 'GBP/USD', price: '1.2634', change: '+0.23%' },
  { symbol: 'USD/JPY', price: '149.82', change: '-0.07%' },
  { symbol: 'BTC/USD', price: '67,234', change: '+1.24%' },
];

export const PriceTicker = () => (
  <div className="w-full overflow-hidden bg-secondary/50 border-y border-border/50 py-2">
    <div className="animate-ticker flex whitespace-nowrap">
      {[...pairs, ...pairs].map((p, i) => (
        <span key={i} className="mx-8 inline-flex items-center gap-2 text-sm">
          <span className="font-semibold text-foreground">{p.symbol}</span>
          <span className="text-muted-foreground">{p.price}</span>
          <span className={p.change.startsWith('+') ? 'text-green' : 'text-red'}>{p.change}</span>
        </span>
      ))}
    </div>
  </div>
);
