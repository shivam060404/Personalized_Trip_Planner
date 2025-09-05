from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from decimal import Decimal
from loguru import logger

from utils.config import get_settings

@dataclass
class PriceBreakdown:
    """Detailed price breakdown for a service"""
    base_price: Decimal
    taxes: Decimal
    fees: Decimal
    discounts: Decimal
    total: Decimal
    currency: str

@dataclass
class PricingService:
    """Service for pricing calculations and analysis"""
    
    def __init__(self):
        self.settings = get_settings()
        self.currency_rates = {}  # Would be populated from external API
    
    async def calculate_flight_pricing(self, flight_data: Dict[str, Any]) -> PriceBreakdown:
        """Calculate detailed pricing for flights"""
        try:
            base_price = Decimal(str(flight_data.get('base_price', 0)))
            
            # Calculate taxes (typically 10-20% for international flights)
            tax_rate = Decimal('0.15') if flight_data.get('international', False) else Decimal('0.08')
            taxes = base_price * tax_rate
            
            # Calculate fees
            booking_fee = Decimal('25.00')
            security_fee = Decimal('5.60')
            facility_fee = Decimal('4.50')
            fees = booking_fee + security_fee + facility_fee
            
            # Apply discounts
            discounts = self._calculate_flight_discounts(flight_data, base_price)
            
            total = base_price + taxes + fees - discounts
            currency = flight_data.get('currency', 'USD')
            
            return PriceBreakdown(
                base_price=base_price,
                taxes=taxes,
                fees=fees,
                discounts=discounts,
                total=total,
                currency=currency
            )
        except Exception as e:
            logger.error(f"Failed to calculate flight pricing: {e}")
            return PriceBreakdown(
                base_price=Decimal('0'),
                taxes=Decimal('0'),
                fees=Decimal('0'),
                discounts=Decimal('0'),
                total=Decimal('0'),
                currency='USD'
            )
    
    async def calculate_hotel_pricing(self, hotel_data: Dict[str, Any]) -> PriceBreakdown:
        """Calculate detailed pricing for hotels"""
        try:
            base_price = Decimal(str(hotel_data.get('base_price', 0)))
            nights = hotel_data.get('nights', 1)
            
            # Calculate taxes (varies by location)
            tax_rate = Decimal(str(hotel_data.get('tax_rate', 0.12)))
            taxes = base_price * nights * tax_rate
            
            # Calculate fees
            resort_fee = Decimal(str(hotel_data.get('resort_fee', 0)))
            booking_fee = base_price * nights * Decimal('0.02')  # 2% booking fee
            fees = resort_fee + booking_fee
            
            # Apply discounts
            discounts = self._calculate_hotel_discounts(hotel_data, base_price, nights)
            
            total = (base_price * nights) + taxes + fees - discounts
            currency = hotel_data.get('currency', 'USD')
            
            return PriceBreakdown(
                base_price=base_price * nights,
                taxes=taxes,
                fees=fees,
                discounts=discounts,
                total=total,
                currency=currency
            )
        except Exception as e:
            logger.error(f"Failed to calculate hotel pricing: {e}")
            return PriceBreakdown(
                base_price=Decimal('0'),
                taxes=Decimal('0'),
                fees=Decimal('0'),
                discounts=Decimal('0'),
                total=Decimal('0'),
                currency='USD'
            )
    
    async def calculate_activity_pricing(self, activity_data: Dict[str, Any]) -> PriceBreakdown:
        """Calculate detailed pricing for activities"""
        try:
            base_price = Decimal(str(activity_data.get('base_price', 0)))
            participants = activity_data.get('participants', 1)
            
            # Calculate taxes
            tax_rate = Decimal('0.08')  # Standard sales tax
            taxes = base_price * participants * tax_rate
            
            # Calculate fees
            booking_fee = Decimal('3.00') * participants
            processing_fee = base_price * participants * Decimal('0.03')
            fees = booking_fee + processing_fee
            
            # Apply discounts
            discounts = self._calculate_activity_discounts(activity_data, base_price, participants)
            
            total = (base_price * participants) + taxes + fees - discounts
            currency = activity_data.get('currency', 'USD')
            
            return PriceBreakdown(
                base_price=base_price * participants,
                taxes=taxes,
                fees=fees,
                discounts=discounts,
                total=total,
                currency=currency
            )
        except Exception as e:
            logger.error(f"Failed to calculate activity pricing: {e}")
            return PriceBreakdown(
                base_price=Decimal('0'),
                taxes=Decimal('0'),
                fees=Decimal('0'),
                discounts=Decimal('0'),
                total=Decimal('0'),
                currency='USD'
            )
    
    def _calculate_flight_discounts(self, flight_data: Dict[str, Any], base_price: Decimal) -> Decimal:
        """Calculate flight-specific discounts"""
        discounts = Decimal('0')
        
        # Early booking discount
        booking_date = flight_data.get('booking_date')
        departure_date = flight_data.get('departure_date')
        if booking_date and departure_date:
            days_ahead = (departure_date - booking_date).days
            if days_ahead >= 60:
                discounts += base_price * Decimal('0.10')  # 10% early booking
            elif days_ahead >= 30:
                discounts += base_price * Decimal('0.05')  # 5% early booking
        
        # Round trip discount
        if flight_data.get('round_trip', False):
            discounts += base_price * Decimal('0.05')  # 5% round trip discount
        
        # Loyalty program discount
        if flight_data.get('loyalty_member', False):
            tier = flight_data.get('loyalty_tier', 'bronze')
            if tier == 'gold':
                discounts += base_price * Decimal('0.15')
            elif tier == 'silver':
                discounts += base_price * Decimal('0.10')
            else:
                discounts += base_price * Decimal('0.05')
        
        return discounts
    
    def _calculate_hotel_discounts(self, hotel_data: Dict[str, Any], base_price: Decimal, nights: int) -> Decimal:
        """Calculate hotel-specific discounts"""
        discounts = Decimal('0')
        total_base = base_price * nights
        
        # Extended stay discount
        if nights >= 7:
            discounts += total_base * Decimal('0.15')  # 15% for week+ stays
        elif nights >= 3:
            discounts += total_base * Decimal('0.08')  # 8% for 3+ nights
        
        # Advance booking discount
        booking_date = hotel_data.get('booking_date')
        checkin_date = hotel_data.get('checkin_date')
        if booking_date and checkin_date:
            days_ahead = (checkin_date - booking_date).days
            if days_ahead >= 30:
                discounts += total_base * Decimal('0.10')  # 10% advance booking
        
        # Loyalty program discount
        if hotel_data.get('loyalty_member', False):
            discounts += total_base * Decimal('0.12')  # 12% loyalty discount
        
        return discounts
    
    def _calculate_activity_discounts(self, activity_data: Dict[str, Any], base_price: Decimal, participants: int) -> Decimal:
        """Calculate activity-specific discounts"""
        discounts = Decimal('0')
        total_base = base_price * participants
        
        # Group discount
        if participants >= 6:
            discounts += total_base * Decimal('0.15')  # 15% for 6+ people
        elif participants >= 4:
            discounts += total_base * Decimal('0.10')  # 10% for 4+ people
        
        # Child discount
        children = activity_data.get('children', 0)
        if children > 0:
            child_discount = base_price * children * Decimal('0.25')  # 25% child discount
            discounts += child_discount
        
        # Off-season discount
        if activity_data.get('off_season', False):
            discounts += total_base * Decimal('0.20')  # 20% off-season discount
        
        return discounts
    
    async def get_price_trends(self, service_type: str, route_or_location: str, date_range: Tuple[datetime, datetime]) -> Dict[str, Any]:
        """Get price trends for a service over a date range"""
        try:
            # This would typically fetch from historical pricing data
            # For now, return mock trend data
            start_date, end_date = date_range
            
            trends = {
                "service_type": service_type,
                "route_or_location": route_or_location,
                "date_range": {
                    "start": start_date.isoformat(),
                    "end": end_date.isoformat()
                },
                "trend_direction": "stable",  # "increasing", "decreasing", "stable"
                "average_price": 450.00,
                "lowest_price": 380.00,
                "highest_price": 520.00,
                "price_volatility": "medium",  # "low", "medium", "high"
                "best_booking_window": "45-60 days in advance",
                "seasonal_factors": {
                    "peak_season": "June-August",
                    "off_season": "January-March",
                    "price_difference": "30-40%"
                }
            }
            
            return trends
        except Exception as e:
            logger.error(f"Failed to get price trends: {e}")
            return {"error": str(e)}
    
    async def convert_currency(self, amount: Decimal, from_currency: str, to_currency: str) -> Dict[str, Any]:
        """Convert amount from one currency to another"""
        try:
            # This would typically use a real currency conversion API
            # For now, return mock conversion
            if from_currency == to_currency:
                return {
                    "original_amount": float(amount),
                    "converted_amount": float(amount),
                    "from_currency": from_currency,
                    "to_currency": to_currency,
                    "exchange_rate": 1.0,
                    "conversion_date": datetime.now().isoformat()
                }
            
            # Mock exchange rates
            mock_rates = {
                ("USD", "EUR"): 0.85,
                ("USD", "GBP"): 0.73,
                ("USD", "JPY"): 110.0,
                ("EUR", "USD"): 1.18,
                ("GBP", "USD"): 1.37,
                ("JPY", "USD"): 0.009
            }
            
            rate = mock_rates.get((from_currency, to_currency), 1.0)
            converted_amount = amount * Decimal(str(rate))
            
            return {
                "original_amount": float(amount),
                "converted_amount": float(converted_amount),
                "from_currency": from_currency,
                "to_currency": to_currency,
                "exchange_rate": rate,
                "conversion_date": datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"Failed to convert currency: {e}")
            return {"error": str(e)}