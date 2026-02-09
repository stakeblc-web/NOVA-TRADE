import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { 
  TrendingUp, Check, Crown, Zap, Shield, ArrowLeft, Copy, 
  Loader2, ExternalLink, Sparkles 
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { useAuth } from '@/contexts/AuthContext';
import { useToast } from '@/hooks/use-toast';
import api from '@/services/api';

const TIER_ICONS = {
  free: Sparkles,
  starter: Zap,
  trader: Crown,
  professional: Shield
};

const TIER_COLORS = {
  free: 'border-gray-500',
  starter: 'border-blue-500',
  trader: 'border-primary gold-glow',
  professional: 'border-purple-500'
};

const Pricing = () => {
  const { user, isAuthenticated, refreshUser } = useAuth();
  const navigate = useNavigate();
  const { toast } = useToast();
  
  const [tiers, setTiers] = useState<any[]>([]);
  const [paymentMethods, setPaymentMethods] = useState<any>(null);
  const [currentSubscription, setCurrentSubscription] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);
  
  // Upgrade dialog state
  const [showUpgradeDialog, setShowUpgradeDialog] = useState(false);
  const [selectedTier, setSelectedTier] = useState<any>(null);
  const [selectedMethod, setSelectedMethod] = useState('usdt_bep20');
  const [txHash, setTxHash] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    loadData();
  }, [isAuthenticated]);

  const loadData = async () => {
    try {
      const [tiersData, methodsData] = await Promise.all([
        api.getSubscriptionTiers(),
        api.getPaymentMethods()
      ]);
      
      setTiers(tiersData);
      setPaymentMethods(methodsData);
      
      if (isAuthenticated) {
        const subData = await api.getMySubscription();
        setCurrentSubscription(subData);
      }
    } catch (error) {
      console.error('Failed to load pricing:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSelectTier = (tier: any) => {
    if (!isAuthenticated) {
      navigate('/signup');
      return;
    }
    
    if (tier.price === 0) {
      toast({ title: 'Free Tier', description: 'You are already on this tier' });
      return;
    }
    
    setSelectedTier(tier);
    setShowUpgradeDialog(true);
  };

  const handleSubmitPayment = async () => {
    if (!txHash.trim()) {
      toast({ title: 'Error', description: 'Please enter transaction hash', variant: 'destructive' });
      return;
    }
    
    setIsSubmitting(true);
    try {
      await api.upgradeSubscription({
        tier: selectedTier.tier,
        payment_method: selectedMethod,
        transaction_hash: txHash
      });
      
      toast({
        title: '✅ Payment Submitted',
        description: 'Your payment is being verified. You will be upgraded within 24 hours.'
      });
      
      setShowUpgradeDialog(false);
      setTxHash('');
      await refreshUser();
    } catch (error: any) {
      toast({ title: 'Error', description: error.message, variant: 'destructive' });
    } finally {
      setIsSubmitting(false);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    toast({ title: 'Copied!', description: 'Address copied to clipboard' });
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-primary animate-spin" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 bg-background/80 backdrop-blur-xl border-b border-border/50">
        <div className="container flex items-center justify-between h-16">
          <Link to="/" className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
              <TrendingUp className="w-5 h-5 text-primary-foreground" />
            </div>
            <span className="text-xl font-bold gold-gradient-text">XAU Bot</span>
          </Link>
          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <>
                <Button variant="ghost" onClick={() => navigate('/dashboard')}>
                  <ArrowLeft className="w-4 h-4 mr-2" /> Dashboard
                </Button>
              </>
            ) : (
              <>
                <Button variant="ghost" asChild><Link to="/signin">Sign In</Link></Button>
                <Button asChild className="bg-primary text-primary-foreground">
                  <Link to="/signup">Get Started</Link>
                </Button>
              </>
            )}
          </div>
        </div>
      </header>

      <div className="container py-12 md:py-20">
        {/* Header */}
        <div className="text-center mb-12">
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
            <h1 className="text-4xl md:text-5xl font-bold mb-4">
              Choose Your <span className="gold-gradient-text">Trading Plan</span>
            </h1>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              Start with a free trial and upgrade when you're ready. All plans include our AI-powered trading algorithm.
            </p>
          </motion.div>
        </div>

        {/* Current Subscription Banner */}
        {currentSubscription && (
          <motion.div 
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-8 p-4 rounded-xl glass-card-gold max-w-2xl mx-auto"
          >
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div>
                <p className="text-sm text-muted-foreground">Current Plan</p>
                <p className="text-lg font-bold capitalize">{currentSubscription.name}</p>
              </div>
              <div className="text-right">
                <p className="text-sm text-muted-foreground">
                  {currentSubscription.is_active ? 'Active' : 'Expired'}
                </p>
                {currentSubscription.days_remaining !== null && (
                  <p className="text-sm">
                    {currentSubscription.days_remaining} days remaining
                  </p>
                )}
              </div>
            </div>
          </motion.div>
        )}

        {/* Pricing Cards */}
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6 max-w-6xl mx-auto">
          {tiers.map((tier, index) => {
            const Icon = TIER_ICONS[tier.tier as keyof typeof TIER_ICONS] || Zap;
            const isCurrentTier = currentSubscription?.tier === tier.tier;
            const isPopular = tier.is_popular;
            
            return (
              <motion.div
                key={tier.tier}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
                className={`relative glass-card p-6 rounded-2xl border-2 ${
                  isPopular ? TIER_COLORS.trader : 'border-border/50'
                } ${isCurrentTier ? 'ring-2 ring-green' : ''}`}
              >
                {isPopular && (
                  <div className="absolute -top-3 left-1/2 -translate-x-1/2 px-4 py-1 rounded-full bg-primary text-primary-foreground text-xs font-bold">
                    MOST POPULAR
                  </div>
                )}
                
                {isCurrentTier && (
                  <div className="absolute -top-3 right-4 px-3 py-1 rounded-full bg-green text-white text-xs font-bold">
                    CURRENT
                  </div>
                )}
                
                <div className="text-center mb-6">
                  <div className={`w-12 h-12 rounded-xl ${isPopular ? 'bg-primary/20' : 'bg-secondary'} flex items-center justify-center mx-auto mb-4`}>
                    <Icon className={`w-6 h-6 ${isPopular ? 'text-primary' : 'text-muted-foreground'}`} />
                  </div>
                  <h3 className="text-xl font-bold">{tier.name}</h3>
                  <div className="mt-2">
                    <span className="text-3xl font-bold">${tier.price}</span>
                    {tier.price > 0 && <span className="text-muted-foreground">/month</span>}
                  </div>
                  {tier.profit_share > 0 && (
                    <p className="text-sm text-muted-foreground mt-1">
                      {tier.profit_share}% profit share
                    </p>
                  )}
                </div>
                
                <ul className="space-y-3 mb-6">
                  {tier.features.map((feature: string, i: number) => (
                    <li key={i} className="flex items-start gap-2 text-sm">
                      <Check className="w-4 h-4 text-green flex-shrink-0 mt-0.5" />
                      <span>{feature}</span>
                    </li>
                  ))}
                </ul>
                
                <Button
                  className={`w-full ${isPopular ? 'bg-primary text-primary-foreground' : ''}`}
                  variant={isPopular ? 'default' : 'outline'}
                  disabled={isCurrentTier}
                  onClick={() => handleSelectTier(tier)}
                >
                  {isCurrentTier ? 'Current Plan' : tier.price === 0 ? 'Start Free' : 'Upgrade Now'}
                </Button>
              </motion.div>
            );
          })}
        </div>

        {/* Payment Info */}
        <motion.div 
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.5 }}
          className="mt-12 text-center"
        >
          <p className="text-muted-foreground">
            Payments are processed manually via USDT. After payment, your account will be upgraded within 24 hours.
          </p>
        </motion.div>
      </div>

      {/* Upgrade Dialog */}
      <Dialog open={showUpgradeDialog} onOpenChange={setShowUpgradeDialog}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Crown className="w-5 h-5 text-primary" />
              Upgrade to {selectedTier?.name}
            </DialogTitle>
          </DialogHeader>
          
          <div className="space-y-6">
            {/* Amount */}
            <div className="p-4 rounded-lg bg-secondary/50">
              <p className="text-sm text-muted-foreground">Amount to pay</p>
              <p className="text-2xl font-bold">${selectedTier?.price} USDT</p>
            </div>
            
            {/* Payment Method Selection */}
            <div>
              <Label className="mb-3 block">Select Payment Method</Label>
              <RadioGroup value={selectedMethod} onValueChange={setSelectedMethod}>
                {paymentMethods?.methods?.filter((m: any) => !m.disabled).map((method: any) => (
                  <div 
                    key={method.id}
                    className={`flex items-center justify-between p-4 rounded-lg border cursor-pointer transition-colors ${
                      selectedMethod === method.id ? 'border-primary bg-primary/5' : 'border-border'
                    }`}
                    onClick={() => setSelectedMethod(method.id)}
                  >
                    <div className="flex items-center gap-3">
                      <RadioGroupItem value={method.id} id={method.id} />
                      <div>
                        <p className="font-medium">{method.name}</p>
                        <p className="text-xs text-muted-foreground">{method.network}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </RadioGroup>
            </div>
            
            {/* Wallet Address */}
            {selectedMethod && (
              <div>
                <Label className="mb-2 block">Send USDT to this address:</Label>
                <div className="flex gap-2">
                  <Input 
                    value={paymentMethods?.methods?.find((m: any) => m.id === selectedMethod)?.address || ''}
                    readOnly
                    className="font-mono text-sm"
                  />
                  <Button 
                    variant="outline" 
                    size="icon"
                    onClick={() => copyToClipboard(
                      paymentMethods?.methods?.find((m: any) => m.id === selectedMethod)?.address || ''
                    )}
                  >
                    <Copy className="w-4 h-4" />
                  </Button>
                </div>
              </div>
            )}
            
            {/* Transaction Hash Input */}
            <div>
              <Label className="mb-2 block">Transaction Hash</Label>
              <Input 
                placeholder="Enter your transaction hash after payment"
                value={txHash}
                onChange={e => setTxHash(e.target.value)}
              />
              <p className="text-xs text-muted-foreground mt-1">
                Paste the transaction hash from your wallet after sending payment
              </p>
            </div>
            
            {/* Submit Button */}
            <Button 
              className="w-full bg-primary text-primary-foreground"
              onClick={handleSubmitPayment}
              disabled={isSubmitting || !txHash.trim()}
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Submitting...
                </>
              ) : (
                'Submit Payment'
              )}
            </Button>
            
            <p className="text-xs text-center text-muted-foreground">
              Your subscription will be activated within 24 hours after verification.
            </p>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default Pricing;
