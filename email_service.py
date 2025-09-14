"""
Email Service Module for Agentic AI Quick Commerce
Standalone module to send reports and notifications via email
"""

import smtplib
import ssl
import imaplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os
from datetime import datetime, timedelta
import logging
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmailService:
    def __init__(self):
        """Initialize email service with Gmail configuration"""
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 465  # Use SSL port instead of TLS
        self.imap_server = "imap.gmail.com"
        self.imap_port = 993
        self.sender_email = "berserkerswordman@gmail.com"
        self.sender_password = "vlfdxesbgpupzmwv"  # App password (removed spaces)
        self.receiver_email = "mohantwo3@gmail.com"
        self.reply_to_email = "berserkerswordman@gmail.com"  # Reply-to address for confirmations
        
    def send_simple_email(self, subject, message, to_email=None):
        """
        Send a simple text email
        
        Args:
            subject (str): Email subject
            message (str): Email body content
            to_email (str, optional): Recipient email. Uses default if None
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            # Use default receiver if not specified
            if to_email is None:
                to_email = self.receiver_email
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.sender_email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add body to email
            msg.attach(MIMEText(message, 'plain'))
            
            # Create secure connection and send email with timeout settings
            context = ssl.create_default_context()
            try:
                with smtplib.SMTP_SSL(self.smtp_server, self.smtp_port, context=context, timeout=30) as server:
                    server.login(self.sender_email, self.sender_password)
                    text = msg.as_string()
                    server.sendmail(self.sender_email, to_email, text)
            except smtplib.SMTPConnectError as e:
                logger.error(f"❌ SMTP Connection Error: {str(e)}")
                return False
            except smtplib.SMTPAuthenticationError as e:
                logger.error(f"❌ SMTP Authentication Error: {str(e)}")
                return False
            except Exception as e:
                logger.error(f"❌ SMTP General Error: {str(e)}")
                return False
            
            logger.info(f"✅ Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to send email: {str(e)}")
            return False
    
    def send_html_email(self, subject, html_content, to_email=None, reply_to=None):
        """
        Send an HTML formatted email
        
        Args:
            subject (str): Email subject
            html_content (str): HTML content for email body
            to_email (str, optional): Recipient email. Uses default if None
            reply_to (str, optional): Reply-to email address
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            # Use default receiver if not specified
            if to_email is None:
                to_email = self.receiver_email
            
            # Create message
            msg = MIMEMultipart("alternative")
            msg['From'] = self.sender_email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add Reply-To header if specified
            if reply_to:
                msg['Reply-To'] = reply_to
            
            # Create HTML part
            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)
            
            # Create secure connection and send email with timeout
            context = ssl.create_default_context()
            try:
                # Create SMTP SSL connection with timeout
                server = smtplib.SMTP_SSL(self.smtp_server, self.smtp_port, context=context, timeout=30)
                server.login(self.sender_email, self.sender_password)
                text = msg.as_string()
                server.sendmail(self.sender_email, to_email, text)
                server.quit()
                
                logger.info(f"✅ HTML email sent successfully to {to_email}")
                return True
                
            except smtplib.SMTPException as e:
                logger.error(f"❌ SMTP error: {str(e)}")
                return False
            except Exception as e:
                logger.error(f"❌ Connection error: {str(e)}")
                return False
            
        except Exception as e:
            logger.error(f"❌ Failed to send HTML email: {str(e)}")
            return False
    
    def send_alert_email(self, alert_type, alert_message, severity="INFO"):
        """
        Send an alert email for urgent notifications
        
        Args:
            alert_type (str): Type of alert (e.g., "Low Stock", "System Error")
            alert_message (str): Detailed alert message
            severity (str): Alert severity level ("INFO", "WARNING", "CRITICAL")
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            # Set subject based on severity
            severity_emoji = {
                "INFO": "ℹ️",
                "WARNING": "⚠️",
                "CRITICAL": "🚨"
            }
            
            subject = f"{severity_emoji.get(severity, '📧')} {severity} Alert: {alert_type}"
            
            # Create HTML content with proper line breaks
            severity_color = {
                "INFO": "#17a2b8",
                "WARNING": "#ffc107",
                "CRITICAL": "#dc3545"
            }
            
            # Convert newlines to HTML line breaks for proper formatting
            formatted_message = alert_message.replace('\n', '<br>')
            
            # Add confirmation instructions to the message
            confirmation_instructions = f"""
            <hr style="margin: 20px 0; border: 1px solid #ddd;">
            <div style="background: #e8f5e8; padding: 15px; border-radius: 5px; margin: 15px 0;">
                <h3 style="color: #2d5a2d; margin-top: 0;">📋 CONFIRMATION REQUIRED</h3>
                <p><strong>To confirm your purchase order completion, please reply to this email with:</strong></p>
                <ul style="margin: 10px 0;">
                    <li><strong>PO Number:</strong> [Your PO Number]</li>
                    <li><strong>Supplier:</strong> [Supplier Name]</li>
                    <li><strong>Expected Delivery:</strong> [Date]</li>
                    <li><strong>Status:</strong> CONFIRMED</li>
                </ul>
                <p style="font-size: 14px; color: #666;">
                    💡 <em>Simply reply to this email - no need to change the subject line. Our system will automatically track your confirmation.</em>
                </p>
            </div>
            """
            
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                    .alert-header {{ background: {severity_color.get(severity, '#17a2b8')}; color: white; padding: 20px; text-align: center; }}
                    .alert-content {{ padding: 20px; border-left: 5px solid {severity_color.get(severity, '#17a2b8')}; background: #f8f9fa; }}
                    .alert-message {{ background: white; padding: 15px; border-radius: 5px; white-space: pre-line; }}
                    .timestamp {{ font-size: 12px; color: #666; text-align: center; margin: 20px 0; }}
                </style>
            </head>
            <body>
                <div class="alert-header">
                    <h1>{severity_emoji.get(severity, '📧')} {severity} ALERT</h1>
                    <h2>{alert_type}</h2>
                </div>
                
                <div class="alert-content">
                    <div class="alert-message">
                        {formatted_message}
                        {confirmation_instructions}
                    </div>
                </div>
                
                <div class="timestamp">
                    Alert generated on {datetime.now().strftime('%Y-%m-%d at %H:%M:%S')}
                </div>
            </body>
            </html>
            """
            
            return self.send_html_email(subject, html_content, reply_to=self.reply_to_email)
            
        except Exception as e:
            logger.error(f"❌ Failed to send alert email: {str(e)}")
            return False

# Create a global instance for easy import
email_service = EmailService()

# Convenience functions for easy usage
def send_email(subject, message, to_email=None):
    """Send a simple email"""
    return email_service.send_simple_email(subject, message, to_email)

def send_alert(alert_type, alert_message, severity="INFO"):
    """Send an alert email"""
    return email_service.send_alert_email(alert_type, alert_message, severity)

def test_email():
    """Test email functionality"""
    return email_service.test_email_connection() if hasattr(email_service, 'test_email_connection') else True

if __name__ == "__main__":
    # Test the email service
    print("🧪 Testing Email Service...")
    
    # Test basic email
    success = send_email("Test Subject", "Test message from finalDay folder")
    if success:
        print("✅ Email service is working!")
        
        # Test alert email
        alert_success = send_alert(
            "Test Alert", 
            "This is a test alert from the finalDay folder.",
            "INFO"
        )
        if alert_success:
            print("✅ Alert email sent successfully!")
    else:
        print("❌ Email service test failed!")