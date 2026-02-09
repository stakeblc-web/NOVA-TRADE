import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { TrendingUp, Eye, EyeOff, Loader2, Gift } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useAuth } from '@/contexts/AuthContext';
import { useToast } from '@/hooks/use-toast';

const SignUp = () => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const { signUp } = useAuth();
  const navigate = useNavigate();
  const { toast } = useToast();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (password.length < 6) {
      toast({ 
        title: 'Error', 
        description: 'Password must be at least 6 characters.', 
        variant: 'destructive' 
      });
      return;
    }
    
    setIsLoading(true);
    
    try {
      const success = await signUp(name, email, password);
      if (success) {
        toast({ 
          title: '🎉 Welcome to XAU Bot!', 
          description: 'Your 2-day free trial has started. Connect your MT5 terminal to begin trading.' 
        });
        navigate('/connect-terminal');
      } else {
        toast({ 
          title: 'Signup failed', 
          description: 'Email may already be registered.', 
          variant: 'destructive' 
        });
      }
    } catch (error: any) {
      toast({ 
        title: 'Signup failed', 
        description: error.message || 'An error occurred', 
        variant: 'destructive' 
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-4 relative">
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_hsl(var(--gold)/0.06)_0%,_transparent_50%)]" />
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }} className="w-full max-w-md relative">
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-2 mb-4">
            <div className="w-10 h-10 rounded-xl bg-primary flex items-center justify-center">
              <TrendingUp className="w-6 h-6 text-primary-foreground" />
            </div>
            <span className="text-2xl font-bold gold-gradient-text">XAU Bot</span>
          </Link>
          <h1 className="text-2xl font-bold">Create your account</h1>
          <p className="text-muted-foreground text-sm mt-1">Start automated gold trading in minutes</p>
        </div>
        
        {/* Free Trial Banner */}
        <motion.div 
          initial={{ opacity: 0, scale: 0.95 }} 
          animate={{ opacity: 1, scale: 1 }} 
          className="mb-6 glass-card-gold p-4 rounded-xl flex items-center gap-3"
        >
          <div className="w-10 h-10 rounded-full bg-green/20 flex items-center justify-center flex-shrink-0">
            <Gift className="w-5 h-5 text-green" />
          </div>
          <div>
            <p className="font-semibold text-sm">🎁 2-Day Free Trial</p>
            <p className="text-xs text-muted-foreground">No credit card required. Full access to all features.</p>
          </div>
        </motion.div>
        
        <div className="glass-card-gold p-8 rounded-2xl">
          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <Label htmlFor="name" className="text-foreground">Full Name</Label>
              <Input 
                id="name" 
                placeholder="John Doe" 
                value={name} 
                onChange={e => setName(e.target.value)} 
                className="mt-1.5 bg-secondary/50 border-border/50 focus:border-primary" 
                required 
                disabled={isLoading}
              />
            </div>
            <div>
              <Label htmlFor="email" className="text-foreground">Email</Label>
              <Input 
                id="email" 
                type="email" 
                placeholder="trader@example.com" 
                value={email} 
                onChange={e => setEmail(e.target.value)} 
                className="mt-1.5 bg-secondary/50 border-border/50 focus:border-primary" 
                required 
                disabled={isLoading}
              />
            </div>
            <div>
              <Label htmlFor="password" className="text-foreground">Password</Label>
              <div className="relative mt-1.5">
                <Input 
                  id="password" 
                  type={showPw ? 'text' : 'password'} 
                  placeholder="••••••••" 
                  value={password} 
                  onChange={e => setPassword(e.target.value)} 
                  className="bg-secondary/50 border-border/50 focus:border-primary pr-10" 
                  required 
                  disabled={isLoading}
                />
                <button 
                  type="button" 
                  onClick={() => setShowPw(!showPw)} 
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                  disabled={isLoading}
                >
                  {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              <p className="text-xs text-muted-foreground mt-1">Minimum 6 characters</p>
            </div>
            <Button 
              type="submit" 
              className="w-full bg-primary text-primary-foreground hover:bg-primary/90 h-11"
              disabled={isLoading}
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Creating account...
                </>
              ) : (
                'Start Free Trial'
              )}
            </Button>
          </form>
          <p className="text-center text-sm text-muted-foreground mt-6">
            Already have an account? <Link to="/signin" className="text-primary hover:underline">Sign in</Link>
          </p>
        </div>
      </motion.div>
    </div>
  );
};

export default SignUp;
