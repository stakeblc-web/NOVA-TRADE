from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import aiohttp
import asyncio
from bs4 import BeautifulSoup
import logging
import re
from models.news import NewsEvent, NewsImpact, NewsFilter

logger = logging.getLogger(__name__)

class NewsScraperService:
    def __init__(self):
        self.forex_factory_url = "https://www.forexfactory.com/calendar"
        self.cached_events: List[NewsEvent] = []
        self.last_fetch: Optional[datetime] = None
        self.cache_duration = timedelta(minutes=15)
    
    async def fetch_forex_factory_news(self) -> List[NewsEvent]:
        """Fetch news from Forex Factory calendar"""
        try:
            # Check cache
            if self.last_fetch and datetime.utcnow() - self.last_fetch < self.cache_duration:
                return self.cached_events
            
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(self.forex_factory_url, headers=headers, timeout=30) as response:
                    if response.status != 200:
                        logger.warning(f"Forex Factory returned status {response.status}")
                        return self._get_fallback_events()
                    
                    html = await response.text()
                    events = self._parse_forex_factory(html)
                    
                    self.cached_events = events
                    self.last_fetch = datetime.utcnow()
                    
                    return events
                    
        except Exception as e:
            logger.error(f"Error fetching Forex Factory news: {e}")
            return self._get_fallback_events()
    
    def _parse_forex_factory(self, html: str) -> List[NewsEvent]:
        """Parse Forex Factory HTML to extract news events"""
        events = []
        try:
            soup = BeautifulSoup(html, 'html.parser')
            calendar_table = soup.find('table', {'class': 'calendar__table'})
            
            if not calendar_table:
                return self._get_fallback_events()
            
            rows = calendar_table.find_all('tr', {'class': 'calendar__row'})
            current_date = datetime.utcnow().date()
            
            for row in rows:
                try:
                    # Get currency
                    currency_cell = row.find('td', {'class': 'calendar__currency'})
                    if not currency_cell:
                        continue
                    currency = currency_cell.get_text(strip=True)
                    
                    # Only care about USD and XAU related
                    if currency not in ['USD', 'XAU', 'EUR', 'GBP']:
                        continue
                    
                    # Get impact
                    impact_cell = row.find('td', {'class': 'calendar__impact'})
                    impact_span = impact_cell.find('span') if impact_cell else None
                    impact_class = impact_span.get('class', []) if impact_span else []
                    
                    if 'high' in str(impact_class):
                        impact = NewsImpact.HIGH
                    elif 'medium' in str(impact_class):
                        impact = NewsImpact.MEDIUM
                    else:
                        impact = NewsImpact.LOW
                    
                    # Get event title
                    event_cell = row.find('td', {'class': 'calendar__event'})
                    title = event_cell.get_text(strip=True) if event_cell else "Unknown Event"
                    
                    # Get time
                    time_cell = row.find('td', {'class': 'calendar__time'})
                    time_str = time_cell.get_text(strip=True) if time_cell else ""
                    
                    # Parse time
                    event_time = self._parse_time(time_str, current_date)
                    
                    events.append(NewsEvent(
                        title=title,
                        currency=currency,
                        impact=impact,
                        event_time=event_time
                    ))
                    
                except Exception as e:
                    continue
            
        except Exception as e:
            logger.error(f"Error parsing Forex Factory: {e}")
        
        return events if events else self._get_fallback_events()
    
    def _parse_time(self, time_str: str, current_date) -> datetime:
        """Parse time string from Forex Factory"""
        try:
            # Handle various formats: "8:30am", "10:00am", "All Day", etc.
            if not time_str or time_str.lower() in ['all day', 'tentative']:
                return datetime.combine(current_date, datetime.min.time())
            
            time_match = re.match(r'(\d{1,2}):(\d{2})(am|pm)', time_str.lower())
            if time_match:
                hour = int(time_match.group(1))
                minute = int(time_match.group(2))
                period = time_match.group(3)
                
                if period == 'pm' and hour != 12:
                    hour += 12
                elif period == 'am' and hour == 12:
                    hour = 0
                
                return datetime.combine(current_date, datetime.min.time().replace(hour=hour, minute=minute))
        except:
            pass
        
        return datetime.combine(current_date, datetime.min.time())
    
    def _get_fallback_events(self) -> List[NewsEvent]:
        """Return fallback scheduled events when scraping fails"""
        today = datetime.utcnow().date()
        
        # Common high-impact USD events (typical weekly schedule)
        fallback_events = [
            NewsEvent(
                title="Non-Farm Payrolls",
                currency="USD",
                impact=NewsImpact.HIGH,
                event_time=datetime.combine(today, datetime.min.time().replace(hour=13, minute=30)),
                source="fallback"
            ),
            NewsEvent(
                title="FOMC Statement",
                currency="USD",
                impact=NewsImpact.HIGH,
                event_time=datetime.combine(today, datetime.min.time().replace(hour=19, minute=0)),
                source="fallback"
            ),
            NewsEvent(
                title="CPI Data",
                currency="USD",
                impact=NewsImpact.HIGH,
                event_time=datetime.combine(today, datetime.min.time().replace(hour=13, minute=30)),
                source="fallback"
            ),
        ]
        
        return fallback_events
    
    def check_news_filter(self, events: List[NewsEvent], 
                         high_buffer_minutes: int = 15,
                         medium_buffer_minutes: int = 5) -> NewsFilter:
        """Check if trading should be paused due to upcoming news"""
        now = datetime.utcnow()
        upcoming_events = []
        should_skip = False
        reason = None
        min_minutes = None
        
        for event in events:
            # Calculate time difference
            time_diff = (event.event_time - now).total_seconds() / 60
            
            # Check high impact news
            if event.impact == NewsImpact.HIGH:
                if -high_buffer_minutes <= time_diff <= high_buffer_minutes:
                    should_skip = True
                    reason = f"High impact news: {event.title} ({event.currency})"
                    if min_minutes is None or abs(time_diff) < abs(min_minutes):
                        min_minutes = time_diff
                    upcoming_events.append(event)
            
            # Check medium impact news
            elif event.impact == NewsImpact.MEDIUM:
                if -medium_buffer_minutes <= time_diff <= medium_buffer_minutes:
                    should_skip = True
                    reason = f"Medium impact news: {event.title} ({event.currency})"
                    if min_minutes is None or abs(time_diff) < abs(min_minutes):
                        min_minutes = time_diff
                    upcoming_events.append(event)
            
            # Track upcoming events within next hour
            if 0 < time_diff <= 60:
                if event not in upcoming_events:
                    upcoming_events.append(event)
        
        return NewsFilter(
            should_skip_trading=should_skip,
            reason=reason,
            upcoming_events=upcoming_events,
            minutes_until_next_event=int(min_minutes) if min_minutes else None
        )
