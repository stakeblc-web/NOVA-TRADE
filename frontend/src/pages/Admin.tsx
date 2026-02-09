import { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { TrendingUp, Users, Bot, BarChart3, DollarSign, LogOut, Shield, Activity, ToggleLeft, ToggleRight } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { GlassCard } from '@/components/GlassCard';
import { useAuth } from '@/contexts/AuthContext';
import { useAnimatedCounter } from '@/hooks/useAnimatedCounter';

const mockUsers = [
  { id: 1, name: 'John Smith', email: 'john@example.com', balance: 15420, botActive: true, status: 'active' },
  { id: 2, name: 'Sarah Connor', email: 'sarah@example.com', balance: 8750, botActive: true, status: 'active' },
  { id: 3, name: 'Mike Johnson', email: 'mike@example.com', balance: 23100, botActive: false, status: 'active' },
  { id: 4, name: 'Emily Brown', email: 'emily@example.com', balance: 5600, botActive: true, status: 'suspended' },
  { id: 5, name: 'Alex Turner', email: 'alex@example.com', balance: 41200, botActive: true, status: 'active' },
  { id: 6, name: 'Lisa Park', email: 'lisa@example.com', balance: 12800, botActive: false, status: 'active' },
];

const mockLogs = [
  { time: '2 min ago', user: 'John Smith', action: 'Started auto-trade bot' },
  { time: '5 min ago', user: 'Sarah Connor', action: 'Modified risk settings (2% → 3%)' },
  { time: '12 min ago', user: 'Alex Turner', action: 'Closed position XAU/USD +$142.50' },
  { time: '18 min ago', user: 'Mike Johnson', action: 'Connected MT5 terminal' },
  { time: '25 min ago', user: 'Emily Brown', action: 'Account suspended by admin' },
  { time: '31 min ago', user: 'Lisa Park', action: 'Signed up for platform' },
];

const StatCard = ({ icon: Icon, label, end, suffix = '', color }: { icon: any; label: string; end: number; suffix?: string; color: string }) => {
  const { count, ref } = useAnimatedCounter(end);
  return (
    <GlassCard gold className="p-5">
      <div ref={ref} className="flex items-center gap-3">
        <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${color}`}>
          <Icon className="w-5 h-5" />
        </div>
        <div>
          <p className="text-xs text-muted-foreground">{label}</p>
          <p className="text-xl font-bold">{count.toLocaleString()}{suffix}</p>
        </div>
      </div>
    </GlassCard>
  );
};

const Admin = () => {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [users, setUsers] = useState(mockUsers);

  useEffect(() => {
    if (!user || user.role !== 'admin') navigate('/signin');
  }, [user]);

  const toggleBot = (id: number) => setUsers(prev => prev.map(u => u.id === id ? { ...u, botActive: !u.botActive } : u));
  const toggleStatus = (id: number) => setUsers(prev => prev.map(u => u.id === id ? { ...u, status: u.status === 'active' ? 'suspended' : 'active' } : u));

  if (!user) return null;

  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-50 bg-background/80 backdrop-blur-xl border-b border-border/50">
        <div className="flex items-center justify-between px-6 h-14">
          <Link to="/" className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
              <TrendingUp className="w-5 h-5 text-primary-foreground" />
            </div>
            <span className="font-bold gold-gradient-text">XAU Bot</span>
            <span className="text-xs px-2 py-0.5 rounded-full bg-primary/20 text-primary font-medium">Admin</span>
          </Link>
          <Button variant="ghost" size="icon" onClick={() => { signOut(); navigate('/'); }}>
            <LogOut className="w-4 h-4" />
          </Button>
        </div>
      </header>

      <div className="p-4 md:p-6 space-y-6 max-w-[1400px] mx-auto">
        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard icon={Users} label="Total Users" end={2340} color="bg-primary/10 text-primary" />
          <StatCard icon={Bot} label="Active Bots" end={1856} color="bg-green/10 text-green" />
          <StatCard icon={BarChart3} label="Total Trades" end={12847} color="bg-primary/10 text-primary" />
          <StatCard icon={DollarSign} label="Revenue" end={48500} suffix="$" color="bg-green/10 text-green" />
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          {/* User table */}
          <div className="lg:col-span-2 glass-card p-4 md:p-6 rounded-2xl">
            <h3 className="font-semibold mb-4 flex items-center gap-2"><Users className="w-4 h-4 text-primary" /> User Management</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead><tr className="border-b border-border/50 text-muted-foreground text-xs">
                  <th className="text-left py-2 font-medium">User</th>
                  <th className="text-right py-2 font-medium">Balance</th>
                  <th className="text-center py-2 font-medium">Bot</th>
                  <th className="text-center py-2 font-medium">Status</th>
                  <th className="text-center py-2 font-medium">Actions</th>
                </tr></thead>
                <tbody>
                  {users.map((u, i) => (
                    <motion.tr key={u.id} initial={{ opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }} className="border-b border-border/30">
                      <td className="py-3">
                        <p className="font-medium">{u.name}</p>
                        <p className="text-xs text-muted-foreground">{u.email}</p>
                      </td>
                      <td className="py-3 text-right font-medium">${u.balance.toLocaleString()}</td>
                      <td className="py-3 text-center">
                        <span className={`inline-flex items-center gap-1 text-xs px-2 py-1 rounded-full ${u.botActive ? 'bg-green/10 text-green' : 'bg-secondary text-muted-foreground'}`}>
                          {u.botActive ? 'Running' : 'Stopped'}
                        </span>
                      </td>
                      <td className="py-3 text-center">
                        <span className={`text-xs px-2 py-1 rounded-full ${u.status === 'active' ? 'bg-green/10 text-green' : 'bg-red/10 text-red'}`}>
                          {u.status}
                        </span>
                      </td>
                      <td className="py-3 text-center">
                        <div className="flex items-center justify-center gap-1">
                          <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => toggleBot(u.id)} title="Toggle bot">
                            {u.botActive ? <ToggleRight className="w-4 h-4 text-green" /> : <ToggleLeft className="w-4 h-4 text-muted-foreground" />}
                          </Button>
                          <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => toggleStatus(u.id)} title="Toggle status">
                            <Shield className={`w-4 h-4 ${u.status === 'active' ? 'text-green' : 'text-red'}`} />
                          </Button>
                        </div>
                      </td>
                    </motion.tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Activity Logs */}
          <div className="glass-card p-4 md:p-6 rounded-2xl">
            <h3 className="font-semibold mb-4 flex items-center gap-2"><Activity className="w-4 h-4 text-primary" /> Activity Logs</h3>
            <div className="space-y-3">
              {mockLogs.map((log, i) => (
                <motion.div key={i} initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.08 }} className="flex gap-3 text-sm">
                  <div className="w-2 h-2 rounded-full bg-primary mt-1.5 flex-shrink-0" />
                  <div>
                    <p><span className="font-medium">{log.user}</span> <span className="text-muted-foreground">{log.action}</span></p>
                    <p className="text-xs text-muted-foreground">{log.time}</p>
                  </div>
                </motion.div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Admin;
