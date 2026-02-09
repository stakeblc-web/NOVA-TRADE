import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  TrendingUp, TrendingDown, Wallet, BarChart3, Shield, Power, LogOut, 
  Activity, DollarSign, Target, AlertTriangle, Settings, Bell, 
  Wifi, WifiOff, Clock, Zap, ChevronRight, RefreshCw, Crown, Brain
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Slider } from '@/components/ui/slider';
import { Switch } from '@/components/ui/switch';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { useAuth } from '@/contexts/AuthContext';
import { GlassCard } from '@/components/GlassCard';
import { useToast } from '@/hooks/use-toast';
import api from '@/services/api';

const SESSION_COLORS = {
  london: 'bg-blue-500',
  new_york: 'bg-green-500',
  asian: 'bg-purple-500',
  overnight: 'bg-gray-500'
};

const MODE_LABELS = {
  aggressive: { label: 'Aggressive', color: 'text-red', bg: 'bg-red/10' },
  normal: { label: 'Normal', color: 'text-primary', bg: 'bg-primary/10' },
  conservative: { label: 'Conservative', color: 'text-blue-400', bg: 'bg-blue-400/10' }
};

const Dashboard = () => {
  const { user, signOut, subscriptionActive, subscriptionMessage } = useAuth();
  const navigate = useNavigate();
  const { toast } = useToast();
  
  // WebSocket ref
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  
  // State
  const [terminals, setTerminals] = useState<any[]>([]);
  const [selectedTerminal, setSelectedTerminal] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [botStatus, setBotStatus] = useState<any>(null);
  const [openTrades, setOpenTrades] = useState<any[]>([]);
  const [tradeHistory, setTradeHistory] = useState<any[]>([]);
  const [performance, setPerformance] = useState<any>(null);
  const [upcomingNews, setUpcomingNews] = useState<any[]>([]);
  const [isBotStarting, setIsBotStarting] = useState(false);
  const [aiAnalysis, setAiAnalysis] = useState<any>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  
  // Real-time state from WebSocket
  const [wsConnected, setWsConnected] = useState(false);
  const [bridgeConnected, setBridgeConnected] = useState(false);
  const [currentPrice, setCurrentPrice] = useState(2650.00);
  const [priceHistory, setPriceHistory] = useState<{time: string; price: number}[]>([]);
  const [accountInfo, setAccountInfo] = useState({ balance: 0, equity: 0, margin: 0, freeMargin: 0 });
  const [lastHeartbeat, setLastHeartbeat] = useState<Date | null>(null);

  // Connect to WebSocket
  const connectWebSocket = useCallback(() => {
    const token = localStorage.getItem('xau_token');
    if (!token) return;
    
    const wsUrl = `${import.meta.env.REACT_APP_BACKEND_URL?.replace('https', 'wss').replace('http', 'ws')}/api/ws/user/${token}`;
    
    try {
      wsRef.current = new WebSocket(wsUrl);
      
      wsRef.current.onopen = () => {
        console.log('WebSocket connected');
        setWsConnected(true);
      };
      
      wsRef.current.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleWebSocketMessage(data);
      };
      
      wsRef.current.onerror = (error) => {
        console.error('WebSocket error:', error);
      };
      
      wsRef.current.onclose = () => {
        console.log('WebSocket disconnected');
        setWsConnected(false);
        
        // Reconnect after 3 seconds
        reconnectTimeoutRef.current = setTimeout(() => {
          connectWebSocket();
        }, 3000);
      };
    } catch (error) {
      console.error('WebSocket connection failed:', error);
    }
  }, []);

  const handleWebSocketMessage = useCallback((data: any) => {
    switch (data.type) {
      case 'connected':
        // Initial connection - check terminal statuses
        if (data.terminals) {
          const connected = data.terminals.find((t: any) => t.connected);
          if (connected) {
            setBridgeConnected(true);
          }
        }
        break;
        
      case 'bridge_connected':
        setBridgeConnected(true);
        toast({ title: '✓ Bridge Connected', description: 'MT5 bridge is now online!' });
        break;
        
      case 'bridge_disconnected':
        setBridgeConnected(false);
        toast({ title: '✗ Bridge Disconnected', description: 'MT5 bridge went offline', variant: 'destructive' });
        break;
        
      case 'bridge_heartbeat':
        setLastHeartbeat(new Date());
        if (data.mt5_connected !== undefined) {
          // Could track MT5 connection separately
        }
        break;
        
      case 'price_update':
        if (data.data) {
          setCurrentPrice(data.data.bid || data.data.ask);
          setPriceHistory(prev => {
            const newEntry = { time: new Date().toLocaleTimeString(), price: data.data.bid };
            const updated = [...prev, newEntry].slice(-50);
            return updated;
          });
        }
        break;
        
      case 'account_update':
        if (data.data) {
          setAccountInfo({
            balance: data.data.balance || 0,
            equity: data.data.equity || 0,
            margin: data.data.margin || 0,
            freeMargin: data.data.free_margin || 0
          });
        }
        break;
        
      case 'trade_update':
        toast({ 
          title: data.action === 'opened' ? '🚀 Trade Opened' : '✓ Trade Closed',
          description: `${data.data?.type?.toUpperCase()} at $${data.data?.entry_price || data.data?.close_price}`
        });
        loadTerminalData(); // Refresh trades
        break;
        
      case 'bridge_error':
        toast({ title: 'Bridge Error', description: data.error, variant: 'destructive' });
        break;
        
      case 'ping':
        if (wsRef.current) {
          wsRef.current.send(JSON.stringify({ type: 'pong' }));
        }
        break;
    }
  }, [toast]);

  // Cleanup WebSocket on unmount
  useEffect(() => {
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  // Connect WebSocket when authenticated
  useEffect(() => {
    if (user) {
      connectWebSocket();
    }
  }, [user, connectWebSocket]);

  // Load initial data
  useEffect(() => {
    if (!user) {
      navigate('/signin');
      return;
    }
    loadInitialData();
  }, [user]);

  // Load terminal data periodically
  useEffect(() => {
    if (selectedTerminal) {
      loadTerminalData();
      const interval = setInterval(loadTerminalData, 10000); // Refresh every 10s (WebSocket handles real-time)
      return () => clearInterval(interval);
    }
  }, [selectedTerminal]);

  const loadInitialData = async () => {
    try {
      const terminalsData = await api.getTerminals();
      setTerminals(terminalsData);
      if (terminalsData.length > 0) {
        setSelectedTerminal(terminalsData[0].id);
      }
    } catch (error) {
      console.error('Failed to load terminals:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const loadTerminalData = async () => {
    if (!selectedTerminal) return;
    
    try {
      const [status, trades, history, perf, news] = await Promise.all([
        api.getBotStatus(selectedTerminal).catch(() => null),
        api.getOpenTrades(selectedTerminal).catch(() => []),
        api.getTradeHistory(selectedTerminal, 20).catch(() => []),
        api.getPerformance(selectedTerminal).catch(() => null),
        api.getNews().catch(() => ({ events: [] }))
      ]);
      
      setBotStatus(status);
      setOpenTrades(trades);
      setTradeHistory(history);
      setPerformance(perf);
      setUpcomingNews(news.events?.slice(0, 5) || []);
      
      // Update bridge connected from API status
      if (status?.bridge_connected !== undefined) {
        setBridgeConnected(status.bridge_connected);
      }
    } catch (error) {
      console.error('Failed to load terminal data:', error);
    }
  };

  const loadAIAnalysis = async () => {
    if (!selectedTerminal) return;
    setIsAnalyzing(true);
    try {
      const analysis = await api.getAIAnalysis(selectedTerminal);
      setAiAnalysis(analysis);
    } catch (error) {
      console.error('Failed to load AI analysis:', error);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleBotControl = async () => {
    if (!selectedTerminal) return;
    
    setIsBotStarting(true);
    try {
      const action = botStatus?.bot_active ? 'stop' : 'start';
      const response = await api.controlBot(selectedTerminal, action);
      
      toast({
        title: action === 'start' ? '🚀 Bot Started' : '⏹️ Bot Stopped',
        description: response.message
      });
      
      await loadTerminalData();
    } catch (error: any) {
      toast({
        title: 'Action Failed',
        description: error.message,
        variant: 'destructive'
      });
    } finally {
      setIsBotStarting(false);
    }
  };

  const terminal = terminals.find(t => t.id === selectedTerminal);
  const balance = accountInfo.balance || terminal?.account_balance || 10000;
  const equity = accountInfo.equity || terminal?.account_equity || balance;
  const margin = accountInfo.margin || terminal?.account_margin || 0;
  const freeMargin = accountInfo.freeMargin || terminal?.free_margin || equity;
  
  const dailyPnl = botStatus?.daily_stats?.pnl || 0;
  const currentSession = botStatus?.current_session || 'london';
  const tradingMode = botStatus?.trading_mode || 'normal';
  
  // Calculate price change
  const change = priceHistory.length > 1 ? currentPrice - priceHistory[0].price : 0;
  const changePercent = priceHistory.length > 1 ? ((change / priceHistory[0].price) * 100).toFixed(2) : '0.00';

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-center">
          <RefreshCw className="w-8 h-8 text-primary animate-spin mx-auto mb-4" />
          <p className="text-muted-foreground">Loading dashboard...</p>
        </motion.div>
      </div>
    );
  }

  if (terminals.length === 0) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center p-4">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="text-center max-w-md">
          <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center mx-auto mb-6">
            <Wifi className="w-8 h-8 text-primary" />
          </div>
          <h2 className="text-2xl font-bold mb-2">No Terminal Connected</h2>
          <p className="text-muted-foreground mb-6">Connect your MT5 terminal to start trading</p>
          <Button onClick={() => navigate('/connect-terminal')} className="bg-primary text-primary-foreground">
            Connect MT5 Terminal
          </Button>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Subscription Warning Banner */}
      {!subscriptionActive && (
        <motion.div 
          initial={{ y: -50 }} 
          animate={{ y: 0 }} 
          className="bg-red/90 text-white px-4 py-3 flex items-center justify-between"
        >
          <div className="flex items-center gap-2">
            <Crown className="w-5 h-5" />
            <span className="font-medium">{subscriptionMessage || 'Your subscription has expired'}</span>
          </div>
          <Button size="sm" variant="secondary" onClick={() => navigate('/pricing')}>
            Upgrade Now
          </Button>
        </motion.div>
      )}
      
      {/* Top bar */}
      <header className="sticky top-0 z-50 bg-background/80 backdrop-blur-xl border-b border-border/50">
        <div className="flex items-center justify-between px-4 md:px-6 h-14">
          <Link to="/" className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
              <TrendingUp className="w-5 h-5 text-primary-foreground" />
            </div>
            <span className="font-bold gold-gradient-text hidden sm:inline">XAU Bot</span>
          </Link>
          
          {/* Session Indicator */}
          <div className="flex items-center gap-4">
            <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full bg-secondary/50">
              <div className={`w-2 h-2 rounded-full ${SESSION_COLORS[currentSession as keyof typeof SESSION_COLORS]} animate-pulse`} />
              <span className="text-sm font-medium capitalize">{currentSession} Session</span>
            </div>
            
            {/* Mode Badge */}
            <div className={`hidden md:flex items-center gap-1.5 px-3 py-1.5 rounded-full ${MODE_LABELS[tradingMode as keyof typeof MODE_LABELS]?.bg}`}>
              <Zap className={`w-3 h-3 ${MODE_LABELS[tradingMode as keyof typeof MODE_LABELS]?.color}`} />
              <span className={`text-xs font-medium ${MODE_LABELS[tradingMode as keyof typeof MODE_LABELS]?.color}`}>
                {MODE_LABELS[tradingMode as keyof typeof MODE_LABELS]?.label}
              </span>
            </div>
            
            {/* REAL-TIME Connection Status */}
            <motion.div 
              animate={{ scale: bridgeConnected ? [1, 1.1, 1] : 1 }}
              transition={{ duration: 0.5 }}
              className={`flex items-center gap-1.5 px-3 py-1 rounded-full ${bridgeConnected ? 'bg-green/20' : 'bg-red/20'}`}
            >
              {bridgeConnected ? (
                <>
                  <Wifi className="w-3.5 h-3.5 text-green animate-pulse" />
                  <span className="text-xs font-medium text-green">CONNECTED</span>
                </>
              ) : (
                <>
                  <WifiOff className="w-3.5 h-3.5 text-red" />
                  <span className="text-xs font-medium text-red">DISCONNECTED</span>
                </>
              )}
            </motion.div>
          </div>
          
          <div className="flex items-center gap-2 md:gap-4">
            <div className="text-right hidden sm:block">
              <p className="text-sm font-medium">{user?.name}</p>
              <p className="text-xs text-muted-foreground capitalize">{user?.subscription_tier} Plan</p>
            </div>
            {user?.role === 'admin' && (
              <Button variant="outline" size="sm" onClick={() => navigate('/admin')}>
                Admin
              </Button>
            )}
            <Button variant="ghost" size="icon" onClick={() => { signOut(); navigate('/'); }}>
              <LogOut className="w-4 h-4" />
            </Button>
          </div>
        </div>
      </header>

      <div className="p-4 md:p-6 space-y-6 max-w-[1600px] mx-auto">
        {/* Price Banner + Bot Control */}
        <motion.div 
          initial={{ opacity: 0, y: 10 }} 
          animate={{ opacity: 1, y: 0 }} 
          className="glass-card-gold p-4 md:p-6 rounded-2xl"
        >
          <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-4">
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-1">
                <p className="text-sm text-muted-foreground">XAU/USD Live Price</p>
                {bridgeConnected && (
                  <span className="text-xs px-2 py-0.5 rounded-full bg-green/20 text-green">LIVE</span>
                )}
              </div>
              <div className="flex items-baseline gap-3 flex-wrap">
                <motion.span 
                  key={currentPrice}
                  initial={{ scale: 1.1 }}
                  animate={{ scale: 1 }}
                  className="text-3xl md:text-4xl font-bold gold-gradient-text"
                >
                  ${currentPrice.toFixed(2)}
                </motion.span>
                <span className={`flex items-center gap-1 text-sm font-medium ${change >= 0 ? 'text-green' : 'text-red'}`}>
                  {change >= 0 ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                  {change >= 0 ? '+' : ''}{change.toFixed(2)} ({changePercent}%)
                </span>
              </div>
              
              {/* Daily Stats */}
              <div className="flex items-center gap-4 mt-3 text-sm">
                <div>
                  <span className="text-muted-foreground">Today's P&L: </span>
                  <span className={dailyPnl >= 0 ? 'text-green font-medium' : 'text-red font-medium'}>
                    ${dailyPnl.toFixed(2)}
                  </span>
                </div>
                <div>
                  <span className="text-muted-foreground">Trades: </span>
                  <span className="font-medium">{botStatus?.daily_stats?.trades_count || 0}</span>
                </div>
                <div>
                  <span className="text-muted-foreground">Open: </span>
                  <span className="font-medium">{openTrades.length}</span>
                </div>
              </div>
            </div>
            
            <motion.button
              onClick={handleBotControl}
              disabled={isBotStarting || !bridgeConnected}
              whileTap={{ scale: 0.95 }}
              className={`flex items-center gap-3 px-6 md:px-8 py-3 rounded-xl font-bold text-base md:text-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed ${
                botStatus?.bot_active
                  ? 'bg-red text-white hover:bg-red/90'
                  : 'bg-primary text-primary-foreground hover:bg-primary/90 pulse-gold'
              }`}
            >
              {isBotStarting ? (
                <RefreshCw className="w-5 h-5 animate-spin" />
              ) : (
                <Power className="w-5 h-5" />
              )}
              {botStatus?.bot_active ? 'Stop Bot' : 'Start Auto Trade'}
            </motion.button>
          </div>
          
          {!bridgeConnected && (
            <motion.div 
              initial={{ opacity: 0 }} 
              animate={{ opacity: 1 }} 
              className="mt-4 p-3 rounded-lg bg-red/10 border border-red/20 flex items-center gap-2"
            >
              <AlertTriangle className="w-4 h-4 text-red" />
              <span className="text-sm text-red">MT5 Bridge not connected. Please run the bridge application on your Windows PC.</span>
              <Button variant="outline" size="sm" className="ml-auto" onClick={() => navigate('/connect-terminal')}>
                Download Bridge
              </Button>
            </motion.div>
          )}
        </motion.div>

        {/* Account Cards */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: 'Balance', value: `$${balance.toLocaleString()}`, icon: Wallet, color: 'text-primary' },
            { label: 'Equity', value: `$${equity.toFixed(2)}`, icon: DollarSign, color: equity >= balance ? 'text-green' : 'text-red' },
            { label: 'Margin', value: `$${margin.toFixed(2)}`, icon: Target, color: 'text-primary' },
            { label: 'Free Margin', value: `$${freeMargin.toFixed(2)}`, icon: Shield, color: 'text-muted-foreground' },
          ].map((card, i) => (
            <GlassCard key={card.label} delay={i * 0.05} className="p-4">
              <div className="flex items-center gap-2 mb-2">
                <card.icon className={`w-4 h-4 ${card.color}`} />
                <span className="text-xs text-muted-foreground">{card.label}</span>
              </div>
              <p className={`text-lg md:text-xl font-bold ${card.color}`}>{card.value}</p>
            </GlassCard>
          ))}
        </div>

        {/* Main Content Grid */}
        <div className="grid lg:grid-cols-3 gap-6">
          {/* Chart */}
          <div className="lg:col-span-2 glass-card p-4 md:p-6 rounded-2xl">
            <h3 className="font-semibold mb-4 flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-primary" /> 
              Price Chart
              {bridgeConnected && <span className="text-xs px-2 py-0.5 rounded-full bg-green/20 text-green ml-2">LIVE</span>}
            </h3>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={priceHistory.length > 0 ? priceHistory : [{ time: 'Now', price: currentPrice }]}>
                <defs>
                  <linearGradient id="goldGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="hsl(45 100% 50%)" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="hsl(45 100% 50%)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <XAxis 
                  dataKey="time" 
                  tick={{ fill: 'hsl(220 10% 55%)', fontSize: 10 }} 
                  axisLine={false} 
                  tickLine={false} 
                  interval="preserveStartEnd" 
                />
                <YAxis 
                  domain={['auto', 'auto']} 
                  tick={{ fill: 'hsl(220 10% 55%)', fontSize: 10 }} 
                  axisLine={false} 
                  tickLine={false} 
                  width={60} 
                />
                <Tooltip 
                  contentStyle={{ 
                    background: 'hsl(220 20% 10%)', 
                    border: '1px solid hsl(220 15% 20%)', 
                    borderRadius: '8px', 
                    color: 'hsl(45 100% 90%)' 
                  }} 
                />
                <Area type="monotone" dataKey="price" stroke="hsl(45 100% 50%)" strokeWidth={2} fill="url(#goldGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          {/* News & Events */}
          <div className="glass-card p-4 md:p-6 rounded-2xl">
            <h3 className="font-semibold mb-4 flex items-center gap-2">
              <Bell className="w-4 h-4 text-primary" />
              Economic Calendar
            </h3>
            {upcomingNews.length === 0 ? (
              <p className="text-sm text-muted-foreground text-center py-8">No upcoming news events</p>
            ) : (
              <div className="space-y-3">
                {upcomingNews.map((event, i) => (
                  <motion.div 
                    key={i}
                    initial={{ opacity: 0, x: 10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.05 }}
                    className="flex items-center gap-3 p-2 rounded-lg bg-secondary/30"
                  >
                    <div className={`w-2 h-2 rounded-full ${
                      event.impact === 'high' ? 'bg-red' : 
                      event.impact === 'medium' ? 'bg-yellow-500' : 'bg-gray-400'
                    }`} />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">{event.title}</p>
                      <p className="text-xs text-muted-foreground">{event.currency}</p>
                    </div>
                    <span className="text-xs text-muted-foreground">
                      {new Date(event.time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                  </motion.div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* AI Analysis Card */}
        <div className="glass-card-gold p-4 md:p-6 rounded-2xl">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold flex items-center gap-2">
              <Brain className="w-4 h-4 text-primary" />
              AI Market Analysis
            </h3>
            <Button 
              variant="outline" 
              size="sm" 
              onClick={loadAIAnalysis}
              disabled={isAnalyzing || !bridgeConnected}
            >
              {isAnalyzing ? <RefreshCw className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
              <span className="ml-2">Analyze</span>
            </Button>
          </div>
          
          {aiAnalysis ? (
            <div className="space-y-4">
              <div className="flex items-center gap-4">
                <div className="flex-1">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm text-muted-foreground">Confluence Score</span>
                    <span className="text-lg font-bold">{aiAnalysis.confluence_score || 0}/10</span>
                  </div>
                  <div className="h-2 bg-secondary rounded-full overflow-hidden">
                    <motion.div 
                      initial={{ width: 0 }}
                      animate={{ width: `${(aiAnalysis.confluence_score || 0) * 10}%` }}
                      className={`h-full rounded-full ${
                        aiAnalysis.confluence_score >= 6 ? 'bg-green' : 
                        aiAnalysis.confluence_score >= 4 ? 'bg-primary' : 'bg-red'
                      }`}
                    />
                  </div>
                </div>
                
                <div className={`px-4 py-2 rounded-lg font-bold text-sm ${
                  aiAnalysis.recommendation === 'BUY' ? 'bg-green/20 text-green' :
                  aiAnalysis.recommendation === 'SELL' ? 'bg-red/20 text-red' :
                  'bg-secondary text-muted-foreground'
                }`}>
                  {aiAnalysis.recommendation || 'WAIT'}
                </div>
              </div>
              
              {aiAnalysis.confluence_factors && aiAnalysis.confluence_factors.length > 0 && (
                <div>
                  <p className="text-xs text-muted-foreground mb-2">Active Signals:</p>
                  <div className="flex flex-wrap gap-2">
                    {aiAnalysis.confluence_factors.map((factor: string, i: number) => (
                      <span key={i} className="text-xs px-2 py-1 rounded-full bg-primary/10 text-primary">
                        {factor}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              
              {aiAnalysis.indicators && (
                <div className="grid grid-cols-4 gap-3 pt-3 border-t border-border/50">
                  <div className="text-center">
                    <p className="text-xs text-muted-foreground">RSI</p>
                    <p className={`font-bold ${
                      aiAnalysis.indicators.rsi < 30 ? 'text-green' :
                      aiAnalysis.indicators.rsi > 70 ? 'text-red' : ''
                    }`}>{aiAnalysis.indicators.rsi?.toFixed(1) || '-'}</p>
                  </div>
                  <div className="text-center">
                    <p className="text-xs text-muted-foreground">MACD</p>
                    <p className={`font-bold ${
                      aiAnalysis.indicators.macd_histogram > 0 ? 'text-green' : 'text-red'
                    }`}>{aiAnalysis.indicators.macd_histogram?.toFixed(2) || '-'}</p>
                  </div>
                  <div className="text-center">
                    <p className="text-xs text-muted-foreground">ATR</p>
                    <p className="font-bold">{aiAnalysis.indicators.atr?.toFixed(2) || '-'}</p>
                  </div>
                  <div className="text-center">
                    <p className="text-xs text-muted-foreground">Price</p>
                    <p className="font-bold text-primary">${aiAnalysis.indicators.current_price?.toFixed(2) || '-'}</p>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-8 text-muted-foreground">
              <Brain className="w-8 h-8 mx-auto mb-2 opacity-50" />
              <p>Click "Analyze" to get AI market analysis</p>
              <p className="text-xs mt-1">{bridgeConnected ? 'Ready to analyze' : 'Requires MT5 Bridge connection'}</p>
            </div>
          )}
        </div>

        {/* Trade Log */}
        <div className="glass-card p-4 md:p-6 rounded-2xl">
          <Tabs defaultValue="open" className="w-full">
            <div className="flex items-center justify-between mb-4">
              <TabsList className="bg-secondary/50">
                <TabsTrigger value="open">Open Trades ({openTrades.length})</TabsTrigger>
                <TabsTrigger value="history">History</TabsTrigger>
              </TabsList>
              <Button variant="ghost" size="sm" onClick={loadTerminalData}>
                <RefreshCw className="w-4 h-4" />
              </Button>
            </div>
            
            <TabsContent value="open">
              {openTrades.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground">
                  <Activity className="w-8 h-8 mx-auto mb-2 opacity-50" />
                  <p>{botStatus?.bot_active ? 'Waiting for trade signals...' : 'Start the bot to begin trading'}</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border/50 text-muted-foreground text-xs">
                        <th className="text-left py-2 font-medium">Time</th>
                        <th className="text-left py-2 font-medium">Type</th>
                        <th className="text-right py-2 font-medium">Entry</th>
                        <th className="text-right py-2 font-medium">Lot</th>
                        <th className="text-right py-2 font-medium">SL</th>
                        <th className="text-right py-2 font-medium">TP</th>
                        <th className="text-right py-2 font-medium">P&L</th>
                      </tr>
                    </thead>
                    <tbody>
                      {openTrades.map(trade => (
                        <tr key={trade.id} className="border-b border-border/30">
                          <td className="py-2 text-muted-foreground">
                            {new Date(trade.opened_at).toLocaleTimeString()}
                          </td>
                          <td className={`py-2 font-medium ${trade.trade_type === 'buy' ? 'text-green' : 'text-red'}`}>
                            {trade.trade_type.toUpperCase()}
                          </td>
                          <td className="py-2 text-right">${trade.entry_price.toFixed(2)}</td>
                          <td className="py-2 text-right">{trade.lot_size}</td>
                          <td className="py-2 text-right text-red">${trade.stop_loss.toFixed(2)}</td>
                          <td className="py-2 text-right text-green">${trade.take_profit_1.toFixed(2)}</td>
                          <td className={`py-2 text-right font-medium ${trade.profit_loss >= 0 ? 'text-green' : 'text-red'}`}>
                            ${trade.profit_loss.toFixed(2)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </TabsContent>
            
            <TabsContent value="history">
              {tradeHistory.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground">
                  <Activity className="w-8 h-8 mx-auto mb-2 opacity-50" />
                  <p>No trade history yet</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border/50 text-muted-foreground text-xs">
                        <th className="text-left py-2 font-medium">Date</th>
                        <th className="text-left py-2 font-medium">Type</th>
                        <th className="text-right py-2 font-medium">Entry</th>
                        <th className="text-right py-2 font-medium">Exit</th>
                        <th className="text-right py-2 font-medium">Lot</th>
                        <th className="text-left py-2 font-medium">Reason</th>
                        <th className="text-right py-2 font-medium">P&L</th>
                      </tr>
                    </thead>
                    <tbody>
                      {tradeHistory.map(trade => (
                        <tr key={trade.id} className="border-b border-border/30">
                          <td className="py-2 text-muted-foreground">
                            {new Date(trade.closed_at || trade.created_at).toLocaleDateString()}
                          </td>
                          <td className={`py-2 font-medium ${trade.trade_type === 'buy' ? 'text-green' : 'text-red'}`}>
                            {trade.trade_type.toUpperCase()}
                          </td>
                          <td className="py-2 text-right">${trade.entry_price.toFixed(2)}</td>
                          <td className="py-2 text-right">${(trade.close_price || 0).toFixed(2)}</td>
                          <td className="py-2 text-right">{trade.lot_size}</td>
                          <td className="py-2 text-xs text-muted-foreground uppercase">{trade.close_reason || '-'}</td>
                          <td className={`py-2 text-right font-medium ${trade.profit_loss >= 0 ? 'text-green' : 'text-red'}`}>
                            ${trade.profit_loss.toFixed(2)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </TabsContent>
          </Tabs>
        </div>

        {/* Performance Stats */}
        {performance && (
          <div className="grid md:grid-cols-4 gap-4">
            <GlassCard gold className="p-4 text-center">
              <p className="text-xs text-muted-foreground mb-1">Win Rate</p>
              <p className="text-2xl font-bold text-primary">{performance.overall?.win_rate || 0}%</p>
            </GlassCard>
            <GlassCard gold className="p-4 text-center">
              <p className="text-xs text-muted-foreground mb-1">Profit Factor</p>
              <p className="text-2xl font-bold">{performance.overall?.profit_factor || 0}</p>
            </GlassCard>
            <GlassCard gold className="p-4 text-center">
              <p className="text-xs text-muted-foreground mb-1">Total Trades</p>
              <p className="text-2xl font-bold">{performance.overall?.total_trades || 0}</p>
            </GlassCard>
            <GlassCard gold className="p-4 text-center">
              <p className="text-xs text-muted-foreground mb-1">Net Profit</p>
              <p className={`text-2xl font-bold ${(performance.overall?.net_profit || 0) >= 0 ? 'text-green' : 'text-red'}`}>
                ${(performance.overall?.net_profit || 0).toFixed(2)}
              </p>
            </GlassCard>
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;
