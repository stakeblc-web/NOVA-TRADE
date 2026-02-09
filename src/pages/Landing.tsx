import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import { Bot, Shield, BarChart3, Cpu, ArrowRight, TrendingUp, Users, Zap } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { GlassCard } from '@/components/GlassCard';
import { PriceTicker } from '@/components/PriceTicker';
import { useAnimatedCounter } from '@/hooks/useAnimatedCounter';

const features = [
  { icon: Bot, title: 'Auto Trading', desc: 'AI-powered algorithms execute trades 24/5 with zero emotion and maximum precision.' },
  { icon: Shield, title: 'Risk Management', desc: 'Dynamic stop-loss, take-profit, and drawdown controls protect your capital automatically.' },
  { icon: Cpu, title: 'MT5 Integration', desc: 'Seamless connection to MetaTrader 5 terminals for institutional-grade execution.' },
  { icon: BarChart3, title: 'Real-Time Analytics', desc: 'Live dashboards with P&L tracking, session analysis, and performance metrics.' },
];

const StatCounter = ({ end, suffix, label }: { end: number; suffix: string; label: string }) => {
  const { count, ref } = useAnimatedCounter(end);
  return (
    <div ref={ref} className="text-center">
      <div className="text-4xl md:text-5xl font-bold gold-gradient-text">{count.toLocaleString()}{suffix}</div>
      <div className="text-muted-foreground mt-2">{label}</div>
    </div>
  );
};

const Landing = () => (
  <div className="min-h-screen bg-background">
    {/* Nav */}
    <nav className="fixed top-0 w-full z-50 bg-background/80 backdrop-blur-xl border-b border-border/50">
      <div className="container flex items-center justify-between h-16">
        <Link to="/" className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
            <TrendingUp className="w-5 h-5 text-primary-foreground" />
          </div>
          <span className="text-xl font-bold gold-gradient-text">XAU Bot</span>
        </Link>
        <div className="flex items-center gap-3">
          <Button variant="ghost" asChild><Link to="/signin">Sign In</Link></Button>
          <Button asChild className="bg-primary text-primary-foreground hover:bg-primary/90">
            <Link to="/signup">Get Started <ArrowRight className="w-4 h-4 ml-1" /></Link>
          </Button>
        </div>
      </div>
    </nav>

    {/* Ticker */}
    <div className="pt-16">
      <PriceTicker />
    </div>

    {/* Hero */}
    <section className="container py-24 md:py-32 text-center relative">
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,_hsl(var(--gold)/0.08)_0%,_transparent_70%)]" />
      <motion.div initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8 }} className="relative">
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-secondary/50 border border-border/50 text-sm mb-6">
          <Zap className="w-4 h-4 text-primary" />
          <span className="text-muted-foreground">AI-Powered Gold Trading</span>
        </div>
        <h1 className="text-5xl md:text-7xl font-bold mb-6 leading-tight">
          Automate Your<br />
          <span className="gold-gradient-text">XAU/USD Trading</span>
        </h1>
        <p className="text-lg md:text-xl text-muted-foreground max-w-2xl mx-auto mb-8">
          Professional-grade auto-trading bot that connects directly to your MT5 terminal.
          Set your risk, press start, and let the algorithm work for you.
        </p>
        <div className="flex gap-4 justify-center">
          <Button size="lg" asChild className="bg-primary text-primary-foreground hover:bg-primary/90 pulse-gold text-lg px-8">
            <Link to="/signup">Start Trading <ArrowRight className="w-5 h-5 ml-2" /></Link>
          </Button>
          <Button size="lg" variant="outline" asChild className="border-border/50 text-lg px-8">
            <Link to="/signin">View Demo</Link>
          </Button>
        </div>
      </motion.div>
    </section>

    {/* Features */}
    <section className="container py-20">
      <motion.h2 initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} className="text-3xl md:text-4xl font-bold text-center mb-4">
        Built for <span className="gold-gradient-text">Serious Traders</span>
      </motion.h2>
      <p className="text-muted-foreground text-center mb-12 max-w-xl mx-auto">Everything you need to trade gold automatically with institutional precision.</p>
      <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
        {features.map((f, i) => (
          <GlassCard key={f.title} gold delay={i * 0.1}>
            <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center mb-4">
              <f.icon className="w-6 h-6 text-primary" />
            </div>
            <h3 className="text-lg font-semibold mb-2">{f.title}</h3>
            <p className="text-muted-foreground text-sm">{f.desc}</p>
          </GlassCard>
        ))}
      </div>
    </section>

    {/* Stats */}
    <section className="container py-20">
      <div className="glass-card-gold p-12 rounded-2xl">
        <div className="grid md:grid-cols-3 gap-8">
          <StatCounter end={94} suffix="%" label="Win Rate" />
          <StatCounter end={12847} suffix="+" label="Trades Executed" />
          <StatCounter end={2340} suffix="+" label="Active Users" />
        </div>
      </div>
    </section>

    {/* CTA */}
    <section className="container py-20 text-center">
      <motion.div initial={{ opacity: 0, scale: 0.95 }} whileInView={{ opacity: 1, scale: 1 }} viewport={{ once: true }}>
        <h2 className="text-3xl md:text-4xl font-bold mb-4">Ready to <span className="gold-gradient-text">Automate</span>?</h2>
        <p className="text-muted-foreground mb-8 max-w-md mx-auto">Join thousands of traders using XAU Bot to trade gold on autopilot.</p>
        <Button size="lg" asChild className="bg-primary text-primary-foreground hover:bg-primary/90 pulse-gold text-lg px-10">
          <Link to="/signup">Create Free Account <ArrowRight className="w-5 h-5 ml-2" /></Link>
        </Button>
      </motion.div>
    </section>

    {/* Footer */}
    <footer className="border-t border-border/50 py-8">
      <div className="container flex items-center justify-between text-sm text-muted-foreground">
        <span className="gold-gradient-text font-semibold">XAU Bot</span>
        <span>© 2026 XAU Bot. All rights reserved.</span>
      </div>
    </footer>
  </div>
);

export default Landing;
