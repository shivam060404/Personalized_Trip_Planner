import os
import json
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, asdict
from enum import Enum
import uuid

logger = logging.getLogger(__name__)

class BookingStatus(Enum):
    """Booking status enumeration"""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    FAILED = "failed"
    EXPIRED = "expired"
    REFUNDED = "refunded"
    MODIFIED = "modified"

class BookingType(Enum):
    """Booking type enumeration"""
    FLIGHT = "flight"
    HOTEL = "hotel"
    ACTIVITY = "activity"
    TRANSPORT = "transport"
    PACKAGE = "package"

class PaymentStatus(Enum):
    """Payment status enumeration"""
    PENDING = "pending"
    AUTHORIZED = "authorized"
    CAPTURED = "captured"
    FAILED = "failed"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"

@dataclass
class BookingItem:
    """Individual booking item data structure"""
    id: str
    type: BookingType
    provider: str
    provider_reference: str
    name: str
    description: str
    start_date: datetime
    end_date: datetime
    location: str
    price: float
    currency: str
    quantity: int = 1
    metadata: Dict[str, Any] = None
    cancellation_policy: Dict[str, Any] = None
    modification_policy: Dict[str, Any] = None

@dataclass
class BookingPassenger:
    """Booking passenger/guest data structure"""
    id: str
    first_name: str
    last_name: str
    email: str
    phone: str
    date_of_birth: Optional[datetime] = None
    passport_number: Optional[str] = None
    passport_expiry: Optional[datetime] = None
    nationality: Optional[str] = None
    special_requests: List[str] = None
    metadata: Dict[str, Any] = None

@dataclass
class BookingPayment:
    """Booking payment data structure"""
    id: str
    amount: float
    currency: str
    status: PaymentStatus
    payment_method: str
    payment_reference: str
    processed_at: Optional[datetime] = None
    refund_amount: float = 0.0
    fees: Dict[str, float] = None
    metadata: Dict[str, Any] = None

@dataclass
class Booking:
    """Main booking data structure"""
    id: str
    user_id: str
    status: BookingStatus
    type: BookingType
    items: List[BookingItem]
    passengers: List[BookingPassenger]
    payment: Optional[BookingPayment]
    total_amount: float
    currency: str
    booking_reference: str
    created_at: datetime
    updated_at: datetime
    confirmed_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    special_requests: List[str] = None
    contact_info: Dict[str, str] = None
    metadata: Dict[str, Any] = None

@dataclass
class BookingRequest:
    """Booking request data structure"""
    user_id: str
    items: List[BookingItem]
    passengers: List[BookingPassenger]
    payment_method: str
    contact_info: Dict[str, str]
    special_requests: List[str] = None
    metadata: Dict[str, Any] = None

@dataclass
class BookingModification:
    """Booking modification data structure"""
    id: str
    booking_id: str
    type: str  # "cancel", "modify", "add", "remove"
    items: List[BookingItem] = None
    passengers: List[BookingPassenger] = None
    reason: str = ""
    cost_impact: float = 0.0
    requested_at: datetime = None
    processed_at: Optional[datetime] = None
    status: str = "pending"
    metadata: Dict[str, Any] = None

@dataclass
class BookingCancellation:
    """Booking cancellation data structure"""
    id: str
    booking_id: str
    reason: str
    refund_amount: float
    cancellation_fees: Dict[str, float]
    requested_at: datetime
    processed_at: Optional[datetime] = None
    refund_processed_at: Optional[datetime] = None
    status: str = "pending"
    metadata: Dict[str, Any] = None

class BookingService:
    """General booking service for managing reservations across providers"""
    
    def __init__(self):
        self.mock_mode = True  # Set to False when integrating with real booking APIs
        self.bookings_db = {}  # In-memory storage for demo (use real DB in production)
        self.booking_references = set()
        
        # Provider configurations
        self.providers = {
            "amadeus": {
                "name": "Amadeus",
                "types": [BookingType.FLIGHT, BookingType.HOTEL],
                "api_key": os.getenv("AMADEUS_API_KEY"),
                "api_secret": os.getenv("AMADEUS_API_SECRET")
            },
            "getyourguide": {
                "name": "GetYourGuide",
                "types": [BookingType.ACTIVITY],
                "api_key": os.getenv("GETYOURGUIDE_API_KEY")
            },
            "local_transport": {
                "name": "Local Transport",
                "types": [BookingType.TRANSPORT],
                "api_key": None
            }
        }
        
        logger.info(f"BookingService initialized in {'mock' if self.mock_mode else 'live'} mode")
    
    async def create_booking(self, request: BookingRequest) -> Booking:
        """Create a new booking"""
        try:
            # Generate booking ID and reference
            booking_id = str(uuid.uuid4())
            booking_reference = self._generate_booking_reference()
            
            # Calculate total amount
            total_amount = sum(item.price * item.quantity for item in request.items)
            currency = request.items[0].currency if request.items else "USD"
            
            # Determine booking type
            booking_type = self._determine_booking_type(request.items)
            
            # Create booking object
            booking = Booking(
                id=booking_id,
                user_id=request.user_id,
                status=BookingStatus.PENDING,
                type=booking_type,
                items=request.items,
                passengers=request.passengers,
                payment=None,  # Will be set when payment is processed
                total_amount=total_amount,
                currency=currency,
                booking_reference=booking_reference,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                expires_at=datetime.now() + timedelta(hours=24),  # 24-hour hold
                special_requests=request.special_requests or [],
                contact_info=request.contact_info,
                metadata=request.metadata or {}
            )
            
            # Validate booking items
            validation_result = await self._validate_booking_items(request.items)
            if not validation_result["valid"]:
                raise ValueError(f"Booking validation failed: {validation_result['errors']}")
            
            # Store booking
            self.bookings_db[booking_id] = booking
            
            logger.info(f"Created booking {booking_reference} for user {request.user_id}")
            return booking
            
        except Exception as e:
            logger.error(f"Failed to create booking for user {request.user_id}: {str(e)}")
            raise
    
    async def confirm_booking(self, booking_id: str, payment: BookingPayment) -> Booking:
        """Confirm a booking with payment"""
        try:
            booking = self.bookings_db.get(booking_id)
            if not booking:
                raise ValueError(f"Booking {booking_id} not found")
            
            if booking.status != BookingStatus.PENDING:
                raise ValueError(f"Booking {booking_id} is not in pending status")
            
            if booking.expires_at and datetime.now() > booking.expires_at:
                booking.status = BookingStatus.EXPIRED
                booking.updated_at = datetime.now()
                raise ValueError(f"Booking {booking_id} has expired")
            
            # Process booking with providers
            confirmation_results = await self._process_provider_bookings(booking)
            
            # Update booking status
            booking.payment = payment
            booking.status = BookingStatus.CONFIRMED
            booking.confirmed_at = datetime.now()
            booking.updated_at = datetime.now()
            booking.expires_at = None
            
            # Update items with provider confirmations
            for i, item in enumerate(booking.items):
                if i < len(confirmation_results):
                    item.provider_reference = confirmation_results[i].get("reference", "")
                    if "metadata" not in item.metadata:
                        item.metadata = {}
                    item.metadata.update(confirmation_results[i].get("metadata", {}))
            
            logger.info(f"Confirmed booking {booking.booking_reference}")
            return booking
            
        except Exception as e:
            logger.error(f"Failed to confirm booking {booking_id}: {str(e)}")
            # Update booking status to failed
            if booking_id in self.bookings_db:
                self.bookings_db[booking_id].status = BookingStatus.FAILED
                self.bookings_db[booking_id].updated_at = datetime.now()
            raise
    
    async def cancel_booking(self, booking_id: str, reason: str = "") -> BookingCancellation:
        """Cancel a booking"""
        try:
            booking = self.bookings_db.get(booking_id)
            if not booking:
                raise ValueError(f"Booking {booking_id} not found")
            
            if booking.status not in [BookingStatus.PENDING, BookingStatus.CONFIRMED]:
                raise ValueError(f"Booking {booking_id} cannot be cancelled (status: {booking.status.value})")
            
            # Calculate refund amount and fees
            refund_calculation = await self._calculate_refund(booking)
            
            # Create cancellation record
            cancellation = BookingCancellation(
                id=str(uuid.uuid4()),
                booking_id=booking_id,
                reason=reason,
                refund_amount=refund_calculation["refund_amount"],
                cancellation_fees=refund_calculation["fees"],
                requested_at=datetime.now(),
                status="processing"
            )
            
            # Process cancellation with providers
            if booking.status == BookingStatus.CONFIRMED:
                await self._process_provider_cancellations(booking)
            
            # Update booking status
            booking.status = BookingStatus.CANCELLED
            booking.cancelled_at = datetime.now()
            booking.updated_at = datetime.now()
            
            # Process refund if applicable
            if refund_calculation["refund_amount"] > 0:
                await self._process_refund(booking, refund_calculation["refund_amount"])
                cancellation.refund_processed_at = datetime.now()
            
            cancellation.processed_at = datetime.now()
            cancellation.status = "completed"
            
            logger.info(f"Cancelled booking {booking.booking_reference}")
            return cancellation
            
        except Exception as e:
            logger.error(f"Failed to cancel booking {booking_id}: {str(e)}")
            raise
    
    async def modify_booking(self, booking_id: str, modification: BookingModification) -> Booking:
        """Modify a booking"""
        try:
            booking = self.bookings_db.get(booking_id)
            if not booking:
                raise ValueError(f"Booking {booking_id} not found")
            
            if booking.status != BookingStatus.CONFIRMED:
                raise ValueError(f"Booking {booking_id} cannot be modified (status: {booking.status.value})")
            
            # Process modification with providers
            modification_results = await self._process_provider_modifications(booking, modification)
            
            # Apply modifications
            if modification.type == "modify":
                # Update existing items
                if modification.items:
                    booking.items = modification.items
            elif modification.type == "add":
                # Add new items
                if modification.items:
                    booking.items.extend(modification.items)
            elif modification.type == "remove":
                # Remove items
                if modification.items:
                    item_ids_to_remove = {item.id for item in modification.items}
                    booking.items = [item for item in booking.items if item.id not in item_ids_to_remove]
            
            # Update passengers if provided
            if modification.passengers:
                booking.passengers = modification.passengers
            
            # Recalculate total amount
            booking.total_amount = sum(item.price * item.quantity for item in booking.items)
            
            # Update booking metadata
            booking.status = BookingStatus.MODIFIED
            booking.updated_at = datetime.now()
            
            # Record modification
            modification.processed_at = datetime.now()
            modification.status = "completed"
            
            logger.info(f"Modified booking {booking.booking_reference}")
            return booking
            
        except Exception as e:
            logger.error(f"Failed to modify booking {booking_id}: {str(e)}")
            raise
    
    async def get_booking(self, booking_id: str) -> Optional[Booking]:
        """Get booking by ID"""
        return self.bookings_db.get(booking_id)
    
    async def get_booking_by_reference(self, booking_reference: str) -> Optional[Booking]:
        """Get booking by reference"""
        for booking in self.bookings_db.values():
            if booking.booking_reference == booking_reference:
                return booking
        return None
    
    async def get_user_bookings(self, user_id: str, status: BookingStatus = None) -> List[Booking]:
        """Get all bookings for a user"""
        bookings = []
        for booking in self.bookings_db.values():
            if booking.user_id == user_id:
                if status is None or booking.status == status:
                    bookings.append(booking)
        
        # Sort by creation date (newest first)
        bookings.sort(key=lambda x: x.created_at, reverse=True)
        return bookings
    
    async def check_availability(self, items: List[BookingItem]) -> Dict[str, Any]:
        """Check availability for booking items"""
        try:
            availability_results = []
            
            for item in items:
                # In mock mode, simulate availability check
                if self.mock_mode:
                    available = hash(item.id) % 10 != 0  # 90% availability rate
                    result = {
                        "item_id": item.id,
                        "available": available,
                        "quantity_available": item.quantity if available else 0,
                        "price_current": item.price,
                        "price_change": 0.0,
                        "last_checked": datetime.now().isoformat()
                    }
                else:
                    # Real availability check would go here
                    result = await self._check_provider_availability(item)
                
                availability_results.append(result)
            
            overall_available = all(result["available"] for result in availability_results)
            
            return {
                "available": overall_available,
                "items": availability_results,
                "checked_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to check availability: {str(e)}")
            return {
                "available": False,
                "error": str(e),
                "checked_at": datetime.now().isoformat()
            }
    
    async def get_booking_status(self, booking_id: str) -> Dict[str, Any]:
        """Get detailed booking status"""
        try:
            booking = self.bookings_db.get(booking_id)
            if not booking:
                return {"error": "Booking not found"}
            
            # Check status with providers for confirmed bookings
            provider_statuses = []
            if booking.status == BookingStatus.CONFIRMED:
                for item in booking.items:
                    provider_status = await self._check_provider_booking_status(item)
                    provider_statuses.append(provider_status)
            
            return {
                "booking_id": booking.id,
                "booking_reference": booking.booking_reference,
                "status": booking.status.value,
                "created_at": booking.created_at.isoformat(),
                "updated_at": booking.updated_at.isoformat(),
                "confirmed_at": booking.confirmed_at.isoformat() if booking.confirmed_at else None,
                "expires_at": booking.expires_at.isoformat() if booking.expires_at else None,
                "total_amount": booking.total_amount,
                "currency": booking.currency,
                "items_count": len(booking.items),
                "passengers_count": len(booking.passengers),
                "provider_statuses": provider_statuses
            }
            
        except Exception as e:
            logger.error(f"Failed to get booking status for {booking_id}: {str(e)}")
            return {"error": str(e)}
    
    # Internal helper methods
    def _generate_booking_reference(self) -> str:
        """Generate unique booking reference"""
        import random
        import string
        
        while True:
            # Generate 6-character alphanumeric reference
            reference = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            if reference not in self.booking_references:
                self.booking_references.add(reference)
                return reference
    
    def _determine_booking_type(self, items: List[BookingItem]) -> BookingType:
        """Determine overall booking type from items"""
        if len(items) == 1:
            return items[0].type
        
        # Multiple items = package
        return BookingType.PACKAGE
    
    async def _validate_booking_items(self, items: List[BookingItem]) -> Dict[str, Any]:
        """Validate booking items"""
        errors = []
        
        for item in items:
            # Check required fields
            if not item.name:
                errors.append(f"Item {item.id}: Name is required")
            if item.price <= 0:
                errors.append(f"Item {item.id}: Price must be positive")
            if item.quantity <= 0:
                errors.append(f"Item {item.id}: Quantity must be positive")
            if item.start_date >= item.end_date:
                errors.append(f"Item {item.id}: Start date must be before end date")
            
            # Check provider support
            provider_supports_type = False
            for provider_id, provider_config in self.providers.items():
                if item.type in provider_config["types"]:
                    provider_supports_type = True
                    break
            
            if not provider_supports_type:
                errors.append(f"Item {item.id}: No provider supports type {item.type.value}")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
    
    async def _process_provider_bookings(self, booking: Booking) -> List[Dict[str, Any]]:
        """Process booking with providers"""
        results = []
        
        for item in booking.items:
            if self.mock_mode:
                # Mock provider booking
                result = {
                    "success": True,
                    "reference": f"MOCK_{item.provider.upper()}_{uuid.uuid4().hex[:8]}",
                    "metadata": {
                        "confirmation_code": f"CONF{uuid.uuid4().hex[:6].upper()}",
                        "provider_booking_id": str(uuid.uuid4())
                    }
                }
            else:
                # Real provider booking would go here
                result = await self._book_with_provider(item, booking)
            
            results.append(result)
        
        return results
    
    async def _process_provider_cancellations(self, booking: Booking) -> List[Dict[str, Any]]:
        """Process cancellation with providers"""
        results = []
        
        for item in booking.items:
            if self.mock_mode:
                # Mock provider cancellation
                result = {
                    "success": True,
                    "cancellation_reference": f"CANCEL_{uuid.uuid4().hex[:8]}",
                    "refund_amount": item.price * 0.8,  # 80% refund
                    "cancellation_fee": item.price * 0.2
                }
            else:
                # Real provider cancellation would go here
                result = await self._cancel_with_provider(item)
            
            results.append(result)
        
        return results
    
    async def _process_provider_modifications(self, booking: Booking, modification: BookingModification) -> List[Dict[str, Any]]:
        """Process modification with providers"""
        results = []
        
        # Mock modification processing
        if self.mock_mode:
            result = {
                "success": True,
                "modification_reference": f"MOD_{uuid.uuid4().hex[:8]}",
                "additional_cost": modification.cost_impact
            }
            results.append(result)
        
        return results
    
    async def _calculate_refund(self, booking: Booking) -> Dict[str, Any]:
        """Calculate refund amount and fees"""
        total_refund = 0.0
        total_fees = {}
        
        for item in booking.items:
            # Apply cancellation policy
            if item.cancellation_policy:
                policy = item.cancellation_policy
                days_until_start = (item.start_date - datetime.now()).days
                
                if days_until_start >= policy.get("free_cancellation_days", 7):
                    refund_percentage = 1.0
                    fee = 0.0
                elif days_until_start >= policy.get("partial_refund_days", 3):
                    refund_percentage = policy.get("partial_refund_percentage", 0.5)
                    fee = item.price * (1 - refund_percentage)
                else:
                    refund_percentage = 0.0
                    fee = item.price
            else:
                # Default policy: 80% refund, 20% fee
                refund_percentage = 0.8
                fee = item.price * 0.2
            
            item_refund = item.price * item.quantity * refund_percentage
            total_refund += item_refund
            
            if item.provider not in total_fees:
                total_fees[item.provider] = 0.0
            total_fees[item.provider] += fee
        
        return {
            "refund_amount": total_refund,
            "fees": total_fees
        }
    
    async def _process_refund(self, booking: Booking, refund_amount: float) -> bool:
        """Process refund payment"""
        try:
            # In a real implementation, this would integrate with payment processor
            logger.info(f"Processing refund of {refund_amount} {booking.currency} for booking {booking.booking_reference}")
            
            # Update payment record
            if booking.payment:
                booking.payment.refund_amount = refund_amount
                booking.payment.status = PaymentStatus.REFUNDED if refund_amount >= booking.total_amount else PaymentStatus.PARTIALLY_REFUNDED
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to process refund for booking {booking.id}: {str(e)}")
            return False
    
    async def _check_provider_availability(self, item: BookingItem) -> Dict[str, Any]:
        """Check availability with provider"""
        # Mock implementation
        return {
            "item_id": item.id,
            "available": True,
            "quantity_available": item.quantity,
            "price_current": item.price,
            "price_change": 0.0,
            "last_checked": datetime.now().isoformat()
        }
    
    async def _check_provider_booking_status(self, item: BookingItem) -> Dict[str, Any]:
        """Check booking status with provider"""
        # Mock implementation
        return {
            "item_id": item.id,
            "provider": item.provider,
            "status": "confirmed",
            "provider_reference": item.provider_reference,
            "last_checked": datetime.now().isoformat()
        }
    
    async def _book_with_provider(self, item: BookingItem, booking: Booking) -> Dict[str, Any]:
        """Book with specific provider"""
        # Mock implementation
        return {
            "success": True,
            "reference": f"{item.provider.upper()}_{uuid.uuid4().hex[:8]}",
            "metadata": {
                "confirmation_code": f"CONF{uuid.uuid4().hex[:6].upper()}"
            }
        }
    
    async def _cancel_with_provider(self, item: BookingItem) -> Dict[str, Any]:
        """Cancel with specific provider"""
        # Mock implementation
        return {
            "success": True,
            "cancellation_reference": f"CANCEL_{uuid.uuid4().hex[:8]}",
            "refund_amount": item.price * 0.8
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Check service health"""
        return {
            "status": "healthy",
            "mode": "mock" if self.mock_mode else "live",
            "bookings_count": len(self.bookings_db),
            "providers_configured": len([p for p in self.providers.values() if p.get("api_key")]),
            "message": "Booking service operational"
        }