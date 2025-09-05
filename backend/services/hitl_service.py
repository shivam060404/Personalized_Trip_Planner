from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from enum import Enum
import logging
import asyncio
from dataclasses import dataclass, asdict
import json

from .guardrails_service import GuardrailsService, ApprovalRequest, ApprovalStatus, RiskLevel
from .notification_service import NotificationService
from database.models import User, Trip

logger = logging.getLogger(__name__)

class WorkflowType(Enum):
    BOOKING_APPROVAL = "booking_approval"
    BUDGET_OVERRIDE = "budget_override"
    ITINERARY_CHANGE = "itinerary_change"
    EMERGENCY_BOOKING = "emergency_booking"
    REFUND_REQUEST = "refund_request"

class WorkflowStatus(Enum):
    INITIATED = "initiated"
    PENDING_REVIEW = "pending_review"
    IN_PROGRESS = "in_progress"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

@dataclass
class WorkflowStep:
    id: str
    name: str
    description: str
    required_role: str
    timeout_hours: int
    auto_escalate: bool = True
    conditions: Optional[Dict] = None

@dataclass
class WorkflowInstance:
    id: str
    workflow_type: WorkflowType
    trip_id: str
    user_id: str
    status: WorkflowStatus
    current_step: int
    steps: List[WorkflowStep]
    data: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    assigned_to: Optional[str] = None
    priority: str = "normal"
    deadline: Optional[datetime] = None
    history: List[Dict] = None

    def __post_init__(self):
        if self.history is None:
            self.history = []

class HITLService:
    """
    Human-in-the-Loop service for managing approval workflows and human oversight.
    """
    
    def __init__(self, guardrails_service: GuardrailsService, notification_service: NotificationService):
        self.guardrails_service = guardrails_service
        self.notification_service = notification_service
        self.active_workflows: Dict[str, WorkflowInstance] = {}
        self.workflow_templates = self._initialize_workflow_templates()
        
    def _initialize_workflow_templates(self) -> Dict[WorkflowType, List[WorkflowStep]]:
        """
        Initialize predefined workflow templates.
        """
        return {
            WorkflowType.BOOKING_APPROVAL: [
                WorkflowStep(
                    id="initial_review",
                    name="Initial Review",
                    description="Review booking request for compliance",
                    required_role="supervisor",
                    timeout_hours=4
                ),
                WorkflowStep(
                    id="manager_approval",
                    name="Manager Approval",
                    description="Manager approval for high-value bookings",
                    required_role="manager",
                    timeout_hours=8,
                    conditions={"min_amount": 1000}
                ),
                WorkflowStep(
                    id="final_approval",
                    name="Final Approval",
                    description="Final approval and booking execution",
                    required_role="admin",
                    timeout_hours=2,
                    conditions={"min_amount": 5000}
                )
            ],
            WorkflowType.BUDGET_OVERRIDE: [
                WorkflowStep(
                    id="justification_review",
                    name="Justification Review",
                    description="Review budget override justification",
                    required_role="manager",
                    timeout_hours=6
                ),
                WorkflowStep(
                    id="finance_approval",
                    name="Finance Approval",
                    description="Finance team approval for budget changes",
                    required_role="finance_manager",
                    timeout_hours=12
                )
            ],
            WorkflowType.EMERGENCY_BOOKING: [
                WorkflowStep(
                    id="emergency_review",
                    name="Emergency Review",
                    description="Rapid review for emergency bookings",
                    required_role="on_call_manager",
                    timeout_hours=1
                )
            ]
        }
    
    async def initiate_workflow(self, workflow_type: WorkflowType, trip_id: str, user_id: str, 
                               data: Dict[str, Any], priority: str = "normal") -> WorkflowInstance:
        """
        Initiate a new HITL workflow.
        """
        import uuid
        
        workflow_id = str(uuid.uuid4())
        steps = self.workflow_templates.get(workflow_type, [])
        
        # Filter steps based on conditions
        applicable_steps = self._filter_applicable_steps(steps, data)
        
        # Set deadline based on priority
        deadline = self._calculate_deadline(priority, applicable_steps)
        
        workflow = WorkflowInstance(
            id=workflow_id,
            workflow_type=workflow_type,
            trip_id=trip_id,
            user_id=user_id,
            status=WorkflowStatus.INITIATED,
            current_step=0,
            steps=applicable_steps,
            data=data,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            priority=priority,
            deadline=deadline
        )
        
        self.active_workflows[workflow_id] = workflow
        
        # Add to history
        workflow.history.append({
            'timestamp': datetime.utcnow().isoformat(),
            'action': 'workflow_initiated',
            'user_id': user_id,
            'details': f"Workflow {workflow_type.value} initiated"
        })
        
        # Start the workflow
        await self._advance_workflow(workflow)
        
        logger.info(f"Initiated workflow {workflow_id} of type {workflow_type.value}")
        return workflow
    
    def _filter_applicable_steps(self, steps: List[WorkflowStep], data: Dict[str, Any]) -> List[WorkflowStep]:
        """
        Filter workflow steps based on conditions and data.
        """
        applicable_steps = []
        
        for step in steps:
            if step.conditions:
                # Check if conditions are met
                if 'min_amount' in step.conditions:
                    booking_amount = float(data.get('amount', 0))
                    if booking_amount < step.conditions['min_amount']:
                        continue
                
                # Add more condition checks as needed
            
            applicable_steps.append(step)
        
        return applicable_steps
    
    def _calculate_deadline(self, priority: str, steps: List[WorkflowStep]) -> datetime:
        """
        Calculate workflow deadline based on priority and steps.
        """
        total_hours = sum(step.timeout_hours for step in steps)
        
        # Adjust based on priority
        if priority == "urgent":
            total_hours = max(1, total_hours // 2)
        elif priority == "low":
            total_hours = total_hours * 2
        
        return datetime.utcnow() + timedelta(hours=total_hours)
    
    async def _advance_workflow(self, workflow: WorkflowInstance):
        """
        Advance workflow to the next step.
        """
        if workflow.current_step >= len(workflow.steps):
            await self._complete_workflow(workflow)
            return
        
        current_step = workflow.steps[workflow.current_step]
        workflow.status = WorkflowStatus.PENDING_REVIEW
        workflow.updated_at = datetime.utcnow()
        
        # Assign to appropriate reviewer
        assignee = await self._find_assignee(current_step.required_role)
        workflow.assigned_to = assignee
        
        # Send notification to assignee
        await self._notify_assignee(workflow, current_step, assignee)
        
        # Schedule timeout check
        asyncio.create_task(self._schedule_timeout_check(workflow.id, current_step.timeout_hours))
        
        logger.info(f"Advanced workflow {workflow.id} to step {workflow.current_step}: {current_step.name}")
    
    async def _notify_assignee(self, workflow: WorkflowInstance, step: WorkflowStep, assignee: str):
        """
        Notify the assigned reviewer about the pending workflow.
        """
        notification_data = {
            'workflow_id': workflow.id,
            'workflow_type': workflow.workflow_type.value,
            'step_name': step.name,
            'priority': workflow.priority,
            'deadline': workflow.deadline.isoformat() if workflow.deadline else None,
            'trip_id': workflow.trip_id
        }
        
        title = f"Workflow Review Required: {step.name}"
        message = f"{step.description} (Priority: {workflow.priority})"
        
        await self.notification_service.send_notification(
            user_id=assignee,
            title=title,
            message=message,
            data=notification_data
        )
    
    async def _schedule_timeout_check(self, workflow_id: str, timeout_hours: int):
        """
        Schedule a timeout check for the current workflow step.
        """
        await asyncio.sleep(timeout_hours * 3600)  # Convert to seconds
        
        if workflow_id in self.active_workflows:
            workflow = self.active_workflows[workflow_id]
            if workflow.status == WorkflowStatus.PENDING_REVIEW:
                await self._handle_timeout(workflow)
    
    async def _handle_timeout(self, workflow: WorkflowInstance):
        """
        Handle workflow step timeout.
        """
        current_step = workflow.steps[workflow.current_step]
        
        workflow.history.append({
            'timestamp': datetime.utcnow().isoformat(),
            'action': 'step_timeout',
            'step_name': current_step.name,
            'assigned_to': workflow.assigned_to,
            'details': f"Step {current_step.name} timed out after {current_step.timeout_hours} hours"
        })
        
        if current_step.auto_escalate:
            await self._escalate_workflow(workflow)
        else:
            # Mark as failed or take other action
            workflow.status = WorkflowStatus.REJECTED
            workflow.updated_at = datetime.utcnow()
            
            await self._notify_timeout(workflow)
        
        logger.warning(f"Workflow {workflow.id} step {current_step.name} timed out")
    
    async def _escalate_workflow(self, workflow: WorkflowInstance):
        """
        Escalate workflow to higher authority.
        """
        workflow.status = WorkflowStatus.ESCALATED
        workflow.priority = "urgent"
        workflow.updated_at = datetime.utcnow()
        
        # Find escalation assignee (higher role)
        current_step = workflow.steps[workflow.current_step]
        escalation_assignee = await self._find_escalation_assignee(current_step.required_role)
        workflow.assigned_to = escalation_assignee
        
        workflow.history.append({
            'timestamp': datetime.utcnow().isoformat(),
            'action': 'workflow_escalated',
            'escalated_to': escalation_assignee,
            'details': f"Workflow escalated due to timeout"
        })
        
        # Notify escalation assignee
        await self.notification_service.send_notification(
            user_id=escalation_assignee,
            title="ESCALATED: Workflow Review Required",
            message=f"Escalated workflow requires immediate attention",
            data={
                'workflow_id': workflow.id,
                'escalated': True,
                'original_assignee': workflow.assigned_to
            }
        )
        
        logger.info(f"Escalated workflow {workflow.id} to {escalation_assignee}")
    
    async def approve_step(self, workflow_id: str, approver_id: str, comments: Optional[str] = None) -> bool:
        """
        Approve the current workflow step.
        """
        if workflow_id not in self.active_workflows:
            return False
        
        workflow = self.active_workflows[workflow_id]
        
        if workflow.status not in [WorkflowStatus.PENDING_REVIEW, WorkflowStatus.ESCALATED]:
            return False
        
        current_step = workflow.steps[workflow.current_step]
        
        workflow.history.append({
            'timestamp': datetime.utcnow().isoformat(),
            'action': 'step_approved',
            'approver_id': approver_id,
            'step_name': current_step.name,
            'comments': comments,
            'details': f"Step {current_step.name} approved by {approver_id}"
        })
        
        # Move to next step
        workflow.current_step += 1
        workflow.status = WorkflowStatus.IN_PROGRESS
        workflow.updated_at = datetime.utcnow()
        
        await self._advance_workflow(workflow)
        
        logger.info(f"Approved step {current_step.name} in workflow {workflow_id} by {approver_id}")
        return True
    
    async def reject_step(self, workflow_id: str, rejector_id: str, reason: str) -> bool:
        """
        Reject the current workflow step.
        """
        if workflow_id not in self.active_workflows:
            return False
        
        workflow = self.active_workflows[workflow_id]
        
        if workflow.status not in [WorkflowStatus.PENDING_REVIEW, WorkflowStatus.ESCALATED]:
            return False
        
        current_step = workflow.steps[workflow.current_step]
        
        workflow.status = WorkflowStatus.REJECTED
        workflow.updated_at = datetime.utcnow()
        
        workflow.history.append({
            'timestamp': datetime.utcnow().isoformat(),
            'action': 'workflow_rejected',
            'rejector_id': rejector_id,
            'step_name': current_step.name,
            'reason': reason,
            'details': f"Workflow rejected at step {current_step.name} by {rejector_id}"
        })
        
        # Notify original user
        await self.notification_service.send_notification(
            user_id=workflow.user_id,
            title="Workflow Rejected",
            message=f"Your {workflow.workflow_type.value} request was rejected: {reason}",
            data={
                'workflow_id': workflow_id,
                'status': 'rejected',
                'reason': reason
            }
        )
        
        logger.info(f"Rejected workflow {workflow_id} by {rejector_id}: {reason}")
        return True
    
    async def _complete_workflow(self, workflow: WorkflowInstance):
        """
        Complete the workflow and execute final actions.
        """
        workflow.status = WorkflowStatus.COMPLETED
        workflow.updated_at = datetime.utcnow()
        
        workflow.history.append({
            'timestamp': datetime.utcnow().isoformat(),
            'action': 'workflow_completed',
            'details': f"Workflow {workflow.workflow_type.value} completed successfully"
        })
        
        # Execute workflow-specific completion actions
        await self._execute_completion_actions(workflow)
        
        # Notify original user
        await self.notification_service.send_notification(
            user_id=workflow.user_id,
            title="Request Approved",
            message=f"Your {workflow.workflow_type.value} request has been approved and processed",
            data={
                'workflow_id': workflow.id,
                'status': 'completed'
            }
        )
        
        logger.info(f"Completed workflow {workflow.id}")
    
    async def _execute_completion_actions(self, workflow: WorkflowInstance):
        """
        Execute actions specific to the workflow type upon completion.
        """
        if workflow.workflow_type == WorkflowType.BOOKING_APPROVAL:
            # Execute the booking
            await self._execute_approved_booking(workflow)
        elif workflow.workflow_type == WorkflowType.BUDGET_OVERRIDE:
            # Update budget limits
            await self._execute_budget_override(workflow)
        # Add more workflow-specific actions as needed
    
    async def _execute_approved_booking(self, workflow: WorkflowInstance):
        """
        Execute an approved booking.
        """
        # This would integrate with the booking service
        booking_data = workflow.data
        logger.info(f"Executing approved booking for workflow {workflow.id}: {booking_data}")
        # Implementation would call booking service
    
    async def _execute_budget_override(self, workflow: WorkflowInstance):
        """
        Execute an approved budget override.
        """
        override_data = workflow.data
        logger.info(f"Executing budget override for workflow {workflow.id}: {override_data}")
        # Implementation would update budget limits
    
    async def _find_assignee(self, required_role: str) -> str:
        """
        Find an appropriate assignee for the given role.
        """
        # This would query user database for users with the required role
        # For now, return mock assignees
        role_assignees = {
            'supervisor': 'supervisor1',
            'manager': 'manager1',
            'admin': 'admin1',
            'finance_manager': 'finance1',
            'on_call_manager': 'oncall1'
        }
        return role_assignees.get(required_role, 'admin1')
    
    async def _find_escalation_assignee(self, current_role: str) -> str:
        """
        Find an escalation assignee (higher authority).
        """
        escalation_map = {
            'supervisor': 'manager',
            'manager': 'admin',
            'admin': 'senior_admin',
            'finance_manager': 'cfo'
        }
        escalation_role = escalation_map.get(current_role, 'admin')
        return await self._find_assignee(escalation_role)
    
    async def _notify_timeout(self, workflow: WorkflowInstance):
        """
        Notify relevant parties about workflow timeout.
        """
        await self.notification_service.send_notification(
            user_id=workflow.user_id,
            title="Request Timed Out",
            message=f"Your {workflow.workflow_type.value} request has timed out",
            data={
                'workflow_id': workflow.id,
                'status': 'timeout'
            }
        )
    
    def get_pending_workflows(self, assignee_id: str) -> List[WorkflowInstance]:
        """
        Get pending workflows assigned to a specific user.
        """
        pending = []
        for workflow in self.active_workflows.values():
            if (workflow.assigned_to == assignee_id and 
                workflow.status in [WorkflowStatus.PENDING_REVIEW, WorkflowStatus.ESCALATED]):
                pending.append(workflow)
        
        return sorted(pending, key=lambda w: (w.priority == 'urgent', w.created_at))
    
    def get_workflow_status(self, workflow_id: str) -> Optional[WorkflowInstance]:
        """
        Get the status of a specific workflow.
        """
        return self.active_workflows.get(workflow_id)
    
    async def cancel_workflow(self, workflow_id: str, canceller_id: str, reason: str) -> bool:
        """
        Cancel an active workflow.
        """
        if workflow_id not in self.active_workflows:
            return False
        
        workflow = self.active_workflows[workflow_id]
        workflow.status = WorkflowStatus.CANCELLED
        workflow.updated_at = datetime.utcnow()
        
        workflow.history.append({
            'timestamp': datetime.utcnow().isoformat(),
            'action': 'workflow_cancelled',
            'canceller_id': canceller_id,
            'reason': reason,
            'details': f"Workflow cancelled by {canceller_id}"
        })
        
        logger.info(f"Cancelled workflow {workflow_id} by {canceller_id}: {reason}")
        return True