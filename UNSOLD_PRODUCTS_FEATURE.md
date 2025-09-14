# Unsold Products & Discount Trigger Feature

## Overview
Added comprehensive functionality to analyze overstocked/unsold products and trigger discount campaigns via email alerts.

## Features Implemented

### 1. Unsold Products Analysis
- **Query Detection**: Recognizes queries containing keywords like "unsold", "overstocked", "excess stock", "surplus", "dead stock", "slow moving", etc.
- **Smart Analysis**: Analyzes products with high stock levels but low sales over configurable periods
- **Configurable Parameters**:
  - Analysis period (default: 30 days)
  - Stock threshold (default: ≥50 units)
  - Sales threshold (default: ≤10 units)

### 2. Comprehensive Data Display
- **Summary Statistics**: Total excess stock, affected cities, affected products
- **City-wise Summary**: Shows cities with overstocked items and priority levels
- **Detailed Product List**: Complete breakdown with stock/sales ratios and action priorities
- **Visual Indicators**: Color-coded badges for priority levels (HIGH, MEDIUM, LOW, URGENT)

### 3. Discount Trigger Email System
- **UI Button**: "Would you like to trigger discounts?" button prominently displayed
- **Email Content**: Detailed discount strategy emails sent to marketing teams
- **Action Items**: Specific recommendations including:
  - 15-25% discount suggestions
  - Flash sale campaigns
  - Marketing activities
  - Tracking & monitoring steps

### 4. Email Features
- **City-specific Emails**: Separate emails for each affected city
- **Priority-based Content**: Email content adapts based on severity (CRITICAL, WARNING, INFO)
- **Actionable Checklist**: Clear action items with checkboxes
- **Tracking**: Unique alert IDs and timestamps for follow-up

## Query Examples
- "Show unsold products"
- "List overstocked items"
- "Excess stock analysis"
- "Dead stock analysis"
- "Show surplus inventory"
- "Overstocked products for 60 days"

## Technical Implementation

### Backend Changes (app.py)
1. **New Query Handler**: `handle_unsold_products_query()` function
2. **Data Analysis**: Advanced stock vs sales ratio calculations
3. **Email API**: `/api/send_discount_email` endpoint
4. **Integration**: Seamlessly integrated with existing chat processing logic

### Frontend Changes (chat.html)
1. **Response Formatter**: `formatUnsoldProductsResponse()` function
2. **Email Function**: `sendDiscountEmail()` JavaScript function
3. **UI Elements**: Discount trigger button with status feedback
4. **Help System**: Updated with new query examples

### Data Processing
- **Data Type Handling**: Fixed product_id type consistency issues
- **Fuzzy Logic**: Smart threshold-based analysis
- **Multi-city Analysis**: City-wise breakdown with priority ranking
- **Performance Optimized**: Limited to top 50 items for faster loading

## Email Integration
Uses existing `email_service.py` infrastructure to send professional discount trigger emails with:
- Marketing team focus
- Specific product recommendations
- Implementation timelines
- Success tracking methods

## User Experience
- **Intuitive Queries**: Natural language processing for various overstocked-related terms
- **Rich Visualizations**: Tables with color-coded priorities and metrics
- **One-click Actions**: Single button to trigger all necessary discount emails
- **Real-time Feedback**: Success/failure status with detailed email delivery reports

## Business Impact
- **Inventory Optimization**: Identifies and addresses overstocked items
- **Revenue Recovery**: Automated discount campaigns for slow-moving products
- **Operational Efficiency**: Streamlined communication between inventory and marketing teams
- **Data-Driven Decisions**: Comprehensive analytics for strategic planning

This feature enhances the Quick Commerce AI system with proactive inventory management and automated marketing trigger capabilities.
