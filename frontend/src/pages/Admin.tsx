import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { 
  TrendingUp, Users, Bot, BarChart3, DollarSign, LogOut, Shield, 
  Activity, ToggleLeft, ToggleRight, Search, CheckCircle, XCircle,
  RefreshCw, Settings, CreditCard, Eye, Copy, AlertCircle
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { GlassCard } from '@/components/GlassCard';
import { useAuth } from '@/contexts/AuthContext';
import { useToast } from '@/hooks/use-toast';
import api from '@/services/api';

const Admin = () => {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const { toast } = useToast();
  
  const [stats, setStats] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [payments, setPayments] = useState<any[]>([]);
  const [paymentSettings, setPaymentSettings] = useState<any>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [paymentFilter, setPaymentFilter] = useState('all');
  const [isLoading, setIsLoading] = useState(true);
  
  // Edit states
  const [editingBep20, setEditingBep20] = useState('');
  const [editingTrc20, setEditingTrc20] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    if (!user || user.role !== 'admin') {
      navigate('/signin');
      return;
    }
    loadData();
  }, [user]);

  const loadData = async () => {
    try {
      const [statsData, usersData, paymentsData, settingsData] = await Promise.all([
        api.adminGetStats(),
        api.adminGetUsers(),
        api.adminGetPayments(),
        api.adminGetPaymentSettings()
      ]);
      
      setStats(statsData);
      setUsers(usersData);
      setPayments(paymentsData);
      setPaymentSettings(settingsData);
      setEditingBep20(settingsData.usdt_bep20_address || '');
      setEditingTrc20(settingsData.usdt_trc20_address || '');
    } catch (error) {
      console.error('Failed to load admin data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleToggleUserStatus = async (userId: string, currentStatus: boolean) => {
    try {
      await api.adminUpdateUser(userId, { is_active: !currentStatus });
      toast({ title: 'User updated', description: `User ${!currentStatus ? 'activated' : 'deactivated'}` });
      loadData();
    } catch (error: any) {
      toast({ title: 'Error', description: error.message, variant: 'destructive' });
    }
  };

  const handleUpgradeUser = async (userId: string, tier: string) => {
    try {
      await api.adminUpdateUser(userId, { subscription_tier: tier });
      toast({ title: 'Subscription updated', description: `User upgraded to ${tier}` });
      loadData();
    } catch (error: any) {
      toast({ title: 'Error', description: error.message, variant: 'destructive' });
    }
  };

  const handlePaymentAction = async (paymentId: string, action: 'confirmed' | 'rejected') => {
    try {
      await api.adminConfirmPayment(paymentId, action);
      toast({ 
        title: action === 'confirmed' ? '✅ Payment Confirmed' : '❌ Payment Rejected',
        description: 'User subscription has been updated'
      });
      loadData();
    } catch (error: any) {
      toast({ title: 'Error', description: error.message, variant: 'destructive' });
    }
  };

  const handleSavePaymentSettings = async () => {
    setIsSaving(true);
    try {
      await api.adminUpdatePaymentSettings({
        usdt_bep20_address: editingBep20,
        usdt_trc20_address: editingTrc20
      });
      toast({ title: 'Settings saved', description: 'Payment addresses updated' });
      loadData();
    } catch (error: any) {
      toast({ title: 'Error', description: error.message, variant: 'destructive' });
    } finally {
      setIsSaving(false);
    }
  };

  const filteredUsers = users.filter(u => 
    u.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    u.email.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const filteredPayments = payments.filter(p => 
    paymentFilter === 'all' || p.status === paymentFilter
  );

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <RefreshCw className="w-8 h-8 text-primary animate-spin" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 bg-background/80 backdrop-blur-xl border-b border-border/50">
        <div className="flex items-center justify-between px-6 h-14">
          <Link to="/" className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
              <TrendingUp className="w-5 h-5 text-primary-foreground" />
            </div>
            <span className="font-bold gold-gradient-text">XAU Bot</span>
            <span className="text-xs px-2 py-0.5 rounded-full bg-primary/20 text-primary font-medium">Admin</span>
          </Link>
          <div className="flex items-center gap-4">
            <Button variant="outline" size="sm" onClick={() => navigate('/dashboard')}>
              Dashboard
            </Button>
            <Button variant="ghost" size="icon" onClick={() => { signOut(); navigate('/'); }}>
              <LogOut className="w-4 h-4" />
            </Button>
          </div>
        </div>
      </header>

      <div className="p-4 md:p-6 space-y-6 max-w-[1600px] mx-auto">
        {/* Stats Cards */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <GlassCard gold className="p-5">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center">
                <Users className="w-5 h-5 text-primary" />
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Total Users</p>
                <p className="text-xl font-bold">{stats?.users?.total || 0}</p>
              </div>
            </div>
          </GlassCard>
          <GlassCard gold className="p-5">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-green/10 flex items-center justify-center">
                <Bot className="w-5 h-5 text-green" />
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Active Bots</p>
                <p className="text-xl font-bold">{stats?.trading?.active_bots || 0}</p>
              </div>
            </div>
          </GlassCard>
          <GlassCard gold className="p-5">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center">
                <BarChart3 className="w-5 h-5 text-primary" />
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Total Trades</p>
                <p className="text-xl font-bold">{stats?.trading?.total_trades || 0}</p>
              </div>
            </div>
          </GlassCard>
          <GlassCard gold className="p-5">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-green/10 flex items-center justify-center">
                <DollarSign className="w-5 h-5 text-green" />
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Revenue</p>
                <p className="text-xl font-bold">${stats?.revenue?.total || 0}</p>
              </div>
            </div>
          </GlassCard>
        </div>

        {/* Main Tabs */}
        <Tabs defaultValue="users" className="w-full">
          <TabsList className="bg-secondary/50 mb-4">
            <TabsTrigger value="users" className="flex items-center gap-2">
              <Users className="w-4 h-4" /> Users
            </TabsTrigger>
            <TabsTrigger value="payments" className="flex items-center gap-2">
              <CreditCard className="w-4 h-4" /> Payments
              {payments.filter(p => p.status === 'pending').length > 0 && (
                <span className="ml-1 px-1.5 py-0.5 text-xs rounded-full bg-red text-white">
                  {payments.filter(p => p.status === 'pending').length}
                </span>
              )}
            </TabsTrigger>
            <TabsTrigger value="settings" className="flex items-center gap-2">
              <Settings className="w-4 h-4" /> Settings
            </TabsTrigger>
          </TabsList>

          {/* Users Tab */}
          <TabsContent value="users">
            <div className="glass-card p-4 md:p-6 rounded-2xl">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold flex items-center gap-2">
                  <Users className="w-4 h-4 text-primary" /> User Management
                </h3>
                <div className="flex items-center gap-2">
                  <div className="relative">
                    <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
                    <Input 
                      placeholder="Search users..." 
                      value={searchTerm}
                      onChange={e => setSearchTerm(e.target.value)}
                      className="pl-9 w-64 bg-secondary/50"
                    />
                  </div>
                  <Button variant="outline" size="icon" onClick={loadData}>
                    <RefreshCw className="w-4 h-4" />
                  </Button>
                </div>
              </div>
              
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-border/50 text-muted-foreground text-xs">
                      <th className="text-left py-2 font-medium">User</th>
                      <th className="text-left py-2 font-medium">Tier</th>
                      <th className="text-right py-2 font-medium">Terminals</th>
                      <th className="text-right py-2 font-medium">Trades</th>
                      <th className="text-center py-2 font-medium">Status</th>
                      <th className="text-center py-2 font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredUsers.map((u, i) => (
                      <motion.tr 
                        key={u.id} 
                        initial={{ opacity: 0, y: 5 }} 
                        animate={{ opacity: 1, y: 0 }} 
                        transition={{ delay: i * 0.03 }} 
                        className="border-b border-border/30"
                      >
                        <td className="py-3">
                          <p className="font-medium">{u.name}</p>
                          <p className="text-xs text-muted-foreground">{u.email}</p>
                        </td>
                        <td className="py-3">
                          <Select 
                            value={u.subscription_tier} 
                            onValueChange={v => handleUpgradeUser(u.id, v)}
                          >
                            <SelectTrigger className="w-32 h-8 text-xs">
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="free">Free</SelectItem>
                              <SelectItem value="starter">Starter</SelectItem>
                              <SelectItem value="trader">Trader</SelectItem>
                              <SelectItem value="professional">Professional</SelectItem>
                            </SelectContent>
                          </Select>
                        </td>
                        <td className="py-3 text-right">{u.terminal_count}</td>
                        <td className="py-3 text-right">{u.total_trades}</td>
                        <td className="py-3 text-center">
                          <span className={`text-xs px-2 py-1 rounded-full ${u.is_active ? 'bg-green/10 text-green' : 'bg-red/10 text-red'}`}>
                            {u.is_active ? 'Active' : 'Suspended'}
                          </span>
                        </td>
                        <td className="py-3 text-center">
                          <Button 
                            variant="ghost" 
                            size="icon" 
                            className="h-7 w-7"
                            onClick={() => handleToggleUserStatus(u.id, u.is_active)}
                          >
                            {u.is_active ? (
                              <ToggleRight className="w-4 h-4 text-green" />
                            ) : (
                              <ToggleLeft className="w-4 h-4 text-muted-foreground" />
                            )}
                          </Button>
                        </td>
                      </motion.tr>
                    ))}
                  </tbody>
                </table>
              </div>
              
              {/* Tier Stats */}
              <div className="mt-6 pt-4 border-t border-border/50">
                <p className="text-sm text-muted-foreground mb-3">Subscription Breakdown</p>
                <div className="flex gap-4 flex-wrap">
                  {Object.entries(stats?.users?.by_tier || {}).map(([tier, count]) => (
                    <div key={tier} className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-secondary/50">
                      <span className="capitalize text-sm">{tier}:</span>
                      <span className="font-medium">{count as number}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </TabsContent>

          {/* Payments Tab */}
          <TabsContent value="payments">
            <div className="glass-card p-4 md:p-6 rounded-2xl">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold flex items-center gap-2">
                  <CreditCard className="w-4 h-4 text-primary" /> Payment Management
                </h3>
                <div className="flex items-center gap-2">
                  <Select value={paymentFilter} onValueChange={setPaymentFilter}>
                    <SelectTrigger className="w-36">
                      <SelectValue placeholder="Filter" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All Payments</SelectItem>
                      <SelectItem value="pending">Pending</SelectItem>
                      <SelectItem value="confirmed">Confirmed</SelectItem>
                      <SelectItem value="rejected">Rejected</SelectItem>
                    </SelectContent>
                  </Select>
                  <Button variant="outline" size="icon" onClick={loadData}>
                    <RefreshCw className="w-4 h-4" />
                  </Button>
                </div>
              </div>
              
              {filteredPayments.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground">
                  <CreditCard className="w-8 h-8 mx-auto mb-2 opacity-50" />
                  <p>No payments found</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border/50 text-muted-foreground text-xs">
                        <th className="text-left py-2 font-medium">User</th>
                        <th className="text-left py-2 font-medium">Amount</th>
                        <th className="text-left py-2 font-medium">Method</th>
                        <th className="text-left py-2 font-medium">Tier</th>
                        <th className="text-left py-2 font-medium">TX Hash</th>
                        <th className="text-center py-2 font-medium">Status</th>
                        <th className="text-center py-2 font-medium">Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredPayments.map((p, i) => (
                        <motion.tr 
                          key={p.id}
                          initial={{ opacity: 0 }}
                          animate={{ opacity: 1 }}
                          transition={{ delay: i * 0.03 }}
                          className={`border-b border-border/30 ${p.status === 'pending' ? 'bg-yellow-500/5' : ''}`}
                        >
                          <td className="py-3">
                            <p className="font-medium">{p.user_name}</p>
                            <p className="text-xs text-muted-foreground">{p.user_email}</p>
                          </td>
                          <td className="py-3 font-medium">${p.amount} {p.currency}</td>
                          <td className="py-3 text-xs uppercase">{p.payment_method.replace('_', ' ')}</td>
                          <td className="py-3 capitalize">{p.subscription_tier}</td>
                          <td className="py-3">
                            <div className="flex items-center gap-1">
                              <span className="text-xs font-mono truncate max-w-[120px]">{p.transaction_hash}</span>
                              <Button 
                                variant="ghost" 
                                size="icon" 
                                className="h-6 w-6"
                                onClick={() => {
                                  navigator.clipboard.writeText(p.transaction_hash);
                                  toast({ title: 'Copied!' });
                                }}
                              >
                                <Copy className="w-3 h-3" />
                              </Button>
                            </div>
                          </td>
                          <td className="py-3 text-center">
                            <span className={`text-xs px-2 py-1 rounded-full ${
                              p.status === 'pending' ? 'bg-yellow-500/10 text-yellow-500' :
                              p.status === 'confirmed' ? 'bg-green/10 text-green' :
                              'bg-red/10 text-red'
                            }`}>
                              {p.status}
                            </span>
                          </td>
                          <td className="py-3 text-center">
                            {p.status === 'pending' && (
                              <div className="flex items-center justify-center gap-1">
                                <Button 
                                  variant="ghost" 
                                  size="icon" 
                                  className="h-7 w-7 text-green hover:text-green"
                                  onClick={() => handlePaymentAction(p.id, 'confirmed')}
                                >
                                  <CheckCircle className="w-4 h-4" />
                                </Button>
                                <Button 
                                  variant="ghost" 
                                  size="icon" 
                                  className="h-7 w-7 text-red hover:text-red"
                                  onClick={() => handlePaymentAction(p.id, 'rejected')}
                                >
                                  <XCircle className="w-4 h-4" />
                                </Button>
                              </div>
                            )}
                          </td>
                        </motion.tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </TabsContent>

          {/* Settings Tab */}
          <TabsContent value="settings">
            <div className="glass-card p-4 md:p-6 rounded-2xl max-w-2xl">
              <h3 className="font-semibold flex items-center gap-2 mb-6">
                <Settings className="w-4 h-4 text-primary" /> Payment Settings
              </h3>
              
              <div className="space-y-6">
                <div>
                  <label className="text-sm font-medium mb-2 block">USDT (BEP-20) Address</label>
                  <Input 
                    value={editingBep20}
                    onChange={e => setEditingBep20(e.target.value)}
                    placeholder="Enter BEP-20 wallet address"
                    className="bg-secondary/50"
                  />
                  <p className="text-xs text-muted-foreground mt-1">Binance Smart Chain network</p>
                </div>
                
                <div>
                  <label className="text-sm font-medium mb-2 block">USDT (TRC-20) Address</label>
                  <Input 
                    value={editingTrc20}
                    onChange={e => setEditingTrc20(e.target.value)}
                    placeholder="Enter TRC-20 wallet address"
                    className="bg-secondary/50"
                  />
                  <p className="text-xs text-muted-foreground mt-1">Tron network</p>
                </div>
                
                <div className="pt-4 border-t border-border/50">
                  <Button 
                    onClick={handleSavePaymentSettings}
                    disabled={isSaving}
                    className="bg-primary text-primary-foreground"
                  >
                    {isSaving ? <RefreshCw className="w-4 h-4 mr-2 animate-spin" /> : null}
                    Save Settings
                  </Button>
                </div>
                
                <div className="p-4 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                  <div className="flex items-start gap-2">
                    <AlertCircle className="w-4 h-4 text-yellow-500 mt-0.5" />
                    <div className="text-sm">
                      <p className="font-medium text-yellow-500">Stripe Integration</p>
                      <p className="text-muted-foreground">Credit card payments via Stripe coming soon.</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};

export default Admin;
