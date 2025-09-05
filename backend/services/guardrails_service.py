from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import logging
from dataclasses import dataclass
from decimal import Decimal

from database.models import Trip, Booking, User
from .notification_service import NotificationService
from .twilio_service import TwilioService

logger = logging.getLogger(__name__)

class ApprovalStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"

class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class BudgetThreshold:
    amount: Decimal
    percentage: float
    requires_approval: bool
    risk_level: RiskLevel

@dataclass
class ApprovalRequest:
    id: str
    trip_id: str
    user_id: str
    booking_details: Dict
    amount: Decimal
    risk_level: RiskLevel
    reason: str
    created_at: datetime
    expires_at: datetime
    status: ApprovalStatus
    approver_id: Optional[str] = None
    approved_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None

class GuardrailsService:
    def __init__(self, notification_service: NotificationService, twilio_service: TwilioService):
        self.notification_service = notification_service
        self.twilio_service = twilio_service
        self.pending_approvals: Dict[str, ApprovalRequest] = {}
        
        # Default budget thresholds
        self.budget_thresholds = {
            RiskLevel.LOW: BudgetThreshold(
                amount=Decimal('500'),
                percentage=0.1,  # 10% of budget
                requires_approval=False,
                risk_level=RiskLevel.LOW
            ),
            RiskLevel.MEDIUM: BudgetThreshold(
                amount=Decimal('1500'),
                percentage=0.25,  # 25% of budget
                requires_approval=True,
                risk_level=RiskLevel.MEDIUM
            ),
            RiskLevel.HIGH: BudgetThreshold(
                amount=Decimal('3000'),
                percentage=0.5,  # 50% of budget
                requires_approval=True,
                risk_level=RiskLevel.HIGH
            ),
            RiskLevel.CRITICAL: BudgetThreshold(
                amount=Decimal('5000'),
                percentage=0.8,  # 80% of budget
                requires_approval=True,
                risk_level=RiskLevel.CRITICAL
            )
        }
    
    async def validate_booking_request(self, trip: Trip, booking_details: Dict, user: User) -> Tuple[bool, Optional[str], Optional[ApprovalRequest]]:
        """
        Validate a booking request against budget constraints and safety rules.
        Returns: (is_approved, rejection_reason, approval_request)
        """
        try:
            booking_amount = Decimal(str(booking_details.get('amount', 0)))
            
            # Check basic validations
            validation_result = await self._validate_basic_constraints(trip, booking_amount, booking_details)
            if not validation_result[0]:
                return validation_result
            
            # Calculate risk level
            risk_level = self._calculate_risk_level(trip, booking_amount)
            
            # Check if approval is required
            threshold = self.budget_thresholds[risk_level]
            if not threshold.requires_approval:
                logger.info(f"Booking approved automatically - Risk level: {risk_level.value}")
                return True, None, None
            
            # Create approval request for human review
            approval_request = await self._create_approval_request(
                trip, booking_details, booking_amount, risk_level, user
            )
            
            # Send notifications to approvers
            await self._notify_approvers(approval_request)
            
            logger.info(f"Booking requires approval - Risk level: {risk_level.value}, Request ID: {approval_request.id}")
            return False, f"Booking requires approval due to {risk_level.value} risk level", approval_request
            
        except Exception as e:
            logger.error(f"Error validating booking request: {str(e)}")
            return False, "Internal validation error", None
    
    async def _validate_basic_constraints(self, trip: Trip, booking_amount: Decimal, booking_details: Dict) -> Tuple[bool, Optional[str]]:
        """
        Validate basic constraints like budget limits, date ranges, etc.
        """
        # Check if booking amount exceeds total trip budget
        if booking_amount > trip.budget:
            return False, f"Booking amount (${booking_amount}) exceeds total trip budget (${trip.budget})"
        
        # Check if total bookings would exceed budget
        current_bookings_total = await self._calculate_current_bookings_total(trip.id)
        if current_bookings_total + booking_amount > trip.budget:
            return False, f"Total bookings would exceed budget. Current: ${current_bookings_total}, Requested: ${booking_amount}, Budget: ${trip.budget}"
        
        # Check date constraints
        booking_date = booking_details.get('date')
        if booking_date:
            if booking_date < trip.start_date or booking_date > trip.end_date:
                return False, "Booking date is outside trip date range"
        
        # Check for suspicious patterns
        if await self._detect_suspicious_patterns(trip, booking_details):
            return False, "Suspicious booking pattern detected"
        
        return True, None
    
    def _calculate_risk_level(self, trip: Trip, booking_amount: Decimal) -> RiskLevel:
        """
        Calculate risk level based on booking amount and trip budget.
        """
        budget_percentage = float(booking_amount / trip.budget)
        
        if booking_amount >= self.budget_thresholds[RiskLevel.CRITICAL].amount or budget_percentage >= self.budget_thresholds[RiskLevel.CRITICAL].percentage:
            return RiskLevel.CRITICAL
        elif booking_amount >= self.budget_thresholds[RiskLevel.HIGH].amount or budget_percentage >= self.budget_thresholds[RiskLevel.HIGH].percentage:
            return RiskLevel.HIGH
        elif booking_amount >= self.budget_thresholds[RiskLevel.MEDIUM].amount or budget_percentage >= self.budget_thresholds[RiskLevel.MEDIUM].percentage:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    async def _create_approval_request(self, trip: Trip, booking_details: Dict, amount: Decimal, risk_level: RiskLevel, user: User) -> ApprovalRequest:
        """
        Create a new approval request for human review.
        """
        import uuid
        
        approval_id = str(uuid.uuid4())
        expires_at = datetime.utcnow() + timedelta(hours=24)  # 24-hour expiry
        
        reason = f"Booking amount ${amount} requires approval (Risk: {risk_level.value})"
        
        approval_request = ApprovalRequest(
            id=approval_id,
            trip_id=trip.id,
            user_id=user.id,
            booking_details=booking_details,
            amount=amount,
            risk_level=risk_level,
            reason=reason,
            created_at=datetime.utcnow(),
            expires_at=expires_at,
            status=ApprovalStatus.PENDING
        )
        
        self.pending_approvals[approval_id] = approval_request
        return approval_request
    
    async def _notify_approvers(self, approval_request: ApprovalRequest):
        """
        Send notifications to designated approvers.
        """
        # Get list of approvers (could be from database or config)
        approvers = await self._get_approvers(approval_request.risk_level)
        
        notification_data = {
            'type': 'approval_request',
            'approval_id': approval_request.id,
            'trip_id': approval_request.trip_id,
            'amount': str(approval_request.amount),
            'risk_level': approval_request.risk_level.value,
            'reason': approval_request.reason,
            'expires_at': approval_request.expires_at.isoformat()
        }
        
        for approver in approvers:
            # Send push notification
            await self.notification_service.send_notification(
                user_id=approver['id'],
                title="Booking Approval Required",
                message=f"${approval_request.amount} booking requires your approval",
                data=notification_data
            )
            
            # Send SMS for critical requests
            if approval_request.risk_level == RiskLevel.CRITICAL:
                await self.twilio_service.send_sms(
                    to=approver['phone'],
                    message=f"URGENT: ${approval_request.amount} booking approval required. ID: {approval_request.id}"
                )
    
    async def approve_request(self, approval_id: str, approver_id: str, notes: Optional[str] = None) -> bool:
        """
        Approve a pending approval request.
        """
        if approval_id not in self.pending_approvals:
            return False
        
        approval_request = self.pending_approvals[approval_id]
        
        if approval_request.status != ApprovalStatus.PENDING:
            return False
        
        if datetime.utcnow() > approval_request.expires_at:
            approval_request.status = ApprovalStatus.EXPIRED
            return False
        
        approval_request.status = ApprovalStatus.APPROVED
        approval_request.approver_id = approver_id
        approval_request.approved_at = datetime.utcnow()
        
        # Notify user of approval
        await self.notification_service.send_notification(
            user_id=approval_request.user_id,
            title="Booking Approved",
            message=f"Your ${approval_request.amount} booking has been approved",
            data={'approval_id': approval_id, 'status': 'approved'}
        )
        
        logger.info(f"Approval request {approval_id} approved by {approver_id}")
        return True
    
    async def reject_request(self, approval_id: str, approver_id: str, reason: str) -> bool:
        """
        Reject a pending approval request.
        """
        if approval_id not in self.pending_approvals:
            return False
        
        approval_request = self.pending_approvals[approval_id]
        
        if approval_request.status != ApprovalStatus.PENDING:
            return False
        
        approval_request.status = ApprovalStatus.REJECTED
        approval_request.approver_id = approver_id
        approval_request.rejection_reason = reason
        
        # Notify user of rejection
        await self.notification_service.send_notification(
            user_id=approval_request.user_id,
            title="Booking Rejected",
            message=f"Your ${approval_request.amount} booking was rejected: {reason}",
            data={'approval_id': approval_id, 'status': 'rejected', 'reason': reason}
        )
        
        logger.info(f"Approval request {approval_id} rejected by {approver_id}: {reason}")
        return True
    
    async def _calculate_current_bookings_total(self, trip_id: str) -> Decimal:
        """
        Calculate total amount of current bookings for a trip.
        """
        # This would query the database for existing bookings
        # For now, return a placeholder
        return Decimal('0')
    
    async def _detect_suspicious_patterns(self, trip: Trip, booking_details: Dict) -> bool:
        """
        Detect suspicious booking patterns that might indicate fraud.
        """
        # Check for rapid successive bookings
        # Check for unusual destinations
        # Check for booking patterns that don't match trip itinerary
        # For now, return False (no suspicious activity)
        return False
    
    async def _get_approvers(self, risk_level: RiskLevel) -> List[Dict]:
        """
        Get list of approvers based on risk level.
        """
        # This would typically query a database or configuration
        # For now, return mock approvers
        if risk_level == RiskLevel.CRITICAL:
            return [
                {'id': 'admin1', 'name': 'Senior Admin', 'phone': '+1234567890'},
                {'id': 'admin2', 'name': 'Finance Manager', 'phone': '+1234567891'}
            ]
        elif risk_level == RiskLevel.HIGH:
            return [
                {'id': 'manager1', 'name': 'Trip Manager', 'phone': '+1234567892'}
            ]
        else:
            return [
                {'id': 'supervisor1', 'name': 'Supervisor', 'phone': '+1234567893'}
            ]
    
    async def cleanup_expired_requests(self):
        """
        Clean up expired approval requests.
        """
        current_time = datetime.utcnow()
        expired_requests = []
        
        for approval_id, request in self.pending_approvals.items():
            if request.status == ApprovalStatus.PENDING and current_time > request.expires_at:
                request.status = ApprovalStatus.EXPIRED
                expired_requests.append(approval_id)
                
                # Notify user of expiration
                await self.notification_service.send_notification(
                    user_id=request.user_id,
                    title="Booking Request Expired",
                    message=f"Your ${request.amount} booking request has expired",
                    data={'approval_id': approval_id, 'status': 'expired'}
                )
        
        logger.info(f"Marked {len(expired_requests)} approval requests as expired")
    
    def get_pending_approvals(self, approver_id: str) -> List[ApprovalRequest]:
        """
        Get pending approval requests for a specific approver.
        """
        # Filter requests based on approver permissions and risk level
        pending = []
        for request in self.pending_approvals.values():
            if request.status == ApprovalStatus.PENDING and datetime.utcnow() <= request.expires_at:
                pending.append(request)
        
        return pending
    
    def get_approval_status(self, approval_id: str) -> Optional[ApprovalRequest]:
        """
        Get the status of a specific approval request.
        """
        return self.pending_approvals.get(approval_id)