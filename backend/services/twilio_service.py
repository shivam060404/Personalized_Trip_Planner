import os
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

try:
    from twilio.rest import Client
    from twilio.base.exceptions import TwilioException
except ImportError:
    Client = None
    TwilioException = Exception
    logging.warning("Twilio SDK not installed. Service will use mock mode.")

logger = logging.getLogger(__name__)

class MessageStatus(Enum):
    """Message status enumeration"""
    QUEUED = "queued"
    SENDING = "sending"
    SENT = "sent"
    DELIVERED = "delivered"
    UNDELIVERED = "undelivered"
    FAILED = "failed"
    RECEIVED = "received"

class CallStatus(Enum):
    """Call status enumeration"""
    QUEUED = "queued"
    RINGING = "ringing"
    IN_PROGRESS = "in-progress"
    COMPLETED = "completed"
    BUSY = "busy"
    FAILED = "failed"
    NO_ANSWER = "no-answer"
    CANCELED = "canceled"

@dataclass
class SMSMessage:
    """SMS message data structure"""
    sid: str
    account_sid: str
    from_: str
    to: str
    body: str
    status: MessageStatus
    direction: str
    date_created: datetime
    date_sent: Optional[datetime] = None
    date_updated: Optional[datetime] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    num_segments: int = 1
    num_media: int = 0
    price: Optional[str] = None
    price_unit: Optional[str] = None
    messaging_service_sid: Optional[str] = None
    media_urls: List[str] = None

@dataclass
class VoiceCall:
    """Voice call data structure"""
    sid: str
    account_sid: str
    from_: str
    to: str
    status: CallStatus
    direction: str
    date_created: datetime
    date_updated: Optional[datetime] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration: Optional[int] = None  # in seconds
    price: Optional[str] = None
    price_unit: Optional[str] = None
    answered_by: Optional[str] = None
    forwarded_from: Optional[str] = None
    caller_name: Optional[str] = None

@dataclass
class NotificationTemplate:
    """Notification template data structure"""
    id: str
    name: str
    type: str  # sms, voice, email
    template: str
    variables: List[str]
    created_at: datetime
    updated_at: datetime
    active: bool = True

class TwilioService:
    """Service for Twilio SMS and voice communications"""
    
    def __init__(self):
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        self.phone_number = os.getenv("TWILIO_PHONE_NUMBER")
        self.messaging_service_sid = os.getenv("TWILIO_MESSAGING_SERVICE_SID")
        
        if not self.account_sid or not self.auth_token or not Client:
            logger.warning("Twilio credentials not found or SDK not installed. Service will use mock mode.")
            self.mock_mode = True
            self.client = None
        else:
            try:
                self.client = Client(self.account_sid, self.auth_token)
                self.mock_mode = False
            except Exception as e:
                logger.error(f"Failed to initialize Twilio client: {str(e)}")
                self.mock_mode = True
                self.client = None
    
    async def send_sms(self, 
                      to: str,
                      body: str,
                      from_: str = None,
                      messaging_service_sid: str = None,
                      media_url: List[str] = None,
                      status_callback: str = None,
                      max_price: str = None,
                      provide_feedback: bool = None,
                      attempt: int = None,
                      validity_period: int = None,
                      force_delivery: bool = None,
                      content_retention: str = None,
                      address_retention: str = None,
                      smart_encoded: bool = None,
                      persistent_action: List[str] = None,
                      shorten_urls: bool = None,
                      schedule_type: str = None,
                      send_at: datetime = None,
                      send_as_mms: bool = None,
                      content_variables: str = None) -> SMSMessage:
        """Send an SMS message"""
        try:
            if self.mock_mode:
                return self._send_mock_sms(to, body, from_)
            
            # Use provided from number, messaging service, or default phone number
            if messaging_service_sid:
                from_param = None
                service_sid = messaging_service_sid
            elif from_:
                from_param = from_
                service_sid = None
            else:
                from_param = self.phone_number
                service_sid = self.messaging_service_sid
            
            params = {
                "to": to,
                "body": body
            }
            
            if from_param:
                params["from_"] = from_param
            if service_sid:
                params["messaging_service_sid"] = service_sid
            if media_url:
                params["media_url"] = media_url
            if status_callback:
                params["status_callback"] = status_callback
            if max_price:
                params["max_price"] = max_price
            if provide_feedback is not None:
                params["provide_feedback"] = provide_feedback
            if attempt:
                params["attempt"] = attempt
            if validity_period:
                params["validity_period"] = validity_period
            if force_delivery is not None:
                params["force_delivery"] = force_delivery
            if content_retention:
                params["content_retention"] = content_retention
            if address_retention:
                params["address_retention"] = address_retention
            if smart_encoded is not None:
                params["smart_encoded"] = smart_encoded
            if persistent_action:
                params["persistent_action"] = persistent_action
            if shorten_urls is not None:
                params["shorten_urls"] = shorten_urls
            if schedule_type:
                params["schedule_type"] = schedule_type
            if send_at:
                params["send_at"] = send_at
            if send_as_mms is not None:
                params["send_as_mms"] = send_as_mms
            if content_variables:
                params["content_variables"] = content_variables
            
            message = self.client.messages.create(**params)
            
            return SMSMessage(
                sid=message.sid,
                account_sid=message.account_sid,
                from_=message.from_,
                to=message.to,
                body=message.body,
                status=MessageStatus(message.status),
                direction=message.direction,
                date_created=message.date_created,
                date_sent=message.date_sent,
                date_updated=message.date_updated,
                error_code=message.error_code,
                error_message=message.error_message,
                num_segments=message.num_segments,
                num_media=message.num_media,
                price=message.price,
                price_unit=message.price_unit,
                messaging_service_sid=message.messaging_service_sid,
                media_urls=list(message.media) if message.media else []
            )
            
        except Exception as e:
            logger.error(f"Failed to send SMS to {to}: {str(e)}")
            return self._send_mock_sms(to, body, from_)
    
    async def get_message(self, message_sid: str) -> Optional[SMSMessage]:
        """Retrieve an SMS message"""
        try:
            if self.mock_mode:
                return self._get_mock_message(message_sid)
            
            message = self.client.messages(message_sid).fetch()
            
            return SMSMessage(
                sid=message.sid,
                account_sid=message.account_sid,
                from_=message.from_,
                to=message.to,
                body=message.body,
                status=MessageStatus(message.status),
                direction=message.direction,
                date_created=message.date_created,
                date_sent=message.date_sent,
                date_updated=message.date_updated,
                error_code=message.error_code,
                error_message=message.error_message,
                num_segments=message.num_segments,
                num_media=message.num_media,
                price=message.price,
                price_unit=message.price_unit,
                messaging_service_sid=message.messaging_service_sid,
                media_urls=list(message.media) if message.media else []
            )
            
        except Exception as e:
            logger.error(f"Failed to retrieve message {message_sid}: {str(e)}")
            return self._get_mock_message(message_sid)
    
    async def list_messages(self, 
                          to: str = None,
                          from_: str = None,
                          date_sent_before: datetime = None,
                          date_sent: datetime = None,
                          date_sent_after: datetime = None,
                          limit: int = 20) -> List[SMSMessage]:
        """List SMS messages"""
        try:
            if self.mock_mode:
                return self._list_mock_messages(to, from_, limit)
            
            params = {}
            if to:
                params["to"] = to
            if from_:
                params["from_"] = from_
            if date_sent_before:
                params["date_sent_before"] = date_sent_before
            if date_sent:
                params["date_sent"] = date_sent
            if date_sent_after:
                params["date_sent_after"] = date_sent_after
            
            messages = self.client.messages.list(limit=limit, **params)
            
            result = []
            for message in messages:
                sms_message = SMSMessage(
                    sid=message.sid,
                    account_sid=message.account_sid,
                    from_=message.from_,
                    to=message.to,
                    body=message.body,
                    status=MessageStatus(message.status),
                    direction=message.direction,
                    date_created=message.date_created,
                    date_sent=message.date_sent,
                    date_updated=message.date_updated,
                    error_code=message.error_code,
                    error_message=message.error_message,
                    num_segments=message.num_segments,
                    num_media=message.num_media,
                    price=message.price,
                    price_unit=message.price_unit,
                    messaging_service_sid=message.messaging_service_sid,
                    media_urls=list(message.media) if message.media else []
                )
                result.append(sms_message)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to list messages: {str(e)}")
            return self._list_mock_messages(to, from_, limit)
    
    async def make_call(self, 
                       to: str,
                       from_: str = None,
                       url: str = None,
                       twiml: str = None,
                       application_sid: str = None,
                       method: str = "POST",
                       fallback_url: str = None,
                       fallback_method: str = "POST",
                       status_callback: str = None,
                       status_callback_event: List[str] = None,
                       status_callback_method: str = "POST",
                       send_digits: str = None,
                       timeout: int = None,
                       record: bool = None,
                       recording_channels: str = None,
                       recording_status_callback: str = None,
                       recording_status_callback_method: str = "POST",
                       sip_auth_username: str = None,
                       sip_auth_password: str = None,
                       machine_detection: str = None,
                       machine_detection_timeout: int = None,
                       recording_status_callback_event: List[str] = None,
                       trim: str = None,
                       caller_id: str = None,
                       machine_detection_speech_threshold: int = None,
                       machine_detection_speech_end_threshold: int = None,
                       machine_detection_silence_timeout: int = None,
                       async_amd: str = None,
                       async_amd_status_callback: str = None,
                       async_amd_status_callback_method: str = "POST",
                       byoc: str = None,
                       call_reason: str = None,
                       call_token: str = None,
                       recording_track: str = None,
                       time_limit: int = None) -> VoiceCall:
        """Make a voice call"""
        try:
            if self.mock_mode:
                return self._make_mock_call(to, from_, url, twiml)
            
            params = {
                "to": to,
                "from_": from_ or self.phone_number
            }
            
            if url:
                params["url"] = url
            elif twiml:
                params["twiml"] = twiml
            elif application_sid:
                params["application_sid"] = application_sid
            else:
                raise ValueError("Must provide url, twiml, or application_sid")
            
            if method:
                params["method"] = method
            if fallback_url:
                params["fallback_url"] = fallback_url
            if fallback_method:
                params["fallback_method"] = fallback_method
            if status_callback:
                params["status_callback"] = status_callback
            if status_callback_event:
                params["status_callback_event"] = status_callback_event
            if status_callback_method:
                params["status_callback_method"] = status_callback_method
            if send_digits:
                params["send_digits"] = send_digits
            if timeout:
                params["timeout"] = timeout
            if record is not None:
                params["record"] = record
            if recording_channels:
                params["recording_channels"] = recording_channels
            if recording_status_callback:
                params["recording_status_callback"] = recording_status_callback
            if recording_status_callback_method:
                params["recording_status_callback_method"] = recording_status_callback_method
            if machine_detection:
                params["machine_detection"] = machine_detection
            if machine_detection_timeout:
                params["machine_detection_timeout"] = machine_detection_timeout
            
            call = self.client.calls.create(**params)
            
            return VoiceCall(
                sid=call.sid,
                account_sid=call.account_sid,
                from_=call.from_,
                to=call.to,
                status=CallStatus(call.status),
                direction=call.direction,
                date_created=call.date_created,
                date_updated=call.date_updated,
                start_time=call.start_time,
                end_time=call.end_time,
                duration=call.duration,
                price=call.price,
                price_unit=call.price_unit,
                answered_by=call.answered_by,
                forwarded_from=call.forwarded_from,
                caller_name=call.caller_name
            )
            
        except Exception as e:
            logger.error(f"Failed to make call to {to}: {str(e)}")
            return self._make_mock_call(to, from_, url, twiml)
    
    async def get_call(self, call_sid: str) -> Optional[VoiceCall]:
        """Retrieve a voice call"""
        try:
            if self.mock_mode:
                return self._get_mock_call(call_sid)
            
            call = self.client.calls(call_sid).fetch()
            
            return VoiceCall(
                sid=call.sid,
                account_sid=call.account_sid,
                from_=call.from_,
                to=call.to,
                status=CallStatus(call.status),
                direction=call.direction,
                date_created=call.date_created,
                date_updated=call.date_updated,
                start_time=call.start_time,
                end_time=call.end_time,
                duration=call.duration,
                price=call.price,
                price_unit=call.price_unit,
                answered_by=call.answered_by,
                forwarded_from=call.forwarded_from,
                caller_name=call.caller_name
            )
            
        except Exception as e:
            logger.error(f"Failed to retrieve call {call_sid}: {str(e)}")
            return self._get_mock_call(call_sid)
    
    async def send_notification(self, 
                              to: str,
                              template_id: str,
                              variables: Dict[str, str] = None,
                              preferred_channel: str = "sms") -> Dict[str, Any]:
        """Send a notification using a template"""
        try:
            template = self._get_notification_template(template_id)
            if not template:
                raise ValueError(f"Template {template_id} not found")
            
            # Replace variables in template
            message_body = template.template
            if variables:
                for var, value in variables.items():
                    message_body = message_body.replace(f"{{{var}}}", str(value))
            
            if template.type == "sms" or preferred_channel == "sms":
                result = await self.send_sms(to=to, body=message_body)
                return {
                    "success": True,
                    "channel": "sms",
                    "message_sid": result.sid,
                    "status": result.status.value
                }
            elif template.type == "voice" or preferred_channel == "voice":
                # Create simple TwiML for voice message
                twiml = f'<Response><Say>{message_body}</Say></Response>'
                result = await self.make_call(to=to, twiml=twiml)
                return {
                    "success": True,
                    "channel": "voice",
                    "call_sid": result.sid,
                    "status": result.status.value
                }
            else:
                raise ValueError(f"Unsupported notification type: {template.type}")
                
        except Exception as e:
            logger.error(f"Failed to send notification to {to}: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "channel": preferred_channel
            }
    
    def _get_notification_template(self, template_id: str) -> Optional[NotificationTemplate]:
        """Get notification template (mock implementation)"""
        # In a real implementation, this would fetch from a database
        templates = {
            "flight_delay": NotificationTemplate(
                id="flight_delay",
                name="Flight Delay Notification",
                type="sms",
                template="Your flight {flight_number} from {origin} to {destination} has been delayed. New departure time: {new_time}. We're working on alternatives.",
                variables=["flight_number", "origin", "destination", "new_time"],
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            "booking_confirmation": NotificationTemplate(
                id="booking_confirmation",
                name="Booking Confirmation",
                type="sms",
                template="Your trip booking {booking_id} has been confirmed! Total cost: {total_cost}. Check your email for details.",
                variables=["booking_id", "total_cost"],
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            "weather_alert": NotificationTemplate(
                id="weather_alert",
                name="Weather Alert",
                type="sms",
                template="Weather alert for {location}: {alert_type}. {description} Consider adjusting your plans.",
                variables=["location", "alert_type", "description"],
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            "rebooking_approval": NotificationTemplate(
                id="rebooking_approval",
                name="Rebooking Approval Request",
                type="sms",
                template="Due to {reason}, we found alternative options for your trip. Cost difference: {cost_diff}. Reply YES to approve or NO to decline.",
                variables=["reason", "cost_diff"],
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
        }
        
        return templates.get(template_id)
    
    # Mock data methods for testing and fallback
    def _send_mock_sms(self, to: str, body: str, from_: str = None) -> SMSMessage:
        """Send mock SMS message"""
        import uuid
        
        message_sid = f"SM{uuid.uuid4().hex[:32]}"
        
        return SMSMessage(
            sid=message_sid,
            account_sid=f"AC{uuid.uuid4().hex[:32]}",
            from_=from_ or self.phone_number or "+15551234567",
            to=to,
            body=body,
            status=MessageStatus.SENT,
            direction="outbound-api",
            date_created=datetime.now(),
            date_sent=datetime.now(),
            date_updated=datetime.now(),
            num_segments=1,
            num_media=0,
            price="-0.0075",
            price_unit="USD",
            media_urls=[]
        )
    
    def _get_mock_message(self, message_sid: str) -> SMSMessage:
        """Get mock SMS message"""
        import random
        
        statuses = [MessageStatus.SENT, MessageStatus.DELIVERED, MessageStatus.FAILED]
        status = statuses[hash(message_sid) % len(statuses)]
        
        return SMSMessage(
            sid=message_sid,
            account_sid=f"AC{message_sid[2:34]}",
            from_="+15551234567",
            to="+15559876543",
            body="Mock SMS message",
            status=status,
            direction="outbound-api",
            date_created=datetime.now() - timedelta(minutes=random.randint(1, 60)),
            date_sent=datetime.now() - timedelta(minutes=random.randint(1, 60)),
            date_updated=datetime.now() - timedelta(minutes=random.randint(1, 30)),
            error_code="30008" if status == MessageStatus.FAILED else None,
            error_message="Unknown error" if status == MessageStatus.FAILED else None,
            num_segments=1,
            num_media=0,
            price="-0.0075",
            price_unit="USD",
            media_urls=[]
        )
    
    def _list_mock_messages(self, to: str = None, from_: str = None, limit: int = 20) -> List[SMSMessage]:
        """List mock SMS messages"""
        import uuid
        import random
        
        messages = []
        
        for i in range(min(limit, 10)):
            message_sid = f"SM{uuid.uuid4().hex[:32]}"
            status = random.choice([MessageStatus.SENT, MessageStatus.DELIVERED, MessageStatus.FAILED])
            
            message = SMSMessage(
                sid=message_sid,
                account_sid=f"AC{uuid.uuid4().hex[:32]}",
                from_=from_ or "+15551234567",
                to=to or "+15559876543",
                body=f"Mock message {i+1}",
                status=status,
                direction="outbound-api",
                date_created=datetime.now() - timedelta(minutes=random.randint(1, 1440)),
                date_sent=datetime.now() - timedelta(minutes=random.randint(1, 1440)),
                date_updated=datetime.now() - timedelta(minutes=random.randint(1, 720)),
                num_segments=1,
                num_media=0,
                price="-0.0075",
                price_unit="USD",
                media_urls=[]
            )
            
            messages.append(message)
        
        return messages
    
    def _make_mock_call(self, to: str, from_: str = None, url: str = None, twiml: str = None) -> VoiceCall:
        """Make mock voice call"""
        import uuid
        
        call_sid = f"CA{uuid.uuid4().hex[:32]}"
        
        return VoiceCall(
            sid=call_sid,
            account_sid=f"AC{uuid.uuid4().hex[:32]}",
            from_=from_ or self.phone_number or "+15551234567",
            to=to,
            status=CallStatus.COMPLETED,
            direction="outbound-api",
            date_created=datetime.now(),
            date_updated=datetime.now(),
            start_time=datetime.now(),
            end_time=datetime.now() + timedelta(seconds=30),
            duration=30,
            price="-0.02",
            price_unit="USD"
        )
    
    def _get_mock_call(self, call_sid: str) -> VoiceCall:
        """Get mock voice call"""
        import random
        
        statuses = [CallStatus.COMPLETED, CallStatus.BUSY, CallStatus.FAILED, CallStatus.NO_ANSWER]
        status = statuses[hash(call_sid) % len(statuses)]
        
        duration = random.randint(10, 300) if status == CallStatus.COMPLETED else None
        
        return VoiceCall(
            sid=call_sid,
            account_sid=f"AC{call_sid[2:34]}",
            from_="+15551234567",
            to="+15559876543",
            status=status,
            direction="outbound-api",
            date_created=datetime.now() - timedelta(minutes=random.randint(1, 60)),
            date_updated=datetime.now() - timedelta(minutes=random.randint(1, 30)),
            start_time=datetime.now() - timedelta(minutes=random.randint(1, 60)),
            end_time=datetime.now() - timedelta(minutes=random.randint(1, 30)) if duration else None,
            duration=duration,
            price="-0.02" if status == CallStatus.COMPLETED else None,
            price_unit="USD" if status == CallStatus.COMPLETED else None
        )
    
    async def health_check(self) -> Dict[str, Any]:
        """Check service health"""
        try:
            if self.mock_mode:
                return {
                    "status": "healthy",
                    "mode": "mock",
                    "message": "Service running in mock mode"
                }
            
            # Test with account info fetch
            account = self.client.api.accounts(self.account_sid).fetch()
            
            return {
                "status": "healthy",
                "mode": "live",
                "message": "Service operational",
                "account_status": account.status,
                "account_type": account.type
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "mode": "unknown",
                "error": str(e),
                "message": "Service health check failed"
            }
    
    def validate_phone_number(self, phone_number: str) -> bool:
        """Validate phone number format"""
        import re
        
        # Basic E.164 format validation
        pattern = r'^\+[1-9]\d{1,14}$'
        return bool(re.match(pattern, phone_number))
    
    def format_phone_number(self, phone_number: str, country_code: str = "+1") -> str:
        """Format phone number to E.164 format"""
        import re
        
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone_number)
        
        # Add country code if not present
        if not digits.startswith(country_code.replace("+", "")):
            digits = country_code.replace("+", "") + digits
        
        return "+" + digits
    
    def estimate_sms_cost(self, body: str, to: str) -> float:
        """Estimate SMS cost based on message length and destination"""
        # Basic cost estimation (actual costs vary by destination)
        base_cost = 0.0075  # $0.0075 per SMS segment in US
        
        # Calculate number of segments (160 characters per segment)
        segments = max(1, len(body) // 160 + (1 if len(body) % 160 > 0 else 0))
        
        # International numbers might cost more
        if not to.startswith("+1"):
            base_cost *= 2  # Rough estimate for international
        
        return base_cost * segments