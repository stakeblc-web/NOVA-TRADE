

# XAU-USD Auto Trading Bot — SaaS Prototype

A visually stunning, dark-themed trading bot prototype with simulated MT5 data, animated UI, and professional dashboard experience.

---

## 1. Landing Page
- Hero section with animated gold price ticker and bold headline about the bot's auto-trading capabilities
- Feature highlight cards with glassmorphism effects (Auto Trading, Risk Management, MT5 Integration, Real-Time Analytics)
- Benefits section with animated counters (success rate, trades executed, users)
- Call-to-action buttons leading to signup
- Smooth scroll animations throughout

## 2. Authentication Pages
- **Sign Up** page with email/password form, sleek dark card design with gold accents
- **Sign In** page matching the same style
- Form validation with error feedback
- Simulated auth flow storing user state in memory/localStorage

## 3. MT5 Terminal Connection Page
- After signup, user is prompted to connect their MT5 terminal
- Animated connection form (server, login ID, password fields)
- Simulated connection progress animation with status indicators
- Success state with animated checkmark before redirecting to dashboard

## 4. Trading Dashboard
- **Live Price Chart Area**: Simulated XAU/USD price chart using Recharts with real-time-looking animated data updates
- **Assets Panel**: Display simulated MT5 account balance, equity, margin, free margin in animated cards
- **Trading Session Panel**: Current session info — open positions, P&L, lot sizes
- **Risk Management Panel**: Risk percentage selector, stop loss/take profit settings, max drawdown indicator
- **"Start Auto Trade" Button**: Prominent animated button that toggles bot on/off with status indicator and trade log
- Sidebar navigation with animated icons

## 5. Admin Dashboard
- User management table (list of simulated users with status, account balance, bot status)
- Ability to enable/disable users and view individual user dashboards
- Activity logs panel showing recent user actions
- Platform statistics overview cards (total users, active bots, total trades, revenue)
- Admin sidebar navigation

## 6. Design & Animation
- Dark theme with gold (#FFD700) and green (#00C853) accent colors throughout
- Animated card entrances (fade-in, scale-in) on page load
- Hover effects on all interactive elements
- Pulsing glow effects on the auto-trade button
- Smooth page transitions between routes
- Number counting animations for statistics
- Gradient borders and glassmorphism card styles

## 7. Navigation & Routing
- `/` — Landing page
- `/signin` & `/signup` — Auth pages
- `/connect-terminal` — MT5 connection step
- `/dashboard` — User trading dashboard
- `/admin` — Admin dashboard with user management

