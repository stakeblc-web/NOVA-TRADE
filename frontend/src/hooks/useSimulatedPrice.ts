import { useState, useEffect, useRef } from 'react';

export interface PricePoint {
  time: string;
  price: number;
  open: number;
  high: number;
  low: number;
  close: number;
}

export const useSimulatedPrice = () => {
  const basePrice = useRef(2345.67);
  const [currentPrice, setCurrentPrice] = useState(basePrice.current);
  const [priceHistory, setPriceHistory] = useState<PricePoint[]>([]);
  const [change, setChange] = useState(0);
  const [changePercent, setChangePercent] = useState(0);

  useEffect(() => {
    // Initialize history
    const initial: PricePoint[] = [];
    let p = basePrice.current - 20 + Math.random() * 40;
    for (let i = 60; i >= 0; i--) {
      const t = new Date(Date.now() - i * 60000);
      const volatility = (Math.random() - 0.48) * 3;
      p = Math.max(2300, Math.min(2400, p + volatility));
      const o = p - Math.random() * 2;
      const h = Math.max(p, o) + Math.random() * 3;
      const l = Math.min(p, o) - Math.random() * 3;
      initial.push({
        time: t.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
        price: +p.toFixed(2),
        open: +o.toFixed(2),
        high: +h.toFixed(2),
        low: +l.toFixed(2),
        close: +p.toFixed(2),
      });
    }
    setPriceHistory(initial);
    setCurrentPrice(initial[initial.length - 1].price);

    const interval = setInterval(() => {
      setPriceHistory(prev => {
        const last = prev[prev.length - 1];
        const volatility = (Math.random() - 0.48) * 2.5;
        const newPrice = Math.max(2300, Math.min(2400, last.price + volatility));
        const t = new Date();
        const o = last.close;
        const h = Math.max(newPrice, o) + Math.random() * 2;
        const l = Math.min(newPrice, o) - Math.random() * 2;
        const point: PricePoint = {
          time: t.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
          price: +newPrice.toFixed(2),
          open: +o.toFixed(2),
          high: +h.toFixed(2),
          low: +l.toFixed(2),
          close: +newPrice.toFixed(2),
        };
        setCurrentPrice(point.price);
        const diff = point.price - basePrice.current;
        setChange(+diff.toFixed(2));
        setChangePercent(+((diff / basePrice.current) * 100).toFixed(2));
        return [...prev.slice(-59), point];
      });
    }, 2000);

    return () => clearInterval(interval);
  }, []);

  return { currentPrice, priceHistory, change, changePercent };
};
