from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
import logging
from dataclasses import dataclass
import json
import re

logger = logging.getLogger(__name__)

class ControlType(Enum):
    BUDGET_LIMIT = "budget_limit"
    SPENDING_VELOCITY = "spending_velocity"
    DESTINATION_RESTRICTION = "destination_restriction"
    BOOKING_FREQUENCY = "booking_frequency"
    VENDOR_WHITELIST = "vendor_whitelist"
    TIME_RESTRICTION = "time_restriction"
    APPROVAL_THRESHOLD = "approval_threshold"
    COMPLIANCE_CHECK = "compliance_check"

class ViolationSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ActionType(Enum):
    ALLOW = "allow"
    WARN = "warn"
    BLOCK = "block"
    REQUIRE_APPROVAL = "require_approval"
    ESCALATE = "escalate"

@dataclass
class SafetyRule:
    id: str
    name: str
    description: str
    control_type: ControlType
    conditions: Dict[str, Any]
    action: ActionType
    severity: ViolationSeverity
    enabled: bool = True
    created_at: datetime = None
    updated_at: datetime = None

@dataclass
class ViolationRecord:
    id: str
    rule_id: str
    user_id: str
    trip_id: Optional[str]
    violation_type: ControlType
    severity: ViolationSeverity
    description: str
    data: Dict[str, Any]
    action_taken: ActionType
    timestamp: datetime
    resolved: bool = False
    resolution_notes: Optional[str] = None

@dataclass
class BudgetEnforcement:
    user_id: str
    daily_limit: float
    weekly_limit: float
    monthly_limit: float
    annual_limit: float
    current_daily_spend: float = 0.0
    current_weekly_spend: float = 0.0
    current_monthly_spend: float = 0.0
    current_annual_spend: float = 0.0
    last_reset_date: datetime = None

class SafetyControlsService:
    """
    Safety controls service for budget enforcement, risk assessment, and compliance.
    """
    
    def __init__(self):
        self.safety_rules: Dict[str, SafetyRule] = {}
        self.violation_records: List[ViolationRecord] = []
        self.budget_enforcements: Dict[str, BudgetEnforcement] = {}
        self.blocked_destinations: List[str] = []
        self.approved_vendors: List[str] = []
        self._initialize_default_rules()
        
    def _initialize_default_rules(self):
        """
        Initialize default safety rules.
        """
        default_rules = [
            SafetyRule(
                id="budget_daily_limit",
                name="Daily Budget Limit",
                description="Enforce daily spending limits",
                control_type=ControlType.BUDGET_LIMIT,
                conditions={"limit_type": "daily", "threshold_percentage": 90},
                action=ActionType.REQUIRE_APPROVAL,
                severity=ViolationSeverity.MEDIUM
            ),
            SafetyRule(
                id="budget_monthly_limit",
                name="Monthly Budget Limit",
                description="Enforce monthly spending limits",
                control_type=ControlType.BUDGET_LIMIT,
                conditions={"limit_type": "monthly", "threshold_percentage": 95},
                action=ActionType.BLOCK,
                severity=ViolationSeverity.HIGH
            ),
            SafetyRule(
                id="high_value_booking",
                name="High Value Booking Control",
                description="Require approval for high-value bookings",
                control_type=ControlType.APPROVAL_THRESHOLD,
                conditions={"amount_threshold": 5000},
                action=ActionType.REQUIRE_APPROVAL,
                severity=ViolationSeverity.MEDIUM
            ),
            SafetyRule(
                id="spending_velocity",
                name="Spending Velocity Control",
                description="Monitor rapid spending patterns",
                control_type=ControlType.SPENDING_VELOCITY,
                conditions={"max_bookings_per_hour": 5, "max_amount_per_hour": 10000},
                action=ActionType.WARN,
                severity=ViolationSeverity.MEDIUM
            ),
            SafetyRule(
                id="restricted_destinations",
                name="Destination Restrictions",
                description="Block bookings to restricted destinations",
                control_type=ControlType.DESTINATION_RESTRICTION,
                conditions={"check_travel_advisories": True},
                action=ActionType.BLOCK,
                severity=ViolationSeverity.HIGH
            ),
            SafetyRule(
                id="vendor_whitelist",
                name="Approved Vendor List",
                description="Only allow bookings with approved vendors",
                control_type=ControlType.VENDOR_WHITELIST,
                conditions={"require_approved_vendor": True},
                action=ActionType.REQUIRE_APPROVAL,
                severity=ViolationSeverity.MEDIUM
            ),
            SafetyRule(
                id="business_hours",
                name="Business Hours Restriction",
                description="Restrict high-value bookings outside business hours",
                control_type=ControlType.TIME_RESTRICTION,
                conditions={
                    "business_hours_start": "09:00",
                    "business_hours_end": "17:00",
                    "amount_threshold": 2000
                },
                action=ActionType.REQUIRE_APPROVAL,
                severity=ViolationSeverity.LOW
            )
        ]
        
        for rule in default_rules:
            rule.created_at = datetime.utcnow()
            rule.updated_at = datetime.utcnow()
            self.safety_rules[rule.id] = rule
    
    async def evaluate_booking_request(self, user_id: str, trip_id: str, 
                                     booking_data: Dict[str, Any]) -> Tuple[ActionType, List[ViolationRecord]]:
        """
        Evaluate a booking request against all safety rules.
        """
        violations = []
        highest_action = ActionType.ALLOW
        
        for rule in self.safety_rules.values():
            if not rule.enabled:
                continue
                
            violation = await self._evaluate_rule(rule, user_id, trip_id, booking_data)
            if violation:
                violations.append(violation)
                
                # Determine the most restrictive action
                if self._is_more_restrictive(violation.action_taken, highest_action):
                    highest_action = violation.action_taken
        
        return highest_action, violations
    
    async def _evaluate_rule(self, rule: SafetyRule, user_id: str, trip_id: str, 
                           booking_data: Dict[str, Any]) -> Optional[ViolationRecord]:
        """
        Evaluate a specific safety rule against booking data.
        """
        try:
            if rule.control_type == ControlType.BUDGET_LIMIT:
                return await self._check_budget_limit(rule, user_id, booking_data)
            elif rule.control_type == ControlType.SPENDING_VELOCITY:
                return await self._check_spending_velocity(rule, user_id, booking_data)
            elif rule.control_type == ControlType.DESTINATION_RESTRICTION:
                return await self._check_destination_restriction(rule, user_id, booking_data)
            elif rule.control_type == ControlType.APPROVAL_THRESHOLD:
                return await self._check_approval_threshold(rule, user_id, booking_data)
            elif rule.control_type == ControlType.VENDOR_WHITELIST:
                return await self._check_vendor_whitelist(rule, user_id, booking_data)
            elif rule.control_type == ControlType.TIME_RESTRICTION:
                return await self._check_time_restriction(rule, user_id, booking_data)
            elif rule.control_type == ControlType.COMPLIANCE_CHECK:
                return await self._check_compliance(rule, user_id, booking_data)
                
        except Exception as e:
            logger.error(f"Error evaluating rule {rule.id}: {str(e)}")
            
        return None
    
    async def _check_budget_limit(self, rule: SafetyRule, user_id: str, 
                                booking_data: Dict[str, Any]) -> Optional[ViolationRecord]:
        """
        Check budget limit violations.
        """
        amount = float(booking_data.get('amount', 0))
        limit_type = rule.conditions.get('limit_type')
        threshold_percentage = rule.conditions.get('threshold_percentage', 100)
        
        budget_enforcement = self._get_or_create_budget_enforcement(user_id)
        
        if limit_type == 'daily':
            current_spend = budget_enforcement.current_daily_spend
            limit = budget_enforcement.daily_limit
        elif limit_type == 'weekly':
            current_spend = budget_enforcement.current_weekly_spend
            limit = budget_enforcement.weekly_limit
        elif limit_type == 'monthly':
            current_spend = budget_enforcement.current_monthly_spend
            limit = budget_enforcement.monthly_limit
        elif limit_type == 'annual':
            current_spend = budget_enforcement.current_annual_spend
            limit = budget_enforcement.annual_limit
        else:
            return None
        
        projected_spend = current_spend + amount
        threshold = limit * (threshold_percentage / 100)
        
        if projected_spend > threshold:
            import uuid
            violation = ViolationRecord(
                id=str(uuid.uuid4()),
                rule_id=rule.id,
                user_id=user_id,
                trip_id=booking_data.get('trip_id'),
                violation_type=rule.control_type,
                severity=rule.severity,
                description=f"{limit_type.title()} budget limit exceeded: ${projected_spend:.2f} > ${threshold:.2f}",
                data={
                    'current_spend': current_spend,
                    'booking_amount': amount,
                    'projected_spend': projected_spend,
                    'limit': limit,
                    'threshold': threshold,
                    'limit_type': limit_type
                },
                action_taken=rule.action,
                timestamp=datetime.utcnow()
            )
            
            self.violation_records.append(violation)
            return violation
        
        return None
    
    async def _check_spending_velocity(self, rule: SafetyRule, user_id: str, 
                                     booking_data: Dict[str, Any]) -> Optional[ViolationRecord]:
        """
        Check spending velocity violations.
        """
        max_bookings_per_hour = rule.conditions.get('max_bookings_per_hour', 10)
        max_amount_per_hour = rule.conditions.get('max_amount_per_hour', 50000)
        
        # Get recent bookings in the last hour
        one_hour_ago = datetime.utcnow() - timedelta(hours=1)
        recent_violations = [
            v for v in self.violation_records 
            if v.user_id == user_id and v.timestamp > one_hour_ago
        ]
        
        recent_booking_count = len(recent_violations)
        recent_amount = sum(v.data.get('booking_amount', 0) for v in recent_violations)
        current_amount = float(booking_data.get('amount', 0))
        
        if (recent_booking_count >= max_bookings_per_hour or 
            recent_amount + current_amount > max_amount_per_hour):
            
            import uuid
            violation = ViolationRecord(
                id=str(uuid.uuid4()),
                rule_id=rule.id,
                user_id=user_id,
                trip_id=booking_data.get('trip_id'),
                violation_type=rule.control_type,
                severity=rule.severity,
                description=f"High spending velocity detected: {recent_booking_count} bookings, ${recent_amount + current_amount:.2f} in last hour",
                data={
                    'recent_bookings': recent_booking_count,
                    'recent_amount': recent_amount,
                    'current_amount': current_amount,
                    'max_bookings_per_hour': max_bookings_per_hour,
                    'max_amount_per_hour': max_amount_per_hour
                },
                action_taken=rule.action,
                timestamp=datetime.utcnow()
            )
            
            self.violation_records.append(violation)
            return violation
        
        return None
    
    async def _check_destination_restriction(self, rule: SafetyRule, user_id: str, 
                                           booking_data: Dict[str, Any]) -> Optional[ViolationRecord]:
        """
        Check destination restriction violations.
        """
        destination = booking_data.get('destination', '').lower()
        
        # Check against blocked destinations
        for blocked in self.blocked_destinations:
            if blocked.lower() in destination:
                import uuid
                violation = ViolationRecord(
                    id=str(uuid.uuid4()),
                    rule_id=rule.id,
                    user_id=user_id,
                    trip_id=booking_data.get('trip_id'),
                    violation_type=rule.control_type,
                    severity=rule.severity,
                    description=f"Booking to restricted destination: {destination}",
                    data={
                        'destination': destination,
                        'blocked_destination': blocked,
                        'reason': 'Travel advisory or company policy'
                    },
                    action_taken=rule.action,
                    timestamp=datetime.utcnow()
                )
                
                self.violation_records.append(violation)
                return violation
        
        return None
    
    async def _check_approval_threshold(self, rule: SafetyRule, user_id: str, 
                                      booking_data: Dict[str, Any]) -> Optional[ViolationRecord]:
        """
        Check approval threshold violations.
        """
        amount = float(booking_data.get('amount', 0))
        threshold = rule.conditions.get('amount_threshold', 1000)
        
        if amount > threshold:
            import uuid
            violation = ViolationRecord(
                id=str(uuid.uuid4()),
                rule_id=rule.id,
                user_id=user_id,
                trip_id=booking_data.get('trip_id'),
                violation_type=rule.control_type,
                severity=rule.severity,
                description=f"High-value booking requires approval: ${amount:.2f} > ${threshold:.2f}",
                data={
                    'amount': amount,
                    'threshold': threshold
                },
                action_taken=rule.action,
                timestamp=datetime.utcnow()
            )
            
            self.violation_records.append(violation)
            return violation
        
        return None
    
    async def _check_vendor_whitelist(self, rule: SafetyRule, user_id: str, 
                                     booking_data: Dict[str, Any]) -> Optional[ViolationRecord]:
        """
        Check vendor whitelist violations.
        """
        vendor = booking_data.get('vendor', '').lower()
        
        if vendor and vendor not in [v.lower() for v in self.approved_vendors]:
            import uuid
            violation = ViolationRecord(
                id=str(uuid.uuid4()),
                rule_id=rule.id,
                user_id=user_id,
                trip_id=booking_data.get('trip_id'),
                violation_type=rule.control_type,
                severity=rule.severity,
                description=f"Booking with non-approved vendor: {vendor}",
                data={
                    'vendor': vendor,
                    'approved_vendors': self.approved_vendors
                },
                action_taken=rule.action,
                timestamp=datetime.utcnow()
            )
            
            self.violation_records.append(violation)
            return violation
        
        return None
    
    async def _check_time_restriction(self, rule: SafetyRule, user_id: str, 
                                    booking_data: Dict[str, Any]) -> Optional[ViolationRecord]:
        """
        Check time restriction violations.
        """
        amount = float(booking_data.get('amount', 0))
        threshold = rule.conditions.get('amount_threshold', 1000)
        
        if amount <= threshold:
            return None
        
        current_time = datetime.utcnow().time()
        business_start = datetime.strptime(rule.conditions.get('business_hours_start', '09:00'), '%H:%M').time()
        business_end = datetime.strptime(rule.conditions.get('business_hours_end', '17:00'), '%H:%M').time()
        
        if not (business_start <= current_time <= business_end):
            import uuid
            violation = ViolationRecord(
                id=str(uuid.uuid4()),
                rule_id=rule.id,
                user_id=user_id,
                trip_id=booking_data.get('trip_id'),
                violation_type=rule.control_type,
                severity=rule.severity,
                description=f"High-value booking outside business hours: ${amount:.2f} at {current_time}",
                data={
                    'amount': amount,
                    'booking_time': current_time.isoformat(),
                    'business_hours': f"{business_start}-{business_end}"
                },
                action_taken=rule.action,
                timestamp=datetime.utcnow()
            )
            
            self.violation_records.append(violation)
            return violation
        
        return None
    
    async def _check_compliance(self, rule: SafetyRule, user_id: str, 
                              booking_data: Dict[str, Any]) -> Optional[ViolationRecord]:
        """
        Check compliance violations.
        """
        # Implement compliance checks (e.g., expense policy, travel policy)
        # This is a placeholder for more complex compliance logic
        return None
    
    def _is_more_restrictive(self, action1: ActionType, action2: ActionType) -> bool:
        """
        Determine if action1 is more restrictive than action2.
        """
        restriction_order = {
            ActionType.ALLOW: 0,
            ActionType.WARN: 1,
            ActionType.REQUIRE_APPROVAL: 2,
            ActionType.ESCALATE: 3,
            ActionType.BLOCK: 4
        }
        
        return restriction_order.get(action1, 0) > restriction_order.get(action2, 0)
    
    def _get_or_create_budget_enforcement(self, user_id: str) -> BudgetEnforcement:
        """
        Get or create budget enforcement record for user.
        """
        if user_id not in self.budget_enforcements:
            self.budget_enforcements[user_id] = BudgetEnforcement(
                user_id=user_id,
                daily_limit=1000.0,
                weekly_limit=5000.0,
                monthly_limit=20000.0,
                annual_limit=100000.0,
                last_reset_date=datetime.utcnow()
            )
        
        return self.budget_enforcements[user_id]
    
    async def update_budget_limits(self, user_id: str, daily_limit: Optional[float] = None,
                                 weekly_limit: Optional[float] = None, monthly_limit: Optional[float] = None,
                                 annual_limit: Optional[float] = None):
        """
        Update budget limits for a user.
        """
        budget_enforcement = self._get_or_create_budget_enforcement(user_id)
        
        if daily_limit is not None:
            budget_enforcement.daily_limit = daily_limit
        if weekly_limit is not None:
            budget_enforcement.weekly_limit = weekly_limit
        if monthly_limit is not None:
            budget_enforcement.monthly_limit = monthly_limit
        if annual_limit is not None:
            budget_enforcement.annual_limit = annual_limit
    
    async def record_spending(self, user_id: str, amount: float):
        """
        Record spending for budget tracking.
        """
        budget_enforcement = self._get_or_create_budget_enforcement(user_id)
        
        # Reset counters if needed
        await self._reset_budget_counters_if_needed(budget_enforcement)
        
        budget_enforcement.current_daily_spend += amount
        budget_enforcement.current_weekly_spend += amount
        budget_enforcement.current_monthly_spend += amount
        budget_enforcement.current_annual_spend += amount
    
    async def _reset_budget_counters_if_needed(self, budget_enforcement: BudgetEnforcement):
        """
        Reset budget counters based on time periods.
        """
        now = datetime.utcnow()
        last_reset = budget_enforcement.last_reset_date or now
        
        # Reset daily counter
        if now.date() > last_reset.date():
            budget_enforcement.current_daily_spend = 0.0
        
        # Reset weekly counter (assuming week starts on Monday)
        if now.isocalendar()[1] != last_reset.isocalendar()[1]:
            budget_enforcement.current_weekly_spend = 0.0
        
        # Reset monthly counter
        if now.month != last_reset.month or now.year != last_reset.year:
            budget_enforcement.current_monthly_spend = 0.0
        
        # Reset annual counter
        if now.year != last_reset.year:
            budget_enforcement.current_annual_spend = 0.0
        
        budget_enforcement.last_reset_date = now
    
    def add_blocked_destination(self, destination: str):
        """
        Add a destination to the blocked list.
        """
        if destination not in self.blocked_destinations:
            self.blocked_destinations.append(destination)
    
    def remove_blocked_destination(self, destination: str):
        """
        Remove a destination from the blocked list.
        """
        if destination in self.blocked_destinations:
            self.blocked_destinations.remove(destination)
    
    def add_approved_vendor(self, vendor: str):
        """
        Add a vendor to the approved list.
        """
        if vendor not in self.approved_vendors:
            self.approved_vendors.append(vendor)
    
    def remove_approved_vendor(self, vendor: str):
        """
        Remove a vendor from the approved list.
        """
        if vendor in self.approved_vendors:
            self.approved_vendors.remove(vendor)
    
    def get_user_violations(self, user_id: str, days: int = 30) -> List[ViolationRecord]:
        """
        Get violation records for a user within the specified days.
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        return [
            v for v in self.violation_records 
            if v.user_id == user_id and v.timestamp > cutoff_date
        ]
    
    def get_violation_summary(self, days: int = 30) -> Dict[str, Any]:
        """
        Get a summary of violations within the specified days.
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        recent_violations = [
            v for v in self.violation_records 
            if v.timestamp > cutoff_date
        ]
        
        summary = {
            'total_violations': len(recent_violations),
            'by_severity': {},
            'by_type': {},
            'by_action': {},
            'top_violators': {}
        }
        
        for violation in recent_violations:
            # Count by severity
            severity = violation.severity.value
            summary['by_severity'][severity] = summary['by_severity'].get(severity, 0) + 1
            
            # Count by type
            vtype = violation.violation_type.value
            summary['by_type'][vtype] = summary['by_type'].get(vtype, 0) + 1
            
            # Count by action
            action = violation.action_taken.value
            summary['by_action'][action] = summary['by_action'].get(action, 0) + 1
            
            # Count by user
            user_id = violation.user_id
            summary['top_violators'][user_id] = summary['top_violators'].get(user_id, 0) + 1
        
        return summary
    
    async def create_custom_rule(self, name: str, description: str, control_type: ControlType,
                               conditions: Dict[str, Any], action: ActionType, 
                               severity: ViolationSeverity) -> SafetyRule:
        """
        Create a custom safety rule.
        """
        import uuid
        
        rule = SafetyRule(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            control_type=control_type,
            conditions=conditions,
            action=action,
            severity=severity,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        self.safety_rules[rule.id] = rule
        logger.info(f"Created custom safety rule: {rule.name}")
        return rule
    
    def update_rule(self, rule_id: str, **kwargs) -> bool:
        """
        Update an existing safety rule.
        """
        if rule_id not in self.safety_rules:
            return False
        
        rule = self.safety_rules[rule_id]
        
        for key, value in kwargs.items():
            if hasattr(rule, key):
                setattr(rule, key, value)
        
        rule.updated_at = datetime.utcnow()
        logger.info(f"Updated safety rule: {rule.name}")
        return True
    
    def disable_rule(self, rule_id: str) -> bool:
        """
        Disable a safety rule.
        """
        if rule_id not in self.safety_rules:
            return False
        
        self.safety_rules[rule_id].enabled = False
        self.safety_rules[rule_id].updated_at = datetime.utcnow()
        logger.info(f"Disabled safety rule: {rule_id}")
        return True
    
    def enable_rule(self, rule_id: str) -> bool:
        """
        Enable a safety rule.
        """
        if rule_id not in self.safety_rules:
            return False
        
        self.safety_rules[rule_id].enabled = True
        self.safety_rules[rule_id].updated_at = datetime.utcnow()
        logger.info(f"Enabled safety rule: {rule_id}")
        return True