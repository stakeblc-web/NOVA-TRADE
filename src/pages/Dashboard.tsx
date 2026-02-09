import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { TrendingUp, TrendingDown, Wallet, BarChart3, Shield, Power, LogOut, Activity, DollarSign, Target, AlertTriangle, ChevronRight } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { useAuth } from '@/contexts/AuthContext';
import { useSimulatedPrice } from '@/hooks/useSimulatedPrice';
import { GlassCard } from '@/components/GlassCard';

interface TradeLog {
  id: number;
  type: 'BUY' | 'SELL';
  price: number;
  lot: number;
  pnl: number;
  time: string;
}

const Dashboard = () => {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const { currentPrice, priceHistory, change, changePercent } = useSimulatedPrice();
  const [isTrading, setIsTrading] = useState(false);
  const [riskPercent, setRiskPercent] = useState([2]);
  const [stopLoss, setStopLoss] = useState(50);
  const [takeProfit, setTakeProfit] = useState(100);
  const [trades, setTrades] = useState<TradeLog[]>([]);

  useEffect(() => {
    if (!user) { navigate('/signin'); return; }
    if (!user.terminalConnected) { navigate('/connect-terminal'); }
  }, [user]);

  useEffect(() => {
    if (!isTrading) return;
    const interval = setInterval(() => {
      const type = Math.random() > 0.45 ? 'BUY' : 'SELL';
      const pnl = +(Math.random() * 200 - 60).toFixed(2);
      const trade: TradeLog = {
        id: Date.now(),
        type,
        price: currentPrice + (Math.random() - 0.5) * 5,
        lot: +(Math.random() * 0.5 + 0.01).toFixed(2),
        pnl,
        time: new Date().toLocaleTimeString(),
      };
      setTrades(prev => [trade, ...prev].slice(0, 20));
    }, 5000 + Math.random() * 5000);
    return () => clearInterval(interval);
  }, [isTrading, currentPrice]);

  const balance = 10000;
  const equity = balance + trades.reduce((sum, t) => sum + t.pnl, 0);
  const margin = +(equity * 0.05).toFixed(2);
  const freeMargin = +(equity - margin).toFixed(2);
  const totalPnl = trades.reduce((sum, t) => sum + t.pnl, 0);
  const openPositions = trades.filter(t => Math.abs(t.pnl) < 100).length;

  const assetCards = [
    { label: 'Balance', value: `$${balance.toLocaleString()}`, icon: Wallet, color: 'text-primary' },
    { label: 'Equity', value: `$${equity.toFixed(2)}`, icon: DollarSign, color: equity >= balance ? 'text-green' : 'text-red' },
    { label: 'Margin', value: `$${margin}`, icon: Target, color: 'text-primary' },
    { label: 'Free Margin', value: `$${freeMargin}`, icon: Shield, color: 'text-muted-foreground' },
  ];

  if (!user) return null;

  return (
    <div className="min-h-screen bg-background">
      {/* Top bar */}
      <header className="sticky top-0 z-50 bg-background/80 backdrop-blur-xl border-b border-border/50">
        <div className="flex items-center justify-between px-6 h-14">
          <Link to="/" className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
              <TrendingUp className="w-5 h-5 text-primary-foreground" />
            </div>
            <span className="font-bold gold-gradient-text">XAU Bot</span>
          </Link>
          <div className="flex items-center gap-4">
            <div className="text-right hidden sm:block">
              <p className="text-sm font-medium">{user.name}</p>
              <p className="text-xs text-muted-foreground">{user.email}</p>
            </div>
            <Button variant="ghost" size="icon" onClick={() => { signOut(); navigate('/'); }}>
              <LogOut className="w-4 h-4" />
            </Button>
          </div>
        </div>
      </header>

      <div className="p-4 md:p-6 space-y-6 max-w-[1400px] mx-auto">
        {/* Price banner */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="glass-card-gold p-4 md:p-6 rounded-2xl flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <p className="text-sm text-muted-foreground">XAU/USD Live Price</p>
            <div className="flex items-baseline gap-3">
              <span className="text-3xl md:text-4xl font-bold gold-gradient-text">${currentPrice.toFixed(2)}</span>
              <span className={`flex items-center gap-1 text-sm font-medium ${change >= 0 ? 'text-green' : 'text-red'}`}>
                {change >= 0 ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                {change >= 0 ? '+' : ''}{change} ({changePercent}%)
              </span>
            </div>
          </div>
          <motion.button
            onClick={() => setIsTrading(!isTrading)}
            whileTap={{ scale: 0.95 }}
            className={`flex items-center gap-3 px-8 py-3 rounded-xl font-bold text-lg transition-all ${
              isTrading
                ? 'bg-red text-destructive-foreground hover:bg-red/90'
                : 'bg-primary text-primary-foreground hover:bg-primary/90 pulse-gold'
            }`}
          >
            <Power className="w-5 h-5" />
            {isTrading ? 'Stop Bot' : 'Start Auto Trade'}
          </motion.button>
        </motion.div>

        {/* Assets */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {assetCards.map((a, i) => (
            <GlassCard key={a.label} delay={i * 0.05} className="p-4">
              <div className="flex items-center gap-2 mb-2">
                <a.icon className={`w-4 h-4 ${a.color}`} />
                <span className="text-xs text-muted-foreground">{a.label}</span>
              </div>
              <p className={`text-xl font-bold ${a.color}`}>{a.value}</p>
            </GlassCard>
          ))}
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          {/* Chart */}
          <div className="lg:col-span-2 glass-card p-4 md:p-6 rounded-2xl">
            <h3 className="font-semibold mb-4 flex items-center gap-2"><BarChart3 className="w-4 h-4 text-primary" /> Price Chart</h3>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={priceHistory}>
                <defs>
                  <linearGradient id="goldGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="hsl(45 100% 50%)" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="hsl(45 100% 50%)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <XAxis dataKey="time" tick={{ fill: 'hsl(220 10% 55%)', fontSize: 10 }} axisLine={false} tickLine={false} interval="preserveStartEnd" />
                <YAxis domain={['auto', 'auto']} tick={{ fill: 'hsl(220 10% 55%)', fontSize: 10 }} axisLine={false} tickLine={false} width={60} />
                <Tooltip contentStyle={{ background: 'hsl(220 20% 10%)', border: '1px solid hsl(220 15% 20%)', borderRadius: '8px', color: 'hsl(45 100% 90%)' }} />
                <Area type="monotone" dataKey="price" stroke="hsl(45 100% 50%)" strokeWidth={2} fill="url(#goldGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          {/* Risk Management */}
          <div className="glass-card p-4 md:p-6 rounded-2xl space-y-6">
            <h3 className="font-semibold flex items-center gap-2"><Shield className="w-4 h-4 text-primary" /> Risk Management</h3>
            <div>
              <div className="flex justify-between text-sm mb-2">
                <span className="text-muted-foreground">Risk per Trade</span>
                <span className="text-primary font-semibold">{riskPercent[0]}%</span>
              </div>
              <Slider value={riskPercent} onValueChange={setRiskPercent} min={0.5} max={10} step={0.5} className="py-2" />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-muted-foreground">Stop Loss (pips)</label>
                <input type="number" value={stopLoss} onChange={e => setStopLoss(+e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg bg-secondary/50 border border-border/50 text-sm text-foreground focus:outline-none focus:border-primary" />
              </div>
              <div>
                <label className="text-xs text-muted-foreground">Take Profit (pips)</label>
                <input type="number" value={takeProfit} onChange={e => setTakeProfit(+e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg bg-secondary/50 border border-border/50 text-sm text-foreground focus:outline-none focus:border-primary" />
              </div>
            </div>
            <div className="glass-card p-3 rounded-xl">
              <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1"><AlertTriangle className="w-3 h-3" /> Max Drawdown</div>
              <div className="flex items-center gap-2">
                <div className="flex-1 h-2 bg-secondary rounded-full overflow-hidden">
                  <div className="h-full bg-primary rounded-full" style={{ width: `${Math.min(Math.abs(totalPnl) / 100, 100)}%` }} />
                </div>
                <span className="text-xs font-medium">{Math.abs(totalPnl / 100).toFixed(1)}%</span>
              </div>
            </div>
          </div>
        </div>

        {/* Trading Session / Trade Log */}
        <div className="glass-card p-4 md:p-6 rounded-2xl">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold flex items-center gap-2"><Activity className="w-4 h-4 text-primary" /> Trading Session</h3>
            <div className="flex items-center gap-4 text-sm">
              <span className="text-muted-foreground">Open: <span className="text-foreground font-medium">{openPositions}</span></span>
              <span className="text-muted-foreground">P&L: <span className={`font-medium ${totalPnl >= 0 ? 'text-green' : 'text-red'}`}>${totalPnl.toFixed(2)}</span></span>
            </div>
          </div>
          {trades.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">
              <Activity className="w-8 h-8 mx-auto mb-2 opacity-50" />
              <p>{isTrading ? 'Waiting for trade signals...' : 'Start the bot to begin trading'}</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead><tr className="border-b border-border/50 text-muted-foreground text-xs">
                  <th className="text-left py-2 font-medium">Time</th>
                  <th className="text-left py-2 font-medium">Type</th>
                  <th className="text-right py-2 font-medium">Price</th>
                  <th className="text-right py-2 font-medium">Lot</th>
                  <th className="text-right py-2 font-medium">P&L</th>
                </tr></thead>
                <tbody>
                  <AnimatePresence>
                    {trades.slice(0, 10).map(t => (
                      <motion.tr key={t.id} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} className="border-b border-border/30">
                        <td className="py-2 text-muted-foreground">{t.time}</td>
                        <td className={`py-2 font-medium ${t.type === 'BUY' ? 'text-green' : 'text-red'}`}>{t.type}</td>
                        <td className="py-2 text-right">${t.price.toFixed(2)}</td>
                        <td className="py-2 text-right">{t.lot}</td>
                        <td className={`py-2 text-right font-medium ${t.pnl >= 0 ? 'text-green' : 'text-red'}`}>${t.pnl.toFixed(2)}</td>
                      </motion.tr>
                    ))}
                  </AnimatePresence>
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
