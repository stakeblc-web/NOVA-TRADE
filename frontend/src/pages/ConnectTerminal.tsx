import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { TrendingUp, Server, CheckCircle2, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Progress } from '@/components/ui/progress';
import { useAuth } from '@/contexts/AuthContext';

type Stage = 'form' | 'connecting' | 'success';

const ConnectTerminal = () => {
  const [stage, setStage] = useState<Stage>('form');
  const [progress, setProgress] = useState(0);
  const [server, setServer] = useState('MetaQuotes-Demo');
  const [loginId, setLoginId] = useState('');
  const [password, setPassword] = useState('');
  const { connectTerminal } = useAuth();
  const navigate = useNavigate();

  const handleConnect = (e: React.FormEvent) => {
    e.preventDefault();
    if (!server || !loginId || !password) return;
    setStage('connecting');
    setProgress(0);
    const steps = [10, 25, 40, 55, 70, 85, 95, 100];
    steps.forEach((s, i) => setTimeout(() => {
      setProgress(s);
      if (s === 100) {
        setTimeout(() => {
          connectTerminal();
          setStage('success');
          setTimeout(() => navigate('/dashboard'), 2000);
        }, 500);
      }
    }, (i + 1) * 400));
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-4 relative">
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,_hsl(var(--gold)/0.06)_0%,_transparent_60%)]" />
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="w-full max-w-md relative">
        <div className="text-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center mx-auto mb-4">
            <Server className="w-8 h-8 text-primary" />
          </div>
          <h1 className="text-2xl font-bold">Connect MT5 Terminal</h1>
          <p className="text-muted-foreground text-sm mt-1">Link your MetaTrader 5 account to start auto-trading</p>
        </div>
        <div className="glass-card-gold p-8 rounded-2xl">
          <AnimatePresence mode="wait">
            {stage === 'form' && (
              <motion.form key="form" onSubmit={handleConnect} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="space-y-5">
                <div>
                  <Label className="text-foreground">Server</Label>
                  <Input value={server} onChange={e => setServer(e.target.value)} className="mt-1.5 bg-secondary/50 border-border/50" required />
                </div>
                <div>
                  <Label className="text-foreground">Login ID</Label>
                  <Input value={loginId} onChange={e => setLoginId(e.target.value)} placeholder="12345678" className="mt-1.5 bg-secondary/50 border-border/50" required />
                </div>
                <div>
                  <Label className="text-foreground">Password</Label>
                  <Input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="••••••••" className="mt-1.5 bg-secondary/50 border-border/50" required />
                </div>
                <Button type="submit" className="w-full bg-primary text-primary-foreground hover:bg-primary/90 h-11">Connect Terminal</Button>
              </motion.form>
            )}
            {stage === 'connecting' && (
              <motion.div key="connecting" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-center py-8 space-y-6">
                <Loader2 className="w-12 h-12 text-primary animate-spin mx-auto" />
                <div>
                  <p className="font-semibold mb-2">Connecting to MT5...</p>
                  <p className="text-sm text-muted-foreground mb-4">Authenticating with {server}</p>
                  <Progress value={progress} className="h-2 bg-secondary" />
                  <p className="text-xs text-muted-foreground mt-2">{progress}%</p>
                </div>
              </motion.div>
            )}
            {stage === 'success' && (
              <motion.div key="success" initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }} className="text-center py-8 space-y-4">
                <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring', stiffness: 200 }}>
                  <CheckCircle2 className="w-16 h-16 text-green mx-auto" />
                </motion.div>
                <h2 className="text-xl font-bold">Connected Successfully!</h2>
                <p className="text-sm text-muted-foreground">Redirecting to dashboard...</p>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </motion.div>
    </div>
  );
};

export default ConnectTerminal;
