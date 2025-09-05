import os
import json
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, asdict
from enum import Enum
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

try:
    import aiosmtplib
except ImportError:
    aiosmtplib = None
    logging.warning("aiosmtplib not installed. Email service will use mock mode.")

from .twilio_service import TwilioService

logger = logging.getLogger(__name__)

class NotificationChannel(Enum):
    """Notification channel enumeration"""
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    VOICE = "voice"
    WEBHOOK = "webhook"

class NotificationPriority(Enum):
    """Notification priority enumeration"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"

class NotificationStatus(Enum):
    """Notification status enumeration"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class NotificationRecipient:
    """Notification recipient data structure"""
    user_id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    push_token: Optional[str] = None
    preferred_channels: List[NotificationChannel] = None
    timezone: str = "UTC"
    quiet_hours_start: Optional[str] = None  # HH:MM format
    quiet_hours_end: Optional[str] = None    # HH:MM format
    language: str = "en"

@dataclass
class NotificationTemplate:
    """Notification template data structure"""
    id: str
    name: str
    subject: str
    body: str
    html_body: Optional[str] = None
    variables: List[str] = None
    channels: List[NotificationChannel] = None
    priority: NotificationPriority = NotificationPriority.NORMAL
    category: str = "general"
    created_at: datetime = None
    updated_at: datetime = None

@dataclass
class NotificationRequest:
    """Notification request data structure"""
    id: str
    template_id: str
    recipients: List[NotificationRecipient]
    variables: Dict[str, Any] = None
    channels: List[NotificationChannel] = None
    priority: NotificationPriority = NotificationPriority.NORMAL
    scheduled_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    retry_count: int = 0
    max_retries: int = 3
    metadata: Dict[str, Any] = None
    created_at: datetime = None

@dataclass
class NotificationResult:
    """Notification result data structure"""
    notification_id: str
    recipient_id: str
    channel: NotificationChannel
    status: NotificationStatus
    message_id: Optional[str] = None
    error_message: Optional[str] = None
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    cost: Optional[float] = None
    metadata: Dict[str, Any] = None

class NotificationService:
    """Unified notification service for email, SMS, push, and voice notifications"""
    
    def __init__(self):
        # Email configuration
        self.smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = os.getenv("SMTP_USERNAME")
        self.smtp_password = os.getenv("SMTP_PASSWORD")
        self.from_email = os.getenv("FROM_EMAIL", self.smtp_username)
        
        # Push notification configuration
        self.fcm_server_key = os.getenv("FCM_SERVER_KEY")
        self.apns_key_id = os.getenv("APNS_KEY_ID")
        self.apns_team_id = os.getenv("APNS_TEAM_ID")
        self.apns_bundle_id = os.getenv("APNS_BUNDLE_ID")
        
        # Initialize services
        self.twilio_service = TwilioService()
        
        # Mock mode flags
        self.email_mock_mode = not (self.smtp_username and self.smtp_password)
        self.push_mock_mode = not (self.fcm_server_key or self.apns_key_id)
        
        if self.email_mock_mode:
            logger.warning("Email credentials not found. Email service will use mock mode.")
        if self.push_mock_mode:
            logger.warning("Push notification credentials not found. Push service will use mock mode.")
    
    async def send_notification(self, request: NotificationRequest) -> List[NotificationResult]:
        """Send notification to multiple recipients across multiple channels"""
        results = []
        
        try:
            # Get template
            template = self._get_template(request.template_id)
            if not template:
                error_result = NotificationResult(
                    notification_id=request.id,
                    recipient_id="unknown",
                    channel=NotificationChannel.EMAIL,
                    status=NotificationStatus.FAILED,
                    error_message=f"Template {request.template_id} not found"
                )
                return [error_result]
            
            # Determine channels to use
            channels = request.channels or template.channels or [NotificationChannel.EMAIL]
            
            # Process each recipient
            for recipient in request.recipients:
                # Check quiet hours
                if self._is_quiet_hours(recipient):
                    if request.priority not in [NotificationPriority.HIGH, NotificationPriority.URGENT]:
                        # Schedule for later
                        continue
                
                # Filter channels based on recipient preferences and availability
                available_channels = self._get_available_channels(recipient, channels)
                
                # Send to each channel
                for channel in available_channels:
                    try:
                        result = await self._send_single_notification(
                            request, template, recipient, channel
                        )
                        results.append(result)
                        
                        # If high priority and one channel succeeds, continue to next recipient
                        if (request.priority in [NotificationPriority.HIGH, NotificationPriority.URGENT] 
                            and result.status == NotificationStatus.SENT):
                            break
                            
                    except Exception as e:
                        logger.error(f"Failed to send {channel.value} notification to {recipient.user_id}: {str(e)}")
                        error_result = NotificationResult(
                            notification_id=request.id,
                            recipient_id=recipient.user_id,
                            channel=channel,
                            status=NotificationStatus.FAILED,
                            error_message=str(e),
                            sent_at=datetime.now()
                        )
                        results.append(error_result)
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to send notification {request.id}: {str(e)}")
            error_result = NotificationResult(
                notification_id=request.id,
                recipient_id="unknown",
                channel=NotificationChannel.EMAIL,
                status=NotificationStatus.FAILED,
                error_message=str(e)
            )
            return [error_result]
    
    async def _send_single_notification(self, 
                                      request: NotificationRequest,
                                      template: NotificationTemplate,
                                      recipient: NotificationRecipient,
                                      channel: NotificationChannel) -> NotificationResult:
        """Send notification to a single recipient via a single channel"""
        
        # Render template with variables
        subject = self._render_template(template.subject, request.variables or {})
        body = self._render_template(template.body, request.variables or {})
        html_body = self._render_template(template.html_body or "", request.variables or {}) if template.html_body else None
        
        if channel == NotificationChannel.EMAIL:
            return await self._send_email(request.id, recipient, subject, body, html_body)
        elif channel == NotificationChannel.SMS:
            return await self._send_sms(request.id, recipient, body)
        elif channel == NotificationChannel.PUSH:
            return await self._send_push(request.id, recipient, subject, body)
        elif channel == NotificationChannel.VOICE:
            return await self._send_voice(request.id, recipient, body)
        elif channel == NotificationChannel.WEBHOOK:
            return await self._send_webhook(request.id, recipient, subject, body, request.variables)
        else:
            raise ValueError(f"Unsupported notification channel: {channel}")
    
    async def _send_email(self, 
                         notification_id: str,
                         recipient: NotificationRecipient,
                         subject: str,
                         body: str,
                         html_body: str = None) -> NotificationResult:
        """Send email notification"""
        try:
            if self.email_mock_mode or not recipient.email:
                return self._mock_email_result(notification_id, recipient, subject)
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.from_email
            msg['To'] = recipient.email
            
            # Add text part
            text_part = MIMEText(body, 'plain')
            msg.attach(text_part)
            
            # Add HTML part if provided
            if html_body:
                html_part = MIMEText(html_body, 'html')
                msg.attach(html_part)
            
            if aiosmtplib:
                # Use async SMTP
                await aiosmtplib.send(
                    msg,
                    hostname=self.smtp_host,
                    port=self.smtp_port,
                    start_tls=True,
                    username=self.smtp_username,
                    password=self.smtp_password
                )
            else:
                # Use sync SMTP
                with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                    server.starttls()
                    server.login(self.smtp_username, self.smtp_password)
                    server.send_message(msg)
            
            return NotificationResult(
                notification_id=notification_id,
                recipient_id=recipient.user_id,
                channel=NotificationChannel.EMAIL,
                status=NotificationStatus.SENT,
                message_id=f"email_{notification_id}_{recipient.user_id}",
                sent_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Failed to send email to {recipient.email}: {str(e)}")
            return NotificationResult(
                notification_id=notification_id,
                recipient_id=recipient.user_id,
                channel=NotificationChannel.EMAIL,
                status=NotificationStatus.FAILED,
                error_message=str(e),
                sent_at=datetime.now()
            )
    
    async def _send_sms(self, 
                       notification_id: str,
                       recipient: NotificationRecipient,
                       body: str) -> NotificationResult:
        """Send SMS notification"""
        try:
            if not recipient.phone:
                return NotificationResult(
                    notification_id=notification_id,
                    recipient_id=recipient.user_id,
                    channel=NotificationChannel.SMS,
                    status=NotificationStatus.FAILED,
                    error_message="No phone number provided",
                    sent_at=datetime.now()
                )
            
            sms_result = await self.twilio_service.send_sms(
                to=recipient.phone,
                body=body
            )
            
            return NotificationResult(
                notification_id=notification_id,
                recipient_id=recipient.user_id,
                channel=NotificationChannel.SMS,
                status=NotificationStatus.SENT,
                message_id=sms_result.sid,
                sent_at=datetime.now(),
                cost=float(sms_result.price) if sms_result.price else None
            )
            
        except Exception as e:
            logger.error(f"Failed to send SMS to {recipient.phone}: {str(e)}")
            return NotificationResult(
                notification_id=notification_id,
                recipient_id=recipient.user_id,
                channel=NotificationChannel.SMS,
                status=NotificationStatus.FAILED,
                error_message=str(e),
                sent_at=datetime.now()
            )
    
    async def _send_push(self, 
                        notification_id: str,
                        recipient: NotificationRecipient,
                        title: str,
                        body: str) -> NotificationResult:
        """Send push notification"""
        try:
            if self.push_mock_mode or not recipient.push_token:
                return self._mock_push_result(notification_id, recipient, title)
            
            # This would integrate with FCM/APNS in a real implementation
            # For now, return mock result
            return self._mock_push_result(notification_id, recipient, title)
            
        except Exception as e:
            logger.error(f"Failed to send push notification to {recipient.user_id}: {str(e)}")
            return NotificationResult(
                notification_id=notification_id,
                recipient_id=recipient.user_id,
                channel=NotificationChannel.PUSH,
                status=NotificationStatus.FAILED,
                error_message=str(e),
                sent_at=datetime.now()
            )
    
    async def _send_voice(self, 
                         notification_id: str,
                         recipient: NotificationRecipient,
                         message: str) -> NotificationResult:
        """Send voice notification"""
        try:
            if not recipient.phone:
                return NotificationResult(
                    notification_id=notification_id,
                    recipient_id=recipient.user_id,
                    channel=NotificationChannel.VOICE,
                    status=NotificationStatus.FAILED,
                    error_message="No phone number provided",
                    sent_at=datetime.now()
                )
            
            # Create TwiML for voice message
            twiml = f'<Response><Say voice="alice">{message}</Say></Response>'
            
            call_result = await self.twilio_service.make_call(
                to=recipient.phone,
                twiml=twiml
            )
            
            return NotificationResult(
                notification_id=notification_id,
                recipient_id=recipient.user_id,
                channel=NotificationChannel.VOICE,
                status=NotificationStatus.SENT,
                message_id=call_result.sid,
                sent_at=datetime.now(),
                cost=float(call_result.price) if call_result.price else None
            )
            
        except Exception as e:
            logger.error(f"Failed to send voice notification to {recipient.phone}: {str(e)}")
            return NotificationResult(
                notification_id=notification_id,
                recipient_id=recipient.user_id,
                channel=NotificationChannel.VOICE,
                status=NotificationStatus.FAILED,
                error_message=str(e),
                sent_at=datetime.now()
            )
    
    async def _send_webhook(self, 
                           notification_id: str,
                           recipient: NotificationRecipient,
                           title: str,
                           body: str,
                           variables: Dict[str, Any] = None) -> NotificationResult:
        """Send webhook notification"""
        try:
            # This would send HTTP POST to a webhook URL in a real implementation
            # For now, return mock result
            return NotificationResult(
                notification_id=notification_id,
                recipient_id=recipient.user_id,
                channel=NotificationChannel.WEBHOOK,
                status=NotificationStatus.SENT,
                message_id=f"webhook_{notification_id}_{recipient.user_id}",
                sent_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Failed to send webhook notification to {recipient.user_id}: {str(e)}")
            return NotificationResult(
                notification_id=notification_id,
                recipient_id=recipient.user_id,
                channel=NotificationChannel.WEBHOOK,
                status=NotificationStatus.FAILED,
                error_message=str(e),
                sent_at=datetime.now()
            )
    
    def _get_template(self, template_id: str) -> Optional[NotificationTemplate]:
        """Get notification template"""
        # In a real implementation, this would fetch from a database
        templates = {
            "trip_confirmation": NotificationTemplate(
                id="trip_confirmation",
                name="Trip Confirmation",
                subject="Trip Confirmed: {destination}",
                body="Your trip to {destination} from {start_date} to {end_date} has been confirmed. Total cost: {total_cost}. Booking reference: {booking_ref}",
                html_body="<h2>Trip Confirmed</h2><p>Your trip to <strong>{destination}</strong> from {start_date} to {end_date} has been confirmed.</p><p>Total cost: <strong>{total_cost}</strong></p><p>Booking reference: {booking_ref}</p>",
                variables=["destination", "start_date", "end_date", "total_cost", "booking_ref"],
                channels=[NotificationChannel.EMAIL, NotificationChannel.SMS],
                priority=NotificationPriority.HIGH,
                category="booking"
            ),
            "flight_delay": NotificationTemplate(
                id="flight_delay",
                name="Flight Delay Alert",
                subject="Flight Delay: {flight_number}",
                body="Your flight {flight_number} from {origin} to {destination} has been delayed. New departure: {new_departure}. We're finding alternatives.",
                variables=["flight_number", "origin", "destination", "new_departure"],
                channels=[NotificationChannel.SMS, NotificationChannel.PUSH, NotificationChannel.EMAIL],
                priority=NotificationPriority.URGENT,
                category="disruption"
            ),
            "weather_alert": NotificationTemplate(
                id="weather_alert",
                name="Weather Alert",
                subject="Weather Alert: {location}",
                body="Weather alert for {location}: {alert_type}. {description} Consider adjusting your plans.",
                variables=["location", "alert_type", "description"],
                channels=[NotificationChannel.PUSH, NotificationChannel.SMS],
                priority=NotificationPriority.HIGH,
                category="weather"
            ),
            "rebooking_request": NotificationTemplate(
                id="rebooking_request",
                name="Rebooking Approval Request",
                subject="Rebooking Required: {reason}",
                body="Due to {reason}, we need to rebook your {service_type}. New option: {new_option}. Cost difference: {cost_diff}. Approve?",
                variables=["reason", "service_type", "new_option", "cost_diff"],
                channels=[NotificationChannel.SMS, NotificationChannel.PUSH, NotificationChannel.EMAIL],
                priority=NotificationPriority.HIGH,
                category="rebooking"
            ),
            "payment_reminder": NotificationTemplate(
                id="payment_reminder",
                name="Payment Reminder",
                subject="Payment Required: {booking_ref}",
                body="Payment of {amount} is required for booking {booking_ref}. Due: {due_date}. Pay now to secure your reservation.",
                variables=["amount", "booking_ref", "due_date"],
                channels=[NotificationChannel.EMAIL, NotificationChannel.SMS],
                priority=NotificationPriority.NORMAL,
                category="payment"
            )
        }
        
        return templates.get(template_id)
    
    def _render_template(self, template: str, variables: Dict[str, Any]) -> str:
        """Render template with variables"""
        if not template:
            return ""
        
        rendered = template
        for key, value in variables.items():
            rendered = rendered.replace(f"{{{key}}}", str(value))
        
        return rendered
    
    def _is_quiet_hours(self, recipient: NotificationRecipient) -> bool:
        """Check if current time is within recipient's quiet hours"""
        if not recipient.quiet_hours_start or not recipient.quiet_hours_end:
            return False
        
        try:
            from datetime import time
            import pytz
            
            # Get current time in recipient's timezone
            tz = pytz.timezone(recipient.timezone)
            current_time = datetime.now(tz).time()
            
            # Parse quiet hours
            start_hour, start_min = map(int, recipient.quiet_hours_start.split(':'))
            end_hour, end_min = map(int, recipient.quiet_hours_end.split(':'))
            
            quiet_start = time(start_hour, start_min)
            quiet_end = time(end_hour, end_min)
            
            # Handle overnight quiet hours (e.g., 22:00 to 08:00)
            if quiet_start > quiet_end:
                return current_time >= quiet_start or current_time <= quiet_end
            else:
                return quiet_start <= current_time <= quiet_end
                
        except Exception as e:
            logger.warning(f"Failed to check quiet hours for {recipient.user_id}: {str(e)}")
            return False
    
    def _get_available_channels(self, 
                              recipient: NotificationRecipient,
                              requested_channels: List[NotificationChannel]) -> List[NotificationChannel]:
        """Get available channels for recipient"""
        available = []
        
        for channel in requested_channels:
            if channel == NotificationChannel.EMAIL and recipient.email:
                available.append(channel)
            elif channel == NotificationChannel.SMS and recipient.phone:
                available.append(channel)
            elif channel == NotificationChannel.PUSH and recipient.push_token:
                available.append(channel)
            elif channel == NotificationChannel.VOICE and recipient.phone:
                available.append(channel)
            elif channel == NotificationChannel.WEBHOOK:
                available.append(channel)
        
        # Filter by recipient preferences if specified
        if recipient.preferred_channels:
            available = [ch for ch in available if ch in recipient.preferred_channels]
        
        return available
    
    # Mock result methods
    def _mock_email_result(self, notification_id: str, recipient: NotificationRecipient, subject: str) -> NotificationResult:
        """Generate mock email result"""
        return NotificationResult(
            notification_id=notification_id,
            recipient_id=recipient.user_id,
            channel=NotificationChannel.EMAIL,
            status=NotificationStatus.SENT,
            message_id=f"mock_email_{notification_id}_{recipient.user_id}",
            sent_at=datetime.now(),
            metadata={"subject": subject, "mock": True}
        )
    
    def _mock_push_result(self, notification_id: str, recipient: NotificationRecipient, title: str) -> NotificationResult:
        """Generate mock push result"""
        return NotificationResult(
            notification_id=notification_id,
            recipient_id=recipient.user_id,
            channel=NotificationChannel.PUSH,
            status=NotificationStatus.SENT,
            message_id=f"mock_push_{notification_id}_{recipient.user_id}",
            sent_at=datetime.now(),
            metadata={"title": title, "mock": True}
        )
    
    async def get_notification_status(self, notification_id: str, recipient_id: str) -> Optional[NotificationResult]:
        """Get notification status (mock implementation)"""
        # In a real implementation, this would query the database
        return None
    
    async def cancel_notification(self, notification_id: str) -> bool:
        """Cancel a scheduled notification"""
        # In a real implementation, this would cancel scheduled notifications
        return True
    
    async def health_check(self) -> Dict[str, Any]:
        """Check service health"""
        health_status = {
            "status": "healthy",
            "services": {}
        }
        
        # Check email service
        if self.email_mock_mode:
            health_status["services"]["email"] = {"status": "mock", "message": "Running in mock mode"}
        else:
            try:
                # Test SMTP connection
                with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                    server.starttls()
                    server.login(self.smtp_username, self.smtp_password)
                health_status["services"]["email"] = {"status": "healthy", "message": "SMTP connection successful"}
            except Exception as e:
                health_status["services"]["email"] = {"status": "unhealthy", "error": str(e)}
                health_status["status"] = "degraded"
        
        # Check Twilio service
        twilio_health = await self.twilio_service.health_check()
        health_status["services"]["sms"] = twilio_health
        
        if twilio_health["status"] != "healthy":
            health_status["status"] = "degraded"
        
        # Check push service
        if self.push_mock_mode:
            health_status["services"]["push"] = {"status": "mock", "message": "Running in mock mode"}
        else:
            health_status["services"]["push"] = {"status": "healthy", "message": "Push service configured"}
        
        return health_status
    
    def estimate_cost(self, request: NotificationRequest) -> Dict[str, float]:
        """Estimate notification costs"""
        costs = {
            "email": 0.0,  # Usually free
            "sms": 0.0,
            "push": 0.0,  # Usually free
            "voice": 0.0,
            "total": 0.0
        }
        
        template = self._get_template(request.template_id)
        if not template:
            return costs
        
        channels = request.channels or template.channels or [NotificationChannel.EMAIL]
        
        for recipient in request.recipients:
            for channel in channels:
                if channel == NotificationChannel.SMS and recipient.phone:
                    # Estimate SMS cost
                    body = self._render_template(template.body, request.variables or {})
                    sms_cost = self.twilio_service.estimate_sms_cost(body, recipient.phone)
                    costs["sms"] += sms_cost
                elif channel == NotificationChannel.VOICE and recipient.phone:
                    # Estimate voice cost (rough estimate)
                    costs["voice"] += 0.02  # ~$0.02 per minute
        
        costs["total"] = sum(costs.values())
        return costs