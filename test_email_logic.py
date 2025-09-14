#!/usr/bin/env python3
"""
Test script for email sending logic
"""

import sys
sys.path.append('.')
from prediction_api import DemandPredictionAPI
from mock_email_service import send_alert
from datetime import datetime

def test_email_sending():
    print('🧪 Testing complete email sending logic with mock service...')

    # Initialize prediction API
    api = DemandPredictionAPI()

    # Get restock alerts (same as in app.py)
    result = api.get_restock_alerts(days_threshold=7, limit=50)

    if 'error' in result:
        print(f'Error: {result["error"]}')
        return

    restock_alerts = result.get('restock_alerts', [])
    all_cities = []
    sent_emails = []
    failed_emails = []

    # Group alerts by city - get ALL cities displayed in the table (same logic as app.py)
    city_alerts = {}
    for alert in restock_alerts:
        city = alert.get('city_name', alert.get('city', 'Unknown'))
        if city not in city_alerts:
            city_alerts[city] = []
        city_alerts[city].append(alert)

    # Get all cities that have alerts (displayed in the table)
    all_cities = list(city_alerts.keys())
    print(f'📧 Sending emails to {len(all_cities)} cities: {all_cities}')

    # Send email for each city displayed in the table (same logic as app.py)
    for city in all_cities:
        city_name = city.title()
        
        # Determine severity
        city_alert_list = city_alerts[city]
        has_critical = any(alert.get('severity') == 'CRITICAL' for alert in city_alert_list)
        has_warning = any(alert.get('severity') == 'WARNING' for alert in city_alert_list)
        
        if has_critical:
            severity = 'CRITICAL'
            urgency_text = 'CRITICAL - Immediate action required'
            stock_level_text = 'Less than 2 days remaining'
        elif has_warning:
            severity = 'WARNING' 
            urgency_text = 'WARNING - Action needed soon'
            stock_level_text = 'Low stock levels detected'
        else:
            severity = 'INFO'
            urgency_text = 'INFO - Monitor closely'
            stock_level_text = 'Stock levels require attention'
        
        alert_message = f"""RESTOCKING ALERT - {city_name}

Dear Procurement Team,

Inventory levels detected for {city_name} warehouse require attention.

Stock level: {stock_level_text} - {urgency_text}

REQUIRED ACTIONS:
1. Generate PO for {city_name} warehouse
2. Contact suppliers for expedited delivery
3. Coordinate with warehouse team for receiving
4. Update inventory tracking systems

Alert ID: QC-{datetime.now().strftime('%Y%m%d%H%M%S')}-{city_name.upper()}
Generated: {datetime.now().strftime('%Y-%m-%d at %H:%M:%S')}

Best regards,
Quick Commerce AI System"""
        
        # Send the email using the mock email service
        email_success = send_alert(
            alert_type=f'Restocking Required - {city_name}',
            alert_message=alert_message,
            severity=severity
        )
        
        if email_success:
            sent_emails.append(city_name)
        else:
            failed_emails.append(city_name)

    print(f'\n📊 EMAIL SENDING RESULTS:')
    print(f'✅ Successfully sent: {len(sent_emails)} emails')
    print(f'❌ Failed: {len(failed_emails)} emails')
    print(f'📧 Sent to cities: {sent_emails}')
    if failed_emails:
        print(f'❌ Failed cities: {failed_emails}')

    # Show sent emails from mock service
    from mock_email_service import mock_email_service
    sent_email_records = mock_email_service.get_sent_emails()
    print(f'\n📋 DETAILED EMAIL LOG:')
    for i, email in enumerate(sent_email_records, 1):
        print(f'{i}. {email["severity"]} alert for {email["alert_type"]} -> {email["to_email"]} at {email["timestamp"]}')

if __name__ == "__main__":
    test_email_sending()