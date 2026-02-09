import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { TrendingUp, Server, CheckCircle2, Loader2, Download, Copy, AlertCircle, Wifi, WifiOff, Trash2, RefreshCw, ExternalLink } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Progress } from '@/components/ui/progress';
import { useAuth } from '@/contexts/AuthContext';
import { useToast } from '@/hooks/use-toast';
import api from '@/services/api';

type Stage = 'loading' | 'connected' | 'form' | 'connecting' | 'success' | 'bridge-info';

const ConnectTerminal = () => {
  const [stage, setStage] = useState<Stage>('loading');
  const [progress, setProgress] = useState(0);
  const [server, setServer] = useState('Exness-MT5Trial16');
  const [loginId, setLoginId] = useState('261865470');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [bridgeInfo, setBridgeInfo] = useState<{ terminal_id: string; bridge_token: string } | null>(null);
  const [existingTerminals, setExistingTerminals] = useState<any[]>([]);
  const [selectedTerminal, setSelectedTerminal] = useState<any>(null);
  const [bridgeConnected, setBridgeConnected] = useState(false);
  const [lastHeartbeat, setLastHeartbeat] = useState<Date | null>(null);
  const { user, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const { toast } = useToast();
  
  // WebSocket for real-time status
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/signin');
      return;
    }
    loadTerminals();
    connectWebSocket();
    
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [isAuthenticated]);

  const connectWebSocket = useCallback(() => {
    const token = localStorage.getItem('xau_token');
    if (!token) return;
    
    const wsUrl = `${import.meta.env.REACT_APP_BACKEND_URL?.replace('https', 'wss').replace('http', 'ws')}/api/ws/user/${token}`;
    
    try {
      wsRef.current = new WebSocket(wsUrl);
      
      wsRef.current.onopen = () => {
        console.log('WebSocket connected');
      };
      
      wsRef.current.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleWebSocketMessage(data);
      };
      
      wsRef.current.onerror = (error) => {
        console.error('WebSocket error:', error);
      };
      
      wsRef.current.onclose = () => {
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
            // Update terminal status
            if (selectedTerminal) {
              setSelectedTerminal((prev: any) => ({
                ...prev,
                connection_status: 'connected'
              }));
            }
          }
        }
        break;
        
      case 'bridge_connected':
        setBridgeConnected(true);
        setLastHeartbeat(new Date());
        toast({ title: '✓ Bridge Connected', description: 'MT5 bridge is now online!' });
        // Refresh terminal data
        loadTerminals();
        break;
        
      case 'bridge_disconnected':
        setBridgeConnected(false);
        toast({ title: '✗ Bridge Disconnected', description: 'MT5 bridge went offline', variant: 'destructive' });
        // Refresh terminal data
        loadTerminals();
        break;
        
      case 'bridge_heartbeat':
        setLastHeartbeat(new Date());
        setBridgeConnected(true);
        break;
        
      case 'ping':
        if (wsRef.current) {
          wsRef.current.send(JSON.stringify({ type: 'pong' }));
        }
        break;
    }
  }, [selectedTerminal, toast]);

  const loadTerminals = async () => {
    try {
      const terminals = await api.getTerminals();
      setExistingTerminals(terminals);
      
      if (terminals.length > 0) {
        const terminal = terminals[0];
        setSelectedTerminal(terminal);
        
        // Check real connection status
        const isConnected = terminal.connection_status === 'connected';
        setBridgeConnected(isConnected);
        
        setStage('connected');
      } else {
        setStage('form');
      }
    } catch (error) {
      console.error('Failed to load terminals:', error);
      setStage('form');
    }
  };

  const handleConnect = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!server || !loginId || !password) return;
    
    setIsLoading(true);
    setStage('connecting');
    setProgress(0);
    
    try {
      const progressInterval = setInterval(() => {
        setProgress(prev => Math.min(prev + 10, 90));
      }, 200);
      
      const response = await api.connectTerminal({
        account_id: loginId,
        server: server,
        password: password
      });
      
      clearInterval(progressInterval);
      setProgress(100);
      
      setBridgeInfo({
        terminal_id: response.terminal_id,
        bridge_token: response.bridge_token
      });
      
      setTimeout(() => {
        setStage('bridge-info');
      }, 500);
      
    } catch (error: any) {
      setStage('form');
      toast({
        title: 'Connection failed',
        description: error.message || 'Failed to register terminal',
        variant: 'destructive'
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleDisconnect = async () => {
    if (!selectedTerminal) return;
    
    try {
      await api.disconnectTerminal(selectedTerminal.id);
      toast({ title: 'Terminal disconnected' });
      setSelectedTerminal(null);
      setExistingTerminals([]);
      setBridgeConnected(false);
      setStage('form');
    } catch (error: any) {
      toast({ title: 'Error', description: error.message, variant: 'destructive' });
    }
  };

  const handleGetBridgeToken = async () => {
    if (!selectedTerminal) return;
    
    try {
      const data = await api.getBridgeToken(selectedTerminal.id);
      setBridgeInfo({
        terminal_id: data.terminal_id,
        bridge_token: data.bridge_token
      });
      setStage('bridge-info');
    } catch (error: any) {
      toast({ title: 'Error', description: error.message, variant: 'destructive' });
    }
  };

  const copyToClipboard = (text: string, label: string) => {
    navigator.clipboard.writeText(text);
    toast({ title: 'Copied!', description: `${label} copied to clipboard` });
  };

  const goToDashboard = () => {
    navigate('/dashboard');
  };

  const formatTime = (date: Date | null) => {
    if (!date) return 'Never';
    const seconds = Math.floor((new Date().getTime() - date.getTime()) / 1000);
    if (seconds < 10) return 'Just now';
    if (seconds < 60) return `${seconds}s ago`;
    return `${Math.floor(seconds / 60)}m ago`;
  };

  // Loading state
  if (stage === 'loading') {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-primary animate-spin" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-4 relative">
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,_hsl(var(--gold)/0.06)_0%,_transparent_60%)]" />
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="w-full max-w-lg relative">
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-2 mb-4">
            <div className="w-10 h-10 rounded-xl bg-primary flex items-center justify-center">
              <TrendingUp className="w-6 h-6 text-primary-foreground" />
            </div>
            <span className="text-2xl font-bold gold-gradient-text">XAU Bot</span>
          </Link>
          <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center mx-auto mb-4">
            <Server className="w-8 h-8 text-primary" />
          </div>
          <h1 className="text-2xl font-bold">
            {stage === 'connected' ? 'MT5 Terminal Status' : 'Connect MT5 Terminal'}
          </h1>
          <p className="text-muted-foreground text-sm mt-1">
            {stage === 'connected' 
              ? (bridgeConnected ? 'Bridge connected and ready to trade!' : 'Download and run the bridge to start trading') 
              : 'Link your MetaTrader 5 account to start auto-trading'}
          </p>
        </div>
        
        <div className="glass-card-gold p-8 rounded-2xl">
          <AnimatePresence mode="wait">
            
            {/* ALREADY CONNECTED STATE */}
            {stage === 'connected' && selectedTerminal && (
              <motion.div key="connected" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">
                <div className="text-center">
                  <motion.div 
                    initial={{ scale: 0 }} 
                    animate={{ scale: 1 }} 
                    transition={{ type: 'spring', stiffness: 200 }}
                  >
                    {bridgeConnected ? (
                      <div className="w-16 h-16 rounded-full bg-green/20 flex items-center justify-center mx-auto mb-4">
                        <Wifi className="w-8 h-8 text-green animate-pulse" />
                      </div>
                    ) : (
                      <div className="w-16 h-16 rounded-full bg-yellow-500/20 flex items-center justify-center mx-auto mb-4">
                        <WifiOff className="w-8 h-8 text-yellow-500" />
                      </div>
                    )}
                  </motion.div>
                  <h2 className="text-xl font-bold">
                    {bridgeConnected ? '✓ Bridge Connected' : 'Terminal Registered'}
                  </h2>
                  {bridgeConnected && lastHeartbeat && (
                    <p className="text-xs text-muted-foreground mt-1">
                      Last heartbeat: {formatTime(lastHeartbeat)}
                    </p>
                  )}
                </div>
                
                {/* Terminal Info */}
                <div className="glass-card p-4 rounded-xl space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-muted-foreground">Account ID</span>
                    <span className="font-mono font-medium">{selectedTerminal.account_id}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-muted-foreground">Server</span>
                    <span className="font-mono">{selectedTerminal.server}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-muted-foreground">Bridge Status</span>
                    <motion.div 
                      animate={{ scale: bridgeConnected ? [1, 1.05, 1] : 1 }}
                      transition={{ duration: 1, repeat: bridgeConnected ? Infinity : 0 }}
                      className={`flex items-center gap-1.5 px-2 py-1 rounded-full ${
                        bridgeConnected
                          ? 'bg-green/20 text-green' 
                          : 'bg-yellow-500/20 text-yellow-500'
                      }`}
                    >
                      {bridgeConnected ? (
                        <>
                          <Wifi className="w-3 h-3" />
                          <span className="text-xs font-medium">CONNECTED</span>
                        </>
                      ) : (
                        <>
                          <WifiOff className="w-3 h-3" />
                          <span className="text-xs font-medium">AWAITING BRIDGE</span>
                        </>
                      )}
                    </motion.div>
                  </div>
                  {selectedTerminal.account_balance > 0 && (
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-muted-foreground">Balance</span>
                      <span className="font-medium text-green">${selectedTerminal.account_balance.toLocaleString()}</span>
                    </div>
                  )}
                </div>
                
                {/* Instructions when not connected */}
                {!bridgeConnected && (
                  <motion.div 
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="p-4 rounded-lg bg-yellow-500/10 border border-yellow-500/20"
                  >
                    <div className="flex items-start gap-2">
                      <AlertCircle className="w-5 h-5 text-yellow-500 flex-shrink-0 mt-0.5" />
                      <div className="text-sm">
                        <p className="font-medium text-yellow-500">Bridge Not Running</p>
                        <p className="text-muted-foreground mt-1">
                          Download and run the MT5 Bridge on your Windows PC to start trading.
                        </p>
                      </div>
                    </div>
                  </motion.div>
                )}
                
                {/* Actions */}
                <div className="space-y-3">
                  <Button 
                    className="w-full bg-primary text-primary-foreground"
                    onClick={goToDashboard}
                  >
                    Go to Dashboard
                  </Button>
                  
                  <Button 
                    variant="outline"
                    className="w-full"
                    onClick={handleGetBridgeToken}
                  >
                    <Download className="w-4 h-4 mr-2" />
                    {bridgeConnected ? 'View Bridge Credentials' : 'Download Bridge / Get Token'}
                  </Button>
                  
                  <div className="flex gap-2">
                    <Button 
                      variant="ghost"
                      className="flex-1"
                      onClick={loadTerminals}
                    >
                      <RefreshCw className="w-4 h-4 mr-2" />
                      Refresh Status
                    </Button>
                    
                    <Button 
                      variant="ghost"
                      className="flex-1 text-red hover:text-red hover:bg-red/10"
                      onClick={handleDisconnect}
                    >
                      <Trash2 className="w-4 h-4 mr-2" />
                      Disconnect
                    </Button>
                  </div>
                </div>
              </motion.div>
            )}
            
            {/* NEW CONNECTION FORM */}
            {stage === 'form' && (
              <motion.form key="form" onSubmit={handleConnect} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="space-y-5">
                <div>
                  <Label className="text-foreground">Broker Server</Label>
                  <Input 
                    value={server} 
                    onChange={e => setServer(e.target.value)} 
                    placeholder="e.g., MetaQuotes-Demo, ICMarkets-Live"
                    className="mt-1.5 bg-secondary/50 border-border/50" 
                    required 
                  />
                  <p className="text-xs text-muted-foreground mt-1">Enter your MT5 broker server name</p>
                </div>
                <div>
                  <Label className="text-foreground">Login ID (Account Number)</Label>
                  <Input 
                    value={loginId} 
                    onChange={e => setLoginId(e.target.value)} 
                    placeholder="12345678" 
                    className="mt-1.5 bg-secondary/50 border-border/50" 
                    required 
                  />
                </div>
                <div>
                  <Label className="text-foreground">Trading Password</Label>
                  <Input 
                    type="password" 
                    value={password} 
                    onChange={e => setPassword(e.target.value)} 
                    placeholder="••••••••" 
                    className="mt-1.5 bg-secondary/50 border-border/50" 
                    required 
                  />
                  <p className="text-xs text-muted-foreground mt-1">Your MT5 trading password (not investor password)</p>
                </div>
                <Button 
                  type="submit" 
                  className="w-full bg-primary text-primary-foreground hover:bg-primary/90 h-11"
                  disabled={isLoading}
                >
                  {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Connect Terminal'}
                </Button>
              </motion.form>
            )}
            
            {/* CONNECTING STATE */}
            {stage === 'connecting' && (
              <motion.div key="connecting" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-center py-8 space-y-6">
                <Loader2 className="w-12 h-12 text-primary animate-spin mx-auto" />
                <div>
                  <p className="font-semibold mb-2">Registering Terminal...</p>
                  <p className="text-sm text-muted-foreground mb-4">Setting up connection to {server}</p>
                  <Progress value={progress} className="h-2 bg-secondary" />
                  <p className="text-xs text-muted-foreground mt-2">{progress}%</p>
                </div>
              </motion.div>
            )}
            
            {/* BRIDGE INFO STATE */}
            {stage === 'bridge-info' && bridgeInfo && (
              <motion.div key="bridge-info" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">
                <div className="text-center">
                  <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring', stiffness: 200 }}>
                    <CheckCircle2 className="w-16 h-16 text-green mx-auto mb-4" />
                  </motion.div>
                  <h2 className="text-xl font-bold">Terminal Ready!</h2>
                  <p className="text-sm text-muted-foreground mt-1">Download and run the MT5 Bridge</p>
                </div>
                
                {/* Download Section */}
                <div className="glass-card p-4 rounded-xl space-y-4">
                  <div className="flex items-start gap-2">
                    <AlertCircle className="w-5 h-5 text-primary flex-shrink-0 mt-0.5" />
                    <div className="text-sm">
                      <p className="font-medium">Important: Install MT5 Bridge</p>
                      <p className="text-muted-foreground">Download and run the bridge on your Windows PC with MT5 installed.</p>
                    </div>
                  </div>
                  
                  <a 
                    href="/api/download/mt5-bridge" 
                    download="XAUBot_MT5_Bridge.zip"
                    className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-primary text-primary-foreground font-medium hover:bg-primary/90 transition-colors"
                  >
                    <Download className="w-4 h-4" />
                    Download MT5 Bridge (Windows)
                  </a>
                  
                  <div className="text-xs text-muted-foreground space-y-1 p-3 bg-secondary/30 rounded-lg">
                    <p className="font-medium">Quick Setup:</p>
                    <ol className="list-decimal list-inside space-y-1">
                      <li>Extract the ZIP file</li>
                      <li>Install Python 3.10+ (python.org)</li>
                      <li>Run: <code className="bg-background px-1 rounded">pip install -r requirements.txt</code></li>
                      <li>Run: <code className="bg-background px-1 rounded">python mt5_bridge_app.py</code></li>
                      <li>Enter Terminal ID and Token in the GUI</li>
                    </ol>
                    <p className="mt-2 font-medium text-primary">Or build standalone .exe: Run build_exe.bat</p>
                  </div>
                </div>
                
                {/* Credentials */}
                <div className="space-y-3">
                  <div>
                    <Label className="text-xs text-muted-foreground">Terminal ID</Label>
                    <div className="flex gap-2 mt-1">
                      <Input value={bridgeInfo.terminal_id} readOnly className="bg-secondary/30 text-sm font-mono" />
                      <Button 
                        variant="outline" 
                        size="icon"
                        onClick={() => copyToClipboard(bridgeInfo.terminal_id, 'Terminal ID')}
                      >
                        <Copy className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                  <div>
                    <Label className="text-xs text-muted-foreground">Bridge Token (Keep Secret!)</Label>
                    <div className="flex gap-2 mt-1">
                      <Input value={bridgeInfo.bridge_token} readOnly className="bg-secondary/30 text-sm font-mono" />
                      <Button 
                        variant="outline" 
                        size="icon"
                        onClick={() => copyToClipboard(bridgeInfo.bridge_token, 'Bridge Token')}
                      >
                        <Copy className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                </div>
                
                {/* Actions */}
                <div className="pt-4 space-y-3">
                  <Button 
                    className="w-full bg-primary text-primary-foreground hover:bg-primary/90"
                    onClick={goToDashboard}
                  >
                    Continue to Dashboard
                  </Button>
                  <Button 
                    variant="outline"
                    className="w-full"
                    onClick={() => {
                      setStage('connected');
                      loadTerminals();
                    }}
                  >
                    Back to Terminal Status
                  </Button>
                  <p className="text-xs text-center text-muted-foreground">
                    The dashboard will show "CONNECTED" when your bridge is running.
                  </p>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </motion.div>
    </div>
  );
};

export default ConnectTerminal;
