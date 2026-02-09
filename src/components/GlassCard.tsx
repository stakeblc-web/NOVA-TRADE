import { motion } from 'framer-motion';
import { ReactNode } from 'react';

interface GlassCardProps {
  children: ReactNode;
  className?: string;
  gold?: boolean;
  delay?: number;
}

export const GlassCard = ({ children, className = '', gold = false, delay = 0 }: GlassCardProps) => (
  <motion.div
    initial={{ opacity: 0, y: 20 }}
    whileInView={{ opacity: 1, y: 0 }}
    viewport={{ once: true }}
    transition={{ duration: 0.5, delay }}
    whileHover={{ y: -4, transition: { duration: 0.2 } }}
    className={`${gold ? 'glass-card-gold' : 'glass-card'} p-6 ${className}`}
  >
    {children}
  </motion.div>
);
