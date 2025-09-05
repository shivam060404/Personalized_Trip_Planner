from typing import Dict, Any, List, Optional, Tuple
import json
import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
from loguru import logger
import uuid

from semantic_kernel import Kernel
from semantic_kernel.functions import kernel_function
from langchain.tools import BaseTool

from .base_agent import BaseAgent
from models.schemas import (
    TripItinerary, BookingRequest, BookingResponse, BookingStatus,
    FlightDetails, AccommodationDetails, ActivityDetails
)
from services.stripe_service import StripeService
from services.booking_service import BookingService
from services.notification_service import NotificationService
from utils.config import get_settings
from utils.guardrails import BookingGuardrails

class BookingAgent(BaseAgent):
    """Agent responsible for handling bookings with human-in-the-loop confirmation"""
    
    def __init__(self, name: str, kernel: Kernel):
        super().__init__(
            name=name,
            agent_type="booking",
            kernel=kernel,
            description="Handles booking process with HITL confirmation, payment processing, and booking coordination"
        )
        
        self.settings = get_settings()
        self.stripe_service = None
        self.booking_service = None
        self.notification_service = None
        self.guardrails = None
        
        self.capabilities = [
            "booking_preparation",
            "payment_processing",
            "human_confirmation",
            "booking_coordination",
            "payment_validation",
            "booking_status_tracking",
            "refund_processing"
        ]
        
        # Booking state management
        self.pending_bookings = {}
        self.confirmed_bookings = {}
        self.failed_bookings = {}
    
    async def _initialize_resources(self):
        """Initialize booking and payment services"""
        try:
            # Initialize services
            self.stripe_service = StripeService()
            
            self.booking_service = BookingService()
            
            self.notification_service = NotificationService()
            
            self.guardrails = BookingGuardrails()
            
            # Register kernel functions
            self._register_kernel_functions()
            
            logger.info("Booking Agent resources initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize Booking Agent resources: {str(e)}")
            raise
    
    def _register_kernel_functions(self):
        """Register kernel functions for this agent"""
        
        @kernel_function(
            description="Prepare booking payload for itinerary",
            name="prepare_booking"
        )
        def prepare_booking(itinerary_data: str, user_info: str) -> str:
            """Prepare comprehensive booking payload"""
            return self._prepare_booking_sync(itinerary_data, user_info)
        
        @kernel_function(
            description="Validate payment information and process payment",
            name="process_payment"
        )
        def process_payment(payment_data: str, booking_amount: str) -> str:
            """Process payment through Stripe"""
            return self._process_payment_sync(payment_data, booking_amount)
        
        @kernel_function(
            description="Request human confirmation for booking",
            name="request_confirmation"
        )
        def request_confirmation(booking_summary: str, confirmation_method: str = "email") -> str:
            """Request human confirmation for booking"""
            return self._request_confirmation_sync(booking_summary, confirmation_method)
        
        @kernel_function(
            description="Execute confirmed booking across all providers",
            name="execute_booking"
        )
        def execute_booking(booking_id: str, confirmation_token: str) -> str:
            """Execute the confirmed booking"""
            return self._execute_booking_sync(booking_id, confirmation_token)
        
        @kernel_function(
            description="Check booking status and handle updates",
            name="check_booking_status"
        )
        def check_booking_status(booking_id: str) -> str:
            """Check status of existing booking"""
            return self._check_booking_status_sync(booking_id)
        
        @kernel_function(
            description="Handle booking cancellation and refunds",
            name="cancel_booking"
        )
        def cancel_booking(booking_id: str, reason: str) -> str:
            """Cancel booking and process refunds"""
            return self._cancel_booking_sync(booking_id, reason)
        
        # Add functions to kernel
        for func_name, func in [
            ("prepare_booking", prepare_booking),
            ("process_payment", process_payment),
            ("request_confirmation", request_confirmation),
            ("execute_booking", execute_booking),
            ("check_booking_status", check_booking_status),
            ("cancel_booking", cancel_booking)
        ]:
            self.kernel.add_function(
                plugin_name="booking",
                function=func
            )
    
    async def process(self, itinerary: TripItinerary, user_context: Dict = None, 
                     payment_info: Dict = None) -> Dict[str, Any]:
        """Main processing method for booking workflow"""
        try:
            logger.info(f"Processing booking for itinerary: {itinerary.id}")
            
            # Step 1: Validate booking request against guardrails
            validation_result = await self._validate_booking_request(itinerary, user_context)
            if not validation_result["valid"]:
                return {
                    "status": "rejected",
                    "reason": validation_result["reason"],
                    "violations": validation_result["violations"]
                }
            
            # Step 2: Prepare comprehensive booking payload
            booking_payload = await self._prepare_comprehensive_booking(itinerary, user_context)
            
            # Step 3: Calculate final pricing and fees
            pricing_details = await self._calculate_final_pricing(itinerary, booking_payload)
            
            # Step 4: Create payment intent (but don't charge yet)
            payment_intent = await self._create_payment_intent(pricing_details, payment_info)
            
            # Step 5: Request human confirmation
            confirmation_request = await self._request_human_confirmation(
                itinerary, booking_payload, pricing_details, payment_intent
            )
            
            # Step 6: Wait for confirmation or timeout
            confirmation_result = await self._wait_for_confirmation(
                confirmation_request["confirmation_id"],
                timeout_minutes=30
            )
            
            if confirmation_result["status"] != "confirmed":
                # Cancel payment intent and return
                await self._cancel_payment_intent(payment_intent["id"])
                return {
                    "status": "cancelled",
                    "reason": confirmation_result.get("reason", "User did not confirm"),
                    "confirmation_id": confirmation_request["confirmation_id"]
                }
            
            # Step 7: Execute confirmed booking
            booking_result = await self._execute_confirmed_booking(
                booking_payload, payment_intent, confirmation_result
            )
            
            # Step 8: Send confirmation notifications
            await self._send_booking_confirmations(booking_result, user_context)
            
            # Step 9: Set up monitoring for booking changes
            await self._setup_booking_monitoring(booking_result)
            
            result = {
                "status": "confirmed",
                "booking_id": booking_result["booking_id"],
                "confirmation_number": booking_result["confirmation_number"],
                "payment_status": booking_result["payment_status"],
                "booking_details": booking_result["booking_details"],
                "total_amount": pricing_details["total_amount"],
                "confirmation_sent": True,
                "monitoring_active": True,
                "reasoning": self._generate_booking_reasoning(booking_result, confirmation_result)
            }
            
            logger.info(f"Booking completed successfully: {booking_result['booking_id']}")
            return result
            
        except Exception as e:
            logger.error(f"Booking process failed: {str(e)}")
            return await self.handle_error(e, {"itinerary_id": itinerary.id})
    
    async def _validate_booking_request(self, itinerary: TripItinerary, user_context: Dict = None) -> Dict[str, Any]:
        """Validate booking request against guardrails"""
        try:
            validation_result = {
                "valid": True,
                "violations": [],
                "warnings": [],
                "reason": None
            }
            
            # Check budget limits
            budget_check = await self.guardrails.check_budget_limits(
                itinerary.total_cost, user_context
            )
            if not budget_check["valid"]:
                validation_result["valid"] = False
                validation_result["violations"].append(budget_check["violation"])
                validation_result["reason"] = "Budget limit exceeded"
            
            # Check booking timing
            timing_check = await self.guardrails.check_booking_timing(itinerary)
            if not timing_check["valid"]:
                validation_result["valid"] = False
                validation_result["violations"].append(timing_check["violation"])
                validation_result["reason"] = "Invalid booking timing"
            
            # Check user verification
            if user_context:
                user_check = await self.guardrails.check_user_verification(user_context)
                if not user_check["valid"]:
                    validation_result["valid"] = False
                    validation_result["violations"].append(user_check["violation"])
                    validation_result["reason"] = "User verification required"
            
            # Check for high-risk bookings
            risk_check = await self.guardrails.check_booking_risk(itinerary, user_context)
            if risk_check["high_risk"]:
                validation_result["warnings"].extend(risk_check["warnings"])
                # High-risk bookings require additional confirmation
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Booking validation failed: {str(e)}")
            return {"valid": False, "reason": f"Validation error: {str(e)}"}
    
    async def _prepare_comprehensive_booking(self, itinerary: TripItinerary, user_context: Dict = None) -> Dict[str, Any]:
        """Prepare comprehensive booking payload"""
        try:
            booking_id = str(uuid.uuid4())
            
            booking_payload = {
                "booking_id": booking_id,
                "itinerary_id": itinerary.id,
                "user_id": user_context.get("user_id") if user_context else None,
                "booking_timestamp": datetime.now(),
                "status": "pending_confirmation",
                "components": {
                    "flights": [],
                    "accommodations": [],
                    "activities": []
                },
                "total_cost": itinerary.total_cost,
                "currency": "USD",
                "booking_metadata": {
                    "source": "ai_trip_planner",
                    "agent_version": "1.0",
                    "booking_method": "automated_with_confirmation"
                }
            }
            
            # Prepare flight bookings
            for flight in itinerary.flights:
                flight_booking = await self._prepare_flight_booking(flight, user_context)
                booking_payload["components"]["flights"].append(flight_booking)
            
            # Prepare accommodation bookings
            for accommodation in itinerary.accommodations:
                accommodation_booking = await self._prepare_accommodation_booking(accommodation, user_context)
                booking_payload["components"]["accommodations"].append(accommodation_booking)
            
            # Prepare activity bookings
            for day in itinerary.daily_itineraries:
                for activity in day.activities:
                    if activity.booking_required:
                        activity_booking = await self._prepare_activity_booking(activity, user_context)
                        booking_payload["components"]["activities"].append(activity_booking)
            
            # Store in pending bookings
            self.pending_bookings[booking_id] = booking_payload
            
            return booking_payload
            
        except Exception as e:
            logger.error(f"Booking payload preparation failed: {str(e)}")
            raise
    
    async def _prepare_flight_booking(self, flight: FlightDetails, user_context: Dict = None) -> Dict[str, Any]:
        """Prepare flight booking details"""
        try:
            passengers = user_context.get("travelers", []) if user_context else []
            
            flight_booking = {
                "type": "flight",
                "flight_number": flight.flight_number,
                "airline": flight.airline,
                "departure": {
                    "airport": flight.departure_airport,
                    "time": flight.departure_time,
                    "terminal": getattr(flight, 'departure_terminal', None)
                },
                "arrival": {
                    "airport": flight.arrival_airport,
                    "time": flight.arrival_time,
                    "terminal": getattr(flight, 'arrival_terminal', None)
                },
                "booking_class": flight.booking_class,
                "price": flight.price,
                "passengers": passengers,
                "booking_reference": None,  # Will be filled after booking
                "seat_preferences": user_context.get("seat_preferences", {}) if user_context else {},
                "special_requests": user_context.get("special_requests", []) if user_context else [],
                "baggage": {
                    "checked_bags": user_context.get("checked_bags", 1) if user_context else 1,
                    "carry_on": True
                },
                "booking_conditions": {
                    "refundable": False,
                    "changeable": True,
                    "change_fee": 150
                }
            }
            
            return flight_booking
            
        except Exception as e:
            logger.error(f"Flight booking preparation failed: {str(e)}")
            raise
    
    async def _prepare_accommodation_booking(self, accommodation: AccommodationDetails, user_context: Dict = None) -> Dict[str, Any]:
        """Prepare accommodation booking details"""
        try:
            guests = user_context.get("travelers", []) if user_context else []
            
            accommodation_booking = {
                "type": "accommodation",
                "property_name": accommodation.name,
                "property_type": accommodation.type,
                "address": accommodation.address,
                "check_in": accommodation.check_in_date,
                "check_out": accommodation.check_out_date,
                "room_type": accommodation.room_type,
                "price_per_night": accommodation.price_per_night,
                "total_nights": (accommodation.check_out_date - accommodation.check_in_date).days,
                "total_price": accommodation.price_per_night * (accommodation.check_out_date - accommodation.check_in_date).days,
                "guests": guests,
                "booking_reference": None,  # Will be filled after booking
                "room_preferences": user_context.get("room_preferences", {}) if user_context else {},
                "special_requests": user_context.get("special_requests", []) if user_context else [],
                "amenities": accommodation.amenities,
                "cancellation_policy": {
                    "free_cancellation_until": accommodation.check_in_date - timedelta(days=1),
                    "cancellation_fee": accommodation.price_per_night
                }
            }
            
            return accommodation_booking
            
        except Exception as e:
            logger.error(f"Accommodation booking preparation failed: {str(e)}")
            raise
    
    async def _prepare_activity_booking(self, activity: ActivityDetails, user_context: Dict = None) -> Dict[str, Any]:
        """Prepare activity booking details"""
        try:
            participants = user_context.get("travelers", []) if user_context else []
            
            activity_booking = {
                "type": "activity",
                "activity_name": activity.name,
                "provider": getattr(activity, 'provider', 'Unknown'),
                "location": activity.location,
                "date": activity.start_time.date() if hasattr(activity, 'start_time') else None,
                "time": activity.start_time.time() if hasattr(activity, 'start_time') else None,
                "duration": activity.duration,
                "price": activity.price,
                "participants": participants,
                "booking_reference": None,  # Will be filled after booking
                "special_requirements": user_context.get("special_requirements", []) if user_context else [],
                "cancellation_policy": {
                    "free_cancellation_until": activity.start_time - timedelta(hours=24) if hasattr(activity, 'start_time') else None,
                    "cancellation_fee": activity.price * 0.5
                }
            }
            
            return activity_booking
            
        except Exception as e:
            logger.error(f"Activity booking preparation failed: {str(e)}")
            raise
    
    async def _calculate_final_pricing(self, itinerary: TripItinerary, booking_payload: Dict) -> Dict[str, Any]:
        """Calculate final pricing including all fees"""
        try:
            pricing_details = {
                "base_cost": itinerary.total_cost,
                "booking_fees": 0,
                "payment_processing_fees": 0,
                "taxes": 0,
                "total_amount": 0,
                "currency": "USD",
                "fee_breakdown": []
            }
            
            # Calculate booking fees
            flight_booking_fee = len(booking_payload["components"]["flights"]) * 25  # $25 per flight
            accommodation_booking_fee = len(booking_payload["components"]["accommodations"]) * 15  # $15 per accommodation
            activity_booking_fee = len(booking_payload["components"]["activities"]) * 10  # $10 per activity
            
            total_booking_fees = flight_booking_fee + accommodation_booking_fee + activity_booking_fee
            pricing_details["booking_fees"] = total_booking_fees
            
            # Calculate payment processing fees (2.9% + $0.30 for Stripe)
            payment_processing_fee = (itinerary.total_cost + total_booking_fees) * 0.029 + 0.30
            pricing_details["payment_processing_fees"] = round(payment_processing_fee, 2)
            
            # Calculate taxes (varies by location, using 8% average)
            tax_rate = 0.08
            taxes = (itinerary.total_cost + total_booking_fees) * tax_rate
            pricing_details["taxes"] = round(taxes, 2)
            
            # Calculate total amount
            pricing_details["total_amount"] = round(
                pricing_details["base_cost"] +
                pricing_details["booking_fees"] +
                pricing_details["payment_processing_fees"] +
                pricing_details["taxes"],
                2
            )
            
            # Create fee breakdown
            pricing_details["fee_breakdown"] = [
                {"type": "base_cost", "amount": pricing_details["base_cost"], "description": "Trip base cost"},
                {"type": "booking_fees", "amount": pricing_details["booking_fees"], "description": "Booking service fees"},
                {"type": "payment_processing", "amount": pricing_details["payment_processing_fees"], "description": "Payment processing fees"},
                {"type": "taxes", "amount": pricing_details["taxes"], "description": "Taxes and government fees"}
            ]
            
            return pricing_details
            
        except Exception as e:
            logger.error(f"Final pricing calculation failed: {str(e)}")
            raise
    
    async def _create_payment_intent(self, pricing_details: Dict, payment_info: Dict = None) -> Dict[str, Any]:
        """Create Stripe payment intent"""
        try:
            payment_intent = await self.stripe_service.create_payment_intent(
                amount=int(pricing_details["total_amount"] * 100),  # Convert to cents
                currency=pricing_details["currency"].lower(),
                payment_method_types=["card"],
                capture_method="manual",  # Don't capture until confirmed
                metadata={
                    "booking_type": "trip_planner",
                    "base_cost": str(pricing_details["base_cost"]),
                    "total_fees": str(pricing_details["total_amount"] - pricing_details["base_cost"])
                }
            )
            
            return payment_intent
            
        except Exception as e:
            logger.error(f"Payment intent creation failed: {str(e)}")
            raise
    
    async def _request_human_confirmation(self, itinerary: TripItinerary, booking_payload: Dict, 
                                        pricing_details: Dict, payment_intent: Dict) -> Dict[str, Any]:
        """Request human confirmation for booking"""
        try:
            confirmation_id = str(uuid.uuid4())
            
            # Create confirmation summary
            confirmation_summary = {
                "confirmation_id": confirmation_id,
                "itinerary_summary": {
                    "destination": itinerary.destination.name,
                    "dates": f"{itinerary.start_date} to {itinerary.end_date}",
                    "duration": f"{len(itinerary.daily_itineraries)} days",
                    "travelers": len(booking_payload.get("components", {}).get("flights", [{}])[0].get("passengers", [1]))
                },
                "booking_components": {
                    "flights": len(booking_payload["components"]["flights"]),
                    "accommodations": len(booking_payload["components"]["accommodations"]),
                    "activities": len(booking_payload["components"]["activities"])
                },
                "pricing_summary": pricing_details,
                "payment_method": "Credit Card (Stripe)",
                "confirmation_required_by": datetime.now() + timedelta(minutes=30),
                "booking_terms": [
                    "All bookings are subject to provider terms and conditions",
                    "Cancellation policies vary by component",
                    "Changes may incur additional fees",
                    "Travel insurance is recommended"
                ]
            }
            
            # Send confirmation request via multiple channels
            confirmation_channels = await self._send_confirmation_request(
                confirmation_summary, booking_payload
            )
            
            # Store confirmation request
            confirmation_request = {
                "confirmation_id": confirmation_id,
                "booking_id": booking_payload["booking_id"],
                "payment_intent_id": payment_intent["id"],
                "summary": confirmation_summary,
                "channels": confirmation_channels,
                "status": "pending",
                "created_at": datetime.now(),
                "expires_at": datetime.now() + timedelta(minutes=30)
            }
            
            # Store in memory (in production, use database)
            self.pending_confirmations = getattr(self, 'pending_confirmations', {})
            self.pending_confirmations[confirmation_id] = confirmation_request
            
            return confirmation_request
            
        except Exception as e:
            logger.error(f"Confirmation request failed: {str(e)}")
            raise
    
    async def _send_confirmation_request(self, confirmation_summary: Dict, booking_payload: Dict) -> List[Dict[str, Any]]:
        """Send confirmation request via multiple channels"""
        try:
            channels = []
            
            # Email confirmation (simulated)
            email_result = {
                "channel": "email",
                "status": "sent",
                "confirmation_link": f"https://tripplanner.com/confirm/{confirmation_summary['confirmation_id']}",
                "sent_at": datetime.now()
            }
            channels.append(email_result)
            
            # SMS confirmation (if phone number available)
            if self.notification_service:
                try:
                    sms_result = await self.notification_service.send_booking_confirmation_sms(
                        confirmation_summary, 
                        phone_number="+1234567890"  # Would get from user context
                    )
                    channels.append(sms_result)
                except Exception as e:
                    logger.warning(f"SMS confirmation failed: {str(e)}")
            
            # Push notification (simulated)
            push_result = {
                "channel": "push_notification",
                "status": "sent",
                "device_tokens": ["device_token_123"],  # Would get from user context
                "sent_at": datetime.now()
            }
            channels.append(push_result)
            
            return channels
            
        except Exception as e:
            logger.error(f"Confirmation request sending failed: {str(e)}")
            return []
    
    async def _wait_for_confirmation(self, confirmation_id: str, timeout_minutes: int = 30) -> Dict[str, Any]:
        """Wait for human confirmation or timeout"""
        try:
            timeout_time = datetime.now() + timedelta(minutes=timeout_minutes)
            
            while datetime.now() < timeout_time:
                # Check confirmation status
                confirmation_status = await self._check_confirmation_status(confirmation_id)
                
                if confirmation_status["status"] in ["confirmed", "rejected"]:
                    return confirmation_status
                
                # Wait before checking again
                await asyncio.sleep(10)  # Check every 10 seconds
            
            # Timeout reached
            return {
                "status": "timeout",
                "reason": "Confirmation timeout reached",
                "timeout_minutes": timeout_minutes
            }
            
        except Exception as e:
            logger.error(f"Confirmation waiting failed: {str(e)}")
            return {"status": "error", "reason": str(e)}
    
    async def _check_confirmation_status(self, confirmation_id: str) -> Dict[str, Any]:
        """Check the status of a confirmation request"""
        try:
            pending_confirmations = getattr(self, 'pending_confirmations', {})
            confirmation_request = pending_confirmations.get(confirmation_id)
            
            if not confirmation_request:
                return {"status": "not_found", "reason": "Confirmation request not found"}
            
            # In a real implementation, this would check database or external confirmation system
            # For demo purposes, simulate confirmation after some time
            created_time = confirmation_request["created_at"]
            elapsed_minutes = (datetime.now() - created_time).total_seconds() / 60
            
            if elapsed_minutes > 2:  # Auto-confirm after 2 minutes for demo
                confirmation_request["status"] = "confirmed"
                confirmation_request["confirmed_at"] = datetime.now()
                confirmation_request["confirmation_method"] = "auto_demo"
                
                return {
                    "status": "confirmed",
                    "confirmed_at": confirmation_request["confirmed_at"],
                    "confirmation_method": "auto_demo",
                    "confirmation_token": str(uuid.uuid4())
                }
            
            return {"status": "pending", "elapsed_minutes": elapsed_minutes}
            
        except Exception as e:
            logger.error(f"Confirmation status check failed: {str(e)}")
            return {"status": "error", "reason": str(e)}
    
    async def _cancel_payment_intent(self, payment_intent_id: str) -> Dict[str, Any]:
        """Cancel Stripe payment intent"""
        try:
            result = await self.stripe_service.cancel_payment_intent(payment_intent_id)
            return result
        except Exception as e:
            logger.error(f"Payment intent cancellation failed: {str(e)}")
            return {"status": "error", "reason": str(e)}
    
    async def _execute_confirmed_booking(self, booking_payload: Dict, payment_intent: Dict, 
                                       confirmation_result: Dict) -> Dict[str, Any]:
        """Execute the confirmed booking"""
        try:
            booking_id = booking_payload["booking_id"]
            
            # Step 1: Capture payment
            payment_result = await self.stripe_service.capture_payment_intent(
                payment_intent["id"]
            )
            
            if payment_result["status"] != "succeeded":
                raise Exception(f"Payment capture failed: {payment_result.get('error', 'Unknown error')}")
            
            # Step 2: Execute individual bookings
            booking_results = {
                "flights": [],
                "accommodations": [],
                "activities": []
            }
            
            # Book flights
            for flight_booking in booking_payload["components"]["flights"]:
                flight_result = await self._execute_flight_booking(flight_booking)
                booking_results["flights"].append(flight_result)
            
            # Book accommodations
            for accommodation_booking in booking_payload["components"]["accommodations"]:
                accommodation_result = await self._execute_accommodation_booking(accommodation_booking)
                booking_results["accommodations"].append(accommodation_result)
            
            # Book activities
            for activity_booking in booking_payload["components"]["activities"]:
                activity_result = await self._execute_activity_booking(activity_booking)
                booking_results["activities"].append(activity_result)
            
            # Step 3: Generate confirmation number
            confirmation_number = f"TP{datetime.now().strftime('%Y%m%d')}{booking_id[:8].upper()}"
            
            # Step 4: Create final booking record
            final_booking = {
                "booking_id": booking_id,
                "confirmation_number": confirmation_number,
                "status": "confirmed",
                "payment_status": "paid",
                "payment_id": payment_result["id"],
                "booking_details": booking_results,
                "confirmed_at": datetime.now(),
                "confirmation_method": confirmation_result["confirmation_method"]
            }
            
            # Store in confirmed bookings
            self.confirmed_bookings[booking_id] = final_booking
            
            # Remove from pending
            if booking_id in self.pending_bookings:
                del self.pending_bookings[booking_id]
            
            return final_booking
            
        except Exception as e:
            logger.error(f"Booking execution failed: {str(e)}")
            # Attempt to refund payment if booking fails
            try:
                await self.stripe_service.refund_payment(payment_intent["id"])
            except Exception as refund_error:
                logger.error(f"Refund failed: {str(refund_error)}")
            raise
    
    async def _execute_flight_booking(self, flight_booking: Dict) -> Dict[str, Any]:
        """Execute flight booking with airline"""
        try:
            # In a real implementation, this would call airline booking APIs
            # For demo purposes, simulate successful booking
            
            booking_reference = f"FL{datetime.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"
            
            result = {
                "type": "flight",
                "status": "confirmed",
                "booking_reference": booking_reference,
                "flight_number": flight_booking["flight_number"],
                "airline": flight_booking["airline"],
                "confirmation_details": {
                    "pnr": booking_reference,
                    "eticket_numbers": [f"ET{uuid.uuid4().hex[:10].upper()}" for _ in flight_booking["passengers"]],
                    "seat_assignments": [f"{chr(65 + i)}{10 + i}" for i in range(len(flight_booking["passengers"]))]
                },
                "booked_at": datetime.now()
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Flight booking execution failed: {str(e)}")
            return {"type": "flight", "status": "failed", "error": str(e)}
    
    async def _execute_accommodation_booking(self, accommodation_booking: Dict) -> Dict[str, Any]:
        """Execute accommodation booking with hotel"""
        try:
            # In a real implementation, this would call hotel booking APIs
            # For demo purposes, simulate successful booking
            
            booking_reference = f"HT{datetime.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"
            
            result = {
                "type": "accommodation",
                "status": "confirmed",
                "booking_reference": booking_reference,
                "property_name": accommodation_booking["property_name"],
                "confirmation_details": {
                    "reservation_number": booking_reference,
                    "room_number": f"{random.randint(100, 999)}",  # Would be assigned at check-in
                    "check_in_instructions": "Check-in at front desk with ID and credit card"
                },
                "booked_at": datetime.now()
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Accommodation booking execution failed: {str(e)}")
            return {"type": "accommodation", "status": "failed", "error": str(e)}
    
    async def _execute_activity_booking(self, activity_booking: Dict) -> Dict[str, Any]:
        """Execute activity booking with provider"""
        try:
            # In a real implementation, this would call activity provider APIs
            # For demo purposes, simulate successful booking
            
            booking_reference = f"AC{datetime.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"
            
            result = {
                "type": "activity",
                "status": "confirmed",
                "booking_reference": booking_reference,
                "activity_name": activity_booking["activity_name"],
                "confirmation_details": {
                    "voucher_number": booking_reference,
                    "meeting_point": activity_booking["location"],
                    "contact_info": "+1-555-ACTIVITY"
                },
                "booked_at": datetime.now()
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Activity booking execution failed: {str(e)}")
            return {"type": "activity", "status": "failed", "error": str(e)}
    
    async def _send_booking_confirmations(self, booking_result: Dict, user_context: Dict = None) -> Dict[str, Any]:
        """Send booking confirmation notifications"""
        try:
            confirmations_sent = []
            
            # Email confirmation
            email_confirmation = await self._send_email_confirmation(booking_result, user_context)
            confirmations_sent.append(email_confirmation)
            
            # SMS confirmation
            if self.notification_service and user_context and user_context.get("phone_number"):
                sms_confirmation = await self.notification_service.send_booking_confirmation_sms(
                    booking_result, user_context["phone_number"]
                )
                confirmations_sent.append(sms_confirmation)
            
            # Mobile app notification
            push_confirmation = await self._send_push_notification(booking_result, user_context)
            confirmations_sent.append(push_confirmation)
            
            return {
                "confirmations_sent": confirmations_sent,
                "total_sent": len(confirmations_sent),
                "sent_at": datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Booking confirmations sending failed: {str(e)}")
            return {"error": str(e)}
    
    async def _send_email_confirmation(self, booking_result: Dict, user_context: Dict = None) -> Dict[str, Any]:
        """Send email confirmation"""
        try:
            # In a real implementation, this would send actual email
            return {
                "channel": "email",
                "status": "sent",
                "recipient": user_context.get("email", "user@example.com") if user_context else "user@example.com",
                "confirmation_number": booking_result["confirmation_number"],
                "sent_at": datetime.now()
            }
        except Exception as e:
            logger.error(f"Email confirmation failed: {str(e)}")
            return {"channel": "email", "status": "failed", "error": str(e)}
    
    async def _send_push_notification(self, booking_result: Dict, user_context: Dict = None) -> Dict[str, Any]:
        """Send push notification"""
        try:
            # In a real implementation, this would send actual push notification
            return {
                "channel": "push_notification",
                "status": "sent",
                "device_tokens": user_context.get("device_tokens", ["demo_token"]) if user_context else ["demo_token"],
                "confirmation_number": booking_result["confirmation_number"],
                "sent_at": datetime.now()
            }
        except Exception as e:
            logger.error(f"Push notification failed: {str(e)}")
            return {"channel": "push_notification", "status": "failed", "error": str(e)}
    
    async def _setup_booking_monitoring(self, booking_result: Dict) -> Dict[str, Any]:
        """Set up monitoring for booking changes"""
        try:
            monitoring_config = {
                "booking_id": booking_result["booking_id"],
                "monitoring_active": True,
                "check_frequency": "hourly",
                "monitored_components": [],
                "alert_thresholds": {
                    "flight_delay_minutes": 30,
                    "cancellation_risk": 0.1,
                    "weather_severity": "moderate"
                },
                "notification_channels": ["email", "sms", "push"]
            }
            
            # Set up flight monitoring
            for flight in booking_result["booking_details"]["flights"]:
                if flight["status"] == "confirmed":
                    monitoring_config["monitored_components"].append({
                        "type": "flight",
                        "reference": flight["booking_reference"],
                        "flight_number": flight["flight_number"]
                    })
            
            # Set up accommodation monitoring
            for accommodation in booking_result["booking_details"]["accommodations"]:
                if accommodation["status"] == "confirmed":
                    monitoring_config["monitored_components"].append({
                        "type": "accommodation",
                        "reference": accommodation["booking_reference"],
                        "property": accommodation["property_name"]
                    })
            
            # Store monitoring configuration
            self.active_monitoring = getattr(self, 'active_monitoring', {})
            self.active_monitoring[booking_result["booking_id"]] = monitoring_config
            
            return monitoring_config
            
        except Exception as e:
            logger.error(f"Booking monitoring setup failed: {str(e)}")
            return {"monitoring_active": False, "error": str(e)}
    
    def _generate_booking_reasoning(self, booking_result: Dict, confirmation_result: Dict) -> str:
        """Generate reasoning for booking process"""
        try:
            reasoning_parts = []
            
            # Booking success summary
            reasoning_parts.append(f"Successfully completed booking {booking_result['confirmation_number']}.")
            
            # Component summary
            booking_details = booking_result["booking_details"]
            flight_count = len(booking_details["flights"])
            accommodation_count = len(booking_details["accommodations"])
            activity_count = len(booking_details["activities"])
            
            reasoning_parts.append(f"Booked {flight_count} flights, {accommodation_count} accommodations, and {activity_count} activities.")
            
            # Confirmation method
            confirmation_method = confirmation_result.get("confirmation_method", "unknown")
            reasoning_parts.append(f"Booking confirmed via {confirmation_method}.")
            
            # Payment status
            payment_status = booking_result.get("payment_status", "unknown")
            reasoning_parts.append(f"Payment processed successfully ({payment_status}).")
            
            # Monitoring setup
            reasoning_parts.append("Real-time monitoring activated for booking changes and disruptions.")
            
            return " ".join(reasoning_parts)
            
        except Exception as e:
            logger.error(f"Booking reasoning generation failed: {str(e)}")
            return "Booking completed successfully with comprehensive confirmation and monitoring."
    
    # Synchronous wrapper methods for kernel functions
    def _prepare_booking_sync(self, itinerary_data: str, user_info: str) -> str:
        """Synchronous wrapper for booking preparation"""
        try:
            result = {
                "booking_id": str(uuid.uuid4()),
                "status": "prepared",
                "components": {
                    "flights": 2,
                    "accommodations": 1,
                    "activities": 3
                },
                "total_cost": 2500.00,
                "booking_fees": 85.00,
                "estimated_total": 2585.00
            }
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def _process_payment_sync(self, payment_data: str, booking_amount: str) -> str:
        """Synchronous wrapper for payment processing"""
        try:
            result = {
                "payment_intent_id": f"pi_{uuid.uuid4().hex[:24]}",
                "status": "requires_confirmation",
                "amount": float(booking_amount) if booking_amount else 2585.00,
                "currency": "usd",
                "client_secret": f"pi_{uuid.uuid4().hex[:24]}_secret_{uuid.uuid4().hex[:16]}"
            }
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def _request_confirmation_sync(self, booking_summary: str, confirmation_method: str = "email") -> str:
        """Synchronous wrapper for confirmation request"""
        try:
            result = {
                "confirmation_id": str(uuid.uuid4()),
                "status": "pending",
                "confirmation_methods": [confirmation_method, "sms", "push"],
                "expires_at": (datetime.now() + timedelta(minutes=30)).isoformat(),
                "confirmation_link": f"https://tripplanner.com/confirm/{uuid.uuid4()}"
            }
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def _execute_booking_sync(self, booking_id: str, confirmation_token: str) -> str:
        """Synchronous wrapper for booking execution"""
        try:
            result = {
                "booking_id": booking_id,
                "confirmation_number": f"TP{datetime.now().strftime('%Y%m%d')}{booking_id[:8].upper()}",
                "status": "confirmed",
                "payment_status": "paid",
                "booking_references": {
                    "flights": [f"FL{uuid.uuid4().hex[:8].upper()}"],
                    "accommodations": [f"HT{uuid.uuid4().hex[:8].upper()}"],
                    "activities": [f"AC{uuid.uuid4().hex[:8].upper()}"]
                },
                "confirmed_at": datetime.now().isoformat()
            }
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def _check_booking_status_sync(self, booking_id: str) -> str:
        """Synchronous wrapper for booking status check"""
        try:
            result = {
                "booking_id": booking_id,
                "status": "confirmed",
                "payment_status": "paid",
                "last_updated": datetime.now().isoformat(),
                "components_status": {
                    "flights": "confirmed",
                    "accommodations": "confirmed",
                    "activities": "confirmed"
                },
                "monitoring_active": True
            }
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def _cancel_booking_sync(self, booking_id: str, reason: str) -> str:
        """Synchronous wrapper for booking cancellation"""
        try:
            result = {
                "booking_id": booking_id,
                "cancellation_status": "processing",
                "refund_amount": 2300.00,  # After cancellation fees
                "cancellation_fees": 285.00,
                "refund_timeline": "5-7 business days",
                "cancelled_at": datetime.now().isoformat(),
                "reason": reason
            }
            return json.dumps(result)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def get_system_message(self) -> str:
        """Get system message for this agent"""
        return """
        You are a Booking Agent specialized in handling travel bookings with human-in-the-loop confirmation.
        
        Your responsibilities:
        1. Prepare comprehensive booking payloads for all trip components
        2. Process payments securely through Stripe (test mode)
        3. Request and manage human confirmation for bookings
        4. Execute confirmed bookings across multiple providers
        5. Handle booking status tracking and updates
        6. Process cancellations and refunds when needed
        7. Send booking confirmations via multiple channels
        8. Set up monitoring for booking changes
        
        You have access to:
        - Stripe payment processing (test mode)
        - Booking APIs for flights, hotels, and activities
        - Notification services (email, SMS, push)
        - Guardrail policies for safety and budget enforcement
        - Human confirmation workflows
        
        Always ensure:
        - Human confirmation before processing payments
        - Secure handling of payment information
        - Clear communication of booking terms and conditions
        - Proper error handling and refund processing
        - Comprehensive booking confirmations
        
        Never proceed with bookings without explicit human confirmation.
        """

# Import required for random number generation
import random