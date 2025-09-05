from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import logging
from dataclasses import dataclass, asdict
import asyncio

from .guardrails_service import GuardrailsService, ApprovalRequest, ApprovalStatus, RiskLevel
from .hitl_service import HITLService, WorkflowType, WorkflowStatus
from .safety_controls import SafetyControlsService, ActionType, ViolationSeverity
from .notification_service import NotificationService

logger = logging.getLogger(__name__)

@dataclass
class BudgetEnforcementResult:
    allowed: bool
    action_required: ActionType
    violations: List[Any]
    approval_request_id: Optional[str] = None
    workflow_id: Optional[str] = None
    risk_level: RiskLevel = RiskLevel.LOW
    message: str = ""
    recommendations: List[str] = None

    def __post_init__(self):
        if self.recommendations is None:
            self.recommendations = []

class BudgetEnforcementService:
    """
    Unified service for budget enforcement, combining guardrails, HITL workflows, and safety controls.
    """
    
    def __init__(self, notification_service: NotificationService):
        self.notification_service = notification_service
        self.guardrails_service = GuardrailsService()
        self.safety_controls = SafetyControlsService()
        self.hitl_service = HITLService(self.guardrails_service, notification_service)
        
        # Initialize approved vendors and blocked destinations
        self._initialize_default_configurations()
        
    def _initialize_default_configurations(self):
        """
        Initialize default configurations for safety controls.
        """
        # Add some default approved vendors
        approved_vendors = [
            "expedia", "booking.com", "hotels.com", "airbnb", "marriott",
            "hilton", "hyatt", "delta", "american airlines", "united",
            "lufthansa", "british airways", "emirates", "hertz", "avis",
            "enterprise", "budget", "alamo"
        ]
        
        for vendor in approved_vendors:
            self.safety_controls.add_approved_vendor(vendor)
        
        # Add some default blocked destinations (example: high-risk areas)
        blocked_destinations = [
            "afghanistan", "syria", "yemen", "somalia", "libya"
        ]
        
        for destination in blocked_destinations:
            self.safety_controls.add_blocked_destination(destination)
    
    async def evaluate_booking_request(self, user_id: str, trip_id: str, 
                                     booking_data: Dict[str, Any]) -> BudgetEnforcementResult:
        """
        Comprehensive evaluation of a booking request through all enforcement layers.
        """
        logger.info(f"Evaluating booking request for user {user_id}, trip {trip_id}")
        
        # Step 1: Safety Controls Evaluation
        safety_action, safety_violations = await self.safety_controls.evaluate_booking_request(
            user_id, trip_id, booking_data
        )
        
        # Step 2: Guardrails Evaluation
        guardrails_result = await self.guardrails_service.validate_booking_request(
            user_id, booking_data
        )
        
        # Step 3: Determine overall action and risk level
        overall_action, risk_level = self._determine_overall_action(
            safety_action, guardrails_result, safety_violations
        )
        
        # Step 4: Handle different action types
        result = BudgetEnforcementResult(
            allowed=(overall_action == ActionType.ALLOW),
            action_required=overall_action,
            violations=safety_violations,
            risk_level=risk_level
        )
        
        if overall_action == ActionType.BLOCK:
            result.message = "Booking request blocked due to policy violations"
            result.recommendations = self._generate_block_recommendations(safety_violations)
            
        elif overall_action == ActionType.REQUIRE_APPROVAL:
            # Initiate approval workflow
            approval_request = await self._initiate_approval_process(
                user_id, trip_id, booking_data, safety_violations, risk_level
            )
            result.approval_request_id = approval_request.id
            result.message = "Booking request requires approval"
            result.recommendations = self._generate_approval_recommendations(safety_violations)
            
        elif overall_action == ActionType.ESCALATE:
            # Initiate escalated workflow
            workflow = await self._initiate_escalated_workflow(
                user_id, trip_id, booking_data, safety_violations, risk_level
            )
            result.workflow_id = workflow.id
            result.message = "Booking request escalated for review"
            result.recommendations = self._generate_escalation_recommendations(safety_violations)
            
        elif overall_action == ActionType.WARN:
            result.message = "Booking allowed with warnings"
            result.recommendations = self._generate_warning_recommendations(safety_violations)
            # Record the spending for budget tracking
            await self.safety_controls.record_spending(user_id, float(booking_data.get('amount', 0)))
            
        else:  # ALLOW
            result.message = "Booking request approved"
            # Record the spending for budget tracking
            await self.safety_controls.record_spending(user_id, float(booking_data.get('amount', 0)))
        
        # Log the result
        logger.info(f"Booking evaluation result: {overall_action.value}, Risk: {risk_level.value}")
        
        return result
    
    def _determine_overall_action(self, safety_action: ActionType, guardrails_result: Any, 
                                violations: List[Any]) -> Tuple[ActionType, RiskLevel]:
        """
        Determine the overall action based on safety controls and guardrails results.
        """
        # Start with safety action
        overall_action = safety_action
        
        # Check guardrails result
        if hasattr(guardrails_result, 'requires_approval') and guardrails_result.requires_approval:
            if self.safety_controls._is_more_restrictive(ActionType.REQUIRE_APPROVAL, overall_action):
                overall_action = ActionType.REQUIRE_APPROVAL
        
        # Determine risk level based on violations
        risk_level = RiskLevel.LOW
        
        if violations:
            max_severity = max(v.severity for v in violations)
            if max_severity == ViolationSeverity.CRITICAL:
                risk_level = RiskLevel.CRITICAL
                overall_action = ActionType.BLOCK
            elif max_severity == ViolationSeverity.HIGH:
                risk_level = RiskLevel.HIGH
                if overall_action in [ActionType.ALLOW, ActionType.WARN]:
                    overall_action = ActionType.REQUIRE_APPROVAL
            elif max_severity == ViolationSeverity.MEDIUM:
                risk_level = RiskLevel.MEDIUM
            else:
                risk_level = RiskLevel.LOW
        
        return overall_action, risk_level
    
    async def _initiate_approval_process(self, user_id: str, trip_id: str, 
                                       booking_data: Dict[str, Any], violations: List[Any],
                                       risk_level: RiskLevel) -> ApprovalRequest:
        """
        Initiate the approval process for a booking request.
        """
        # Create approval request through guardrails service
        approval_request = await self.guardrails_service.create_approval_request(
            user_id=user_id,
            request_type="booking_approval",
            data={
                **booking_data,
                'trip_id': trip_id,
                'violations': [asdict(v) for v in violations],
                'risk_level': risk_level.value
            },
            risk_level=risk_level
        )
        
        # Also initiate HITL workflow
        workflow_data = {
            'approval_request_id': approval_request.id,
            'amount': booking_data.get('amount', 0),
            'destination': booking_data.get('destination', ''),
            'vendor': booking_data.get('vendor', ''),
            'violations_count': len(violations),
            'risk_level': risk_level.value
        }
        
        priority = "urgent" if risk_level == RiskLevel.HIGH else "normal"
        
        await self.hitl_service.initiate_workflow(
            WorkflowType.BOOKING_APPROVAL,
            trip_id,
            user_id,
            workflow_data,
            priority
        )
        
        return approval_request
    
    async def _initiate_escalated_workflow(self, user_id: str, trip_id: str, 
                                         booking_data: Dict[str, Any], violations: List[Any],
                                         risk_level: RiskLevel):
        """
        Initiate an escalated workflow for high-risk bookings.
        """
        workflow_data = {
            'amount': booking_data.get('amount', 0),
            'destination': booking_data.get('destination', ''),
            'vendor': booking_data.get('vendor', ''),
            'violations_count': len(violations),
            'risk_level': risk_level.value,
            'escalation_reason': 'High-risk booking detected'
        }
        
        workflow = await self.hitl_service.initiate_workflow(
            WorkflowType.BOOKING_APPROVAL,
            trip_id,
            user_id,
            workflow_data,
            "urgent"
        )
        
        return workflow
    
    def _generate_block_recommendations(self, violations: List[Any]) -> List[str]:
        """
        Generate recommendations for blocked bookings.
        """
        recommendations = []
        
        for violation in violations:
            if "budget limit" in violation.description.lower():
                recommendations.append("Consider reducing the booking amount or request a budget increase")
            elif "restricted destination" in violation.description.lower():
                recommendations.append("Choose an alternative destination that is not restricted")
            elif "non-approved vendor" in violation.description.lower():
                recommendations.append("Select a vendor from the approved vendor list")
            elif "business hours" in violation.description.lower():
                recommendations.append("Submit the booking request during business hours or reduce the amount")
        
        if not recommendations:
            recommendations.append("Please review your booking details and ensure compliance with company policies")
        
        return recommendations
    
    def _generate_approval_recommendations(self, violations: List[Any]) -> List[str]:
        """
        Generate recommendations for bookings requiring approval.
        """
        recommendations = [
            "Your booking request has been submitted for approval",
            "You will receive a notification once the approval decision is made"
        ]
        
        for violation in violations:
            if "high-value" in violation.description.lower():
                recommendations.append("High-value bookings require manager approval for budget control")
            elif "spending velocity" in violation.description.lower():
                recommendations.append("Multiple recent bookings detected - approval required for verification")
        
        return recommendations
    
    def _generate_escalation_recommendations(self, violations: List[Any]) -> List[str]:
        """
        Generate recommendations for escalated bookings.
        """
        return [
            "Your booking request has been escalated for senior management review",
            "This typically occurs for high-risk or high-value transactions",
            "You will be contacted directly regarding the approval decision"
        ]
    
    def _generate_warning_recommendations(self, violations: List[Any]) -> List[str]:
        """
        Generate recommendations for bookings with warnings.
        """
        recommendations = ["Your booking has been approved with the following considerations:"]
        
        for violation in violations:
            if "spending velocity" in violation.description.lower():
                recommendations.append("You have made several bookings recently - please ensure they are all necessary")
            elif "budget" in violation.description.lower():
                recommendations.append("You are approaching your budget limit - monitor future spending")
        
        return recommendations
    
    async def approve_booking(self, approval_request_id: str, approver_id: str, 
                            comments: Optional[str] = None) -> bool:
        """
        Approve a booking request.
        """
        # Approve through guardrails service
        success = await self.guardrails_service.approve_request(approval_request_id, approver_id, comments)
        
        if success:
            # Find and approve corresponding HITL workflow
            approval_request = self.guardrails_service.get_approval_request(approval_request_id)
            if approval_request:
                # Find workflow by approval request ID
                for workflow in self.hitl_service.active_workflows.values():
                    if workflow.data.get('approval_request_id') == approval_request_id:
                        await self.hitl_service.approve_step(workflow.id, approver_id, comments)
                        break
                
                # Record spending for approved booking
                booking_data = approval_request.data
                if 'amount' in booking_data:
                    await self.safety_controls.record_spending(
                        approval_request.user_id, 
                        float(booking_data['amount'])
                    )
        
        return success
    
    async def reject_booking(self, approval_request_id: str, rejector_id: str, reason: str) -> bool:
        """
        Reject a booking request.
        """
        # Reject through guardrails service
        success = await self.guardrails_service.reject_request(approval_request_id, rejector_id, reason)
        
        if success:
            # Find and reject corresponding HITL workflow
            approval_request = self.guardrails_service.get_approval_request(approval_request_id)
            if approval_request:
                for workflow in self.hitl_service.active_workflows.values():
                    if workflow.data.get('approval_request_id') == approval_request_id:
                        await self.hitl_service.reject_step(workflow.id, rejector_id, reason)
                        break
        
        return success
    
    async def request_budget_override(self, user_id: str, trip_id: str, 
                                    current_limit: float, requested_limit: float, 
                                    justification: str) -> str:
        """
        Request a budget override through HITL workflow.
        """
        workflow_data = {
            'current_limit': current_limit,
            'requested_limit': requested_limit,
            'justification': justification,
            'override_amount': requested_limit - current_limit
        }
        
        workflow = await self.hitl_service.initiate_workflow(
            WorkflowType.BUDGET_OVERRIDE,
            trip_id,
            user_id,
            workflow_data,
            "normal"
        )
        
        return workflow.id
    
    async def update_user_budget_limits(self, user_id: str, **limits):
        """
        Update budget limits for a user.
        """
        await self.safety_controls.update_budget_limits(user_id, **limits)
    
    def get_user_spending_summary(self, user_id: str) -> Dict[str, Any]:
        """
        Get spending summary for a user.
        """
        budget_enforcement = self.safety_controls._get_or_create_budget_enforcement(user_id)
        
        return {
            'daily': {
                'spent': budget_enforcement.current_daily_spend,
                'limit': budget_enforcement.daily_limit,
                'remaining': budget_enforcement.daily_limit - budget_enforcement.current_daily_spend,
                'percentage_used': (budget_enforcement.current_daily_spend / budget_enforcement.daily_limit) * 100
            },
            'weekly': {
                'spent': budget_enforcement.current_weekly_spend,
                'limit': budget_enforcement.weekly_limit,
                'remaining': budget_enforcement.weekly_limit - budget_enforcement.current_weekly_spend,
                'percentage_used': (budget_enforcement.current_weekly_spend / budget_enforcement.weekly_limit) * 100
            },
            'monthly': {
                'spent': budget_enforcement.current_monthly_spend,
                'limit': budget_enforcement.monthly_limit,
                'remaining': budget_enforcement.monthly_limit - budget_enforcement.current_monthly_spend,
                'percentage_used': (budget_enforcement.current_monthly_spend / budget_enforcement.monthly_limit) * 100
            },
            'annual': {
                'spent': budget_enforcement.current_annual_spend,
                'limit': budget_enforcement.annual_limit,
                'remaining': budget_enforcement.annual_limit - budget_enforcement.current_annual_spend,
                'percentage_used': (budget_enforcement.current_annual_spend / budget_enforcement.annual_limit) * 100
            }
        }
    
    def get_pending_approvals(self, approver_id: str) -> List[Dict[str, Any]]:
        """
        Get pending approval requests for an approver.
        """
        # Get from guardrails service
        guardrails_approvals = self.guardrails_service.get_pending_approvals(approver_id)
        
        # Get from HITL service
        hitl_workflows = self.hitl_service.get_pending_workflows(approver_id)
        
        # Combine and format
        pending_approvals = []
        
        for approval in guardrails_approvals:
            pending_approvals.append({
                'id': approval.id,
                'type': 'approval_request',
                'user_id': approval.user_id,
                'request_type': approval.request_type,
                'risk_level': approval.risk_level.value,
                'created_at': approval.created_at.isoformat(),
                'data': approval.data
            })
        
        for workflow in hitl_workflows:
            pending_approvals.append({
                'id': workflow.id,
                'type': 'workflow',
                'user_id': workflow.user_id,
                'workflow_type': workflow.workflow_type.value,
                'priority': workflow.priority,
                'created_at': workflow.created_at.isoformat(),
                'current_step': workflow.current_step,
                'data': workflow.data
            })
        
        return sorted(pending_approvals, key=lambda x: x['created_at'], reverse=True)
    
    def get_violation_dashboard(self, days: int = 30) -> Dict[str, Any]:
        """
        Get violation dashboard data.
        """
        return self.safety_controls.get_violation_summary(days)
    
    async def add_safety_rule(self, name: str, description: str, control_type: str,
                            conditions: Dict[str, Any], action: str, severity: str) -> str:
        """
        Add a custom safety rule.
        """
        from .safety_controls import ControlType, ActionType, ViolationSeverity
        
        # Convert string enums to actual enums
        control_type_enum = ControlType(control_type)
        action_enum = ActionType(action)
        severity_enum = ViolationSeverity(severity)
        
        rule = await self.safety_controls.create_custom_rule(
            name, description, control_type_enum, conditions, action_enum, severity_enum
        )
        
        return rule.id
    
    def get_system_health(self) -> Dict[str, Any]:
        """
        Get system health status.
        """
        return {
            'active_workflows': len(self.hitl_service.active_workflows),
            'pending_approvals': len([r for r in self.guardrails_service.approval_requests.values() 
                                    if r.status == ApprovalStatus.PENDING]),
            'safety_rules_enabled': len([r for r in self.safety_controls.safety_rules.values() if r.enabled]),
            'total_violations_today': len(self.safety_controls.get_user_violations('all', 1)),
            'system_status': 'healthy'
        }