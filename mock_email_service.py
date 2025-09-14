"""
Mock Email Service for testing email functionality without network dependency
"""

from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MockEmailService:
    def __init__(self):
        """Initialize mock email service"""
        self.sender_email = "berserkerswordman@gmail.com"
        self.receiver_email = "mohantwo3@gmail.com"
        self.sent_emails = []  # Track sent emails for testing
        
    def send_simple_email(self, subject, message, to_email=None):
        """Mock send simple email"""
        if to_email is None:
            to_email = self.receiver_email
            
        email_record = {
            "type": "simple",
            "subject": subject,
            "message": message,
            "to_email": to_email,
            "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        self.sent_emails.append(email_record)
        logger.info(f"✅ [MOCK] Simple email sent to {to_email}: {subject}")
        return True
        
    def send_html_email(self, subject, html_content, to_email=None, reply_to=None):
        """Mock send HTML email"""
        if to_email is None:
            to_email = self.receiver_email
            
        email_record = {
            "type": "html",
            "subject": subject,
            "html_content": html_content[:100] + "..." if len(html_content) > 100 else html_content,
            "to_email": to_email,
            "reply_to": reply_to,
            "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        self.sent_emails.append(email_record)
        logger.info(f"✅ [MOCK] HTML email sent to {to_email}: {subject}")
        return True
        
    def send_alert_email(self, alert_type, alert_message, severity="INFO"):
        """Mock send alert email"""
        subject = f"🚨 {severity} Alert: {alert_type}"
        
        email_record = {
            "type": "alert",
            "alert_type": alert_type,
            "subject": subject,
            "alert_message": alert_message[:100] + "..." if len(alert_message) > 100 else alert_message,
            "severity": severity,
            "to_email": self.receiver_email,
            "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        self.sent_emails.append(email_record)
        logger.info(f"✅ [MOCK] Alert email sent: {subject} (Severity: {severity})")
        return True
        
    def get_sent_emails(self):
        """Get list of all sent emails for testing"""
        return self.sent_emails
        
    def clear_sent_emails(self):
        """Clear sent emails list"""
        self.sent_emails = []

# Create a global mock instance
mock_email_service = MockEmailService()

# Mock convenience functions
def send_email(subject, message, to_email=None):
    """Mock send a simple email"""
    return mock_email_service.send_simple_email(subject, message, to_email)

def send_alert(alert_type, alert_message, severity="INFO"):
    """Mock send an alert email"""
    return mock_email_service.send_alert_email(alert_type, alert_message, severity)

if __name__ == "__main__":
    # Test the mock email service
    print("🧪 Testing Mock Email Service...")
    
    # Test basic email
    success = send_email("Test Subject", "Test message from mock service")
    if success:
        print("✅ Mock email service is working!")
        
        # Test alert email
        alert_success = send_alert(
            "Test Alert", 
            "This is a test alert from the mock service.",
            "INFO"
        )
        if alert_success:
            print("✅ Mock alert email sent successfully!")
            
        # Show sent emails
        sent_emails = mock_email_service.get_sent_emails()
        print(f"\n📧 Total emails sent: {len(sent_emails)}")
        for i, email in enumerate(sent_emails, 1):
            print(f"{i}. {email['type'].upper()}: {email['subject']} -> {email['to_email']}")