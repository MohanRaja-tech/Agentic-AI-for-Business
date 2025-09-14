"""
Flask Web Application for Quick Commerce Demand Prediction
"""
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_cors import CORS
import json
import plotly.graph_objs as go
import plotly.utils
from datetime import datetime, timedelta
from prediction_api import DemandPredictionAPI
from database import QuickCommerceDB
import pandas as pd
import re

app = Flask(__name__)
CORS(app)

# Initialize the prediction API
prediction_api = DemandPredictionAPI()
db = QuickCommerceDB()

@app.route('/')
def index():
    """Home page with dashboard overview"""
    try:
        # Get summary statistics
        city_performance = db.get_city_performance(days=7)
        top_products = db.get_top_selling_products(days=7, limit=5)
        low_stock = db.get_low_stock_products(threshold=10)
        active_alerts = db.get_active_alerts()
        
        # Calculate KPIs
        total_sales_7d = city_performance['total_units'].sum() if not city_performance.empty else 0
        total_gmv_7d = city_performance['total_gmv'].sum() if not city_performance.empty else 0
        total_cities = len(city_performance) if not city_performance.empty else 0
        total_alerts = len(active_alerts) if not active_alerts.empty else 0
        
        # Create charts data
        city_chart = create_city_performance_chart(city_performance.head(10))
        product_chart = create_product_performance_chart(top_products)
        
        return render_template('dashboard.html',
                             total_sales_7d=total_sales_7d,
                             total_gmv_7d=round(total_gmv_7d, 2),
                             total_cities=total_cities,
                             total_alerts=total_alerts,
                             city_chart=city_chart,
                             product_chart=product_chart,
                             top_products=top_products.to_dict('records') if not top_products.empty else [],
                             recent_alerts=active_alerts.head(5).to_dict('records') if not active_alerts.empty else [])
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/predict')
def predict_page():
    """Prediction interface page"""
    try:
        # Get available cities and products from API to ensure consistency
        cities = prediction_api.get_available_cities()
        products = prediction_api.get_available_products()
        
        return render_template('predict.html', 
                             cities=cities,
                             products=products)
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/api/predict', methods=['POST'])
def api_predict():
    """API endpoint for demand prediction"""
    try:
        data = request.get_json()
        product_id = int(data.get('product_id'))
        city_name = data.get('city_name')
        days_ahead = int(data.get('days_ahead', 1))
        stock_quantity = int(data.get('stock_quantity', 0)) if data.get('stock_quantity') else None
        
        result = prediction_api.predict_product_demand(
            product_id=product_id,
            city_name=city_name,
            days_ahead=days_ahead,
            stock_quantity=stock_quantity
        )
        
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/api/city_predict', methods=['POST'])
def api_city_predict():
    """API endpoint for city-wide demand prediction"""
    try:
        data = request.get_json()
        city_name = data.get('city_name')
        days_ahead = int(data.get('days_ahead', 1))
        top_products = int(data.get('top_products', 10))
        
        result = prediction_api.predict_city_demand(
            city_name=city_name,
            days_ahead=days_ahead,
            top_products=top_products
        )
        
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/allocation')
def allocation_page():
    """Inventory allocation page"""
    try:
        # Get products from API to ensure consistency
        products = prediction_api.get_available_products()
        
        return render_template('allocation.html', 
                             products=products)
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/api/allocation', methods=['POST'])
def api_allocation():
    """API endpoint for inventory allocation recommendations"""
    try:
        data = request.get_json()
        product_id = int(data.get('product_id'))
        total_units = int(data.get('total_units'))
        
        result = prediction_api.get_inventory_allocation_recommendations(
            total_units=total_units,
            product_id=product_id
        )
        
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/analytics')
def analytics():
    """Analytics dashboard page with optimized performance"""
    try:
        # Get default parameters from request or use defaults that match the template
        default_days = int(request.args.get('days', 30))  # Default to 30 days to match template
        
        # Get underperforming cities
        underperforming = prediction_api.get_underperforming_cities(days=default_days)
        
        # Get restock alerts with fixed threshold (limited to top 20 for faster loading)
        restock_alerts = prediction_api.get_restock_alerts(days_threshold=7, limit=20)
        
        return render_template('analytics.html',
                             underperforming=underperforming,
                             restock_alerts=restock_alerts)
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/api/underperforming')
def api_underperforming():
    """API endpoint for underperforming cities analysis"""
    try:
        days = int(request.args.get('days', 7))  # Default to 7 days for faster performance
        result = prediction_api.get_underperforming_cities(days=days)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/api/restock_alerts')
def api_restock_alerts():
    """API endpoint for restock alerts"""
    try:
        # Fixed threshold of 7 days, only limit is configurable
        limit = int(request.args.get('limit', 20))  # Add limit parameter for performance
        result = prediction_api.get_restock_alerts(days_threshold=7, limit=limit)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)})

def create_city_performance_chart(city_data):
    """Create city performance chart"""
    if city_data.empty:
        return json.dumps({})
    
    fig = go.Figure(data=[
        go.Bar(
            x=city_data['city_name'],
            y=city_data['total_units'],
            name='Units Sold',
            marker_color='steelblue'
        )
    ])
    
    fig.update_layout(
        title='Top Cities by Sales (Last 7 Days)',
        xaxis_title='City',
        yaxis_title='Units Sold',
        height=400,
        margin=dict(l=40, r=40, t=40, b=40)
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def create_product_performance_chart(product_data):
    """Create product performance chart"""
    if product_data.empty:
        return json.dumps({})
    
    fig = go.Figure(data=[
        go.Bar(
            x=product_data['product_name'].str[:30] + '...',  # Truncate long names
            y=product_data['total_sales'],
            name='Sales',
            marker_color='lightgreen'
        )
    ])
    
    fig.update_layout(
        title='Top Products by Sales (Last 7 Days)',
        xaxis_title='Product',
        yaxis_title='Units Sold',
        height=400,
        margin=dict(l=40, r=40, t=40, b=40)
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

@app.route('/api/cities')
def api_get_cities():
    """API endpoint to get available cities"""
    try:
        cities = prediction_api.get_available_cities()
        return jsonify({"cities": cities})
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/api/products')
def api_get_products():
    """API endpoint to get available products"""
    try:
        products = prediction_api.get_available_products()
        return jsonify({"products": products})
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/chat')
def chat_page():
    """ChatGPT-like interface for quick commerce operations"""
    try:
        return render_template('chat.html')
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/api/chat', methods=['POST'])
def api_chat():
    """API endpoint for processing chat queries"""
    try:
        data = request.get_json()
        query = data.get('query', '').lower().strip()
        
        if not query:
            return jsonify({"error": "Please enter a query"})
        
        # Process the query
        response = process_chat_query(query)
        return jsonify(response)
        
    except Exception as e:
        return jsonify({"error": str(e)})

def process_chat_query(query):
    """Process user query and determine the appropriate action"""
    
    print(f"DEBUG: Processing query: '{query}'")  # Debug line
    
    # Check for allocation queries
    if 'allocate' in query or 'allocation' in query:
        print("DEBUG: Routing to allocation")  # Debug line
        return handle_allocation_query(query)
    
    # Check for restock queries FIRST (before prediction to avoid conflicts)
    # Specific pattern for "restock analysis" or any restock-related words
    if ('restock' in query.lower() and 'analysis' in query.lower()) or any(word in query.lower() for word in ['restock', 'restocking', 'reallocate', 'reallocation', 'stock out', 'stockout', 'low stock', 'inventory alert', 'stock alert', 'replenish', 'replenishment']):
        return handle_restock_query(query)
    
    # Check for prediction queries
    elif 'predict' in query or 'prediction' in query or 'demand' in query:
        return handle_prediction_query(query)
    
    # Check for top products queries FIRST (before other performance-related queries)
    if any(phrase in query.lower() for phrase in ['top products', 'top selling', 'best products', 'popular products', 'top performers', 'show top', 'display top']) or (('top' in query.lower() or 'best' in query.lower()) and 'product' in query.lower()):
        print("DEBUG: Routing to top products")  # Debug line
        return handle_top_products_query(query)
    
    # Check for city performance queries
    elif any(phrase in query.lower() for phrase in ['city performance', 'city analysis', 'city analytics', 'city stats', 'city metrics']):
        return handle_city_performance_query(query)
    
    # Check for unsold/overstocked queries
    elif any(phrase in query.lower() for phrase in ['unsold', 'overstocked', 'overstock', 'excess stock', 'surplus', 'dead stock', 'slow moving', 'not selling', 'high stock low sales']):
        return handle_unsold_products_query(query)
    
    # Check for analytics queries (moved after top products to avoid conflicts)
    elif 'analytics' in query or ('performance' in query and 'top' not in query) or 'underperform' in query:
        return handle_analytics_query(query)
    
    else:
        return {
            "type": "help",
            "message": "I can help you with:",
            "actions": [
                "Smart Allocation: 'Allocate 1500 units' (auto-selects popular product)",
                "Product-specific Allocation: 'Allocate 1000 units of Baby Formula'",
                "Product Name Allocation: 'Distribute 500 units Stay Warm Steel Bowl'",
                "City-wise Predictions: 'Predict demand for product 477344' (shows all cities)",
                "Single City Prediction: 'Predict demand for product 477344 in Delhi'",
                "Product Name Prediction: 'Predict demand for Baby Formula'",
                "Analytics: 'Show underperforming cities'",
                "Restock: 'Show restock alerts'",
                "Overstocked Analysis: 'Show unsold products' or 'List overstocked items'",
                "Top Unsold Products: 'Show top 20 unsold products' or 'List top 10 overstocked items'"
            ]
        }

def handle_unsold_products_query(query):
    """Handle unsold/overstocked products queries"""
    try:
        # Extract numbers from query for analysis parameters
        numbers = re.findall(r'\d+', query)
        
        # Default parameters
        days_param = 30  # Default to last 30 days
        stock_threshold = 50  # Minimum stock level to consider as "overstocked"
        sales_threshold = 10  # Maximum sales to consider as "unsold"
        limit = 50  # Default limit for unsold products to display
        
        # Parse parameters from query
        query_lower = query.lower()
        
        # First pass: extract specific parameters
        for num_str in numbers:
            num = int(num_str)
            if 'day' in query_lower and 7 <= num <= 90:
                days_param = num
            elif 'stock' in query_lower and 'threshold' in query_lower and 10 <= num <= 200:
                stock_threshold = num
            elif 'sales' in query_lower and 'threshold' in query_lower and 1 <= num <= 50:
                sales_threshold = num
        
        # Second pass: look for limit numbers
        for num_str in numbers:
            num = int(num_str)
            if 5 <= num <= 200:
                # Find the position of this number in the query
                num_pos = query_lower.find(num_str)
                if num_pos == -1:
                    continue
                
                # Check surrounding context for limit indicators
                before_text = query_lower[:num_pos].strip()
                after_text = query_lower[num_pos + len(num_str):].strip()
                
                # Look for limit keywords before the number
                limit_keywords_before = ['top', 'show', 'list', 'display', 'first', 'get']
                limit_keywords_after = ['unsold', 'overstocked', 'excess', 'surplus', 'dead', 'stock', 'products', 'items']
                
                has_limit_before = any(keyword in before_text.split()[-3:] for keyword in limit_keywords_before)
                has_limit_after = any(keyword in after_text.split()[:3] for keyword in limit_keywords_after)
                
                # Special case: "list 25 overstocked products" or "display 15 dead stock"
                words_after_num = after_text.split()[:2]
                words_before_num = before_text.split()[-2:]
                
                if any(keyword in words_after_num for keyword in limit_keywords_after):
                    limit = num
                    break
                elif any(keyword in words_before_num for keyword in limit_keywords_before) and has_limit_after:
                    limit = num
                    break
                elif has_limit_before and has_limit_after:
                    limit = num
                    break
        
        # Load sales and inventory data
        try:
            sales_df = pd.read_csv('dataset/salesData.csv')
            inventory_df = pd.read_csv('dataset/inventoryData.csv')
        except Exception as e:
            return {
                "type": "error",
                "message": f"Failed to load data files: {str(e)}"
            }
        
        # Convert date column and filter for specified period
        try:
            sales_df['date'] = pd.to_datetime(sales_df['date'])
            from datetime import datetime, timedelta
            cutoff_date = datetime.now() - timedelta(days=days_param)
            recent_sales = sales_df[sales_df['date'] >= cutoff_date]
        except:
            recent_sales = sales_df  # Use all data if date filtering fails
        
        # Clean numeric columns
        def safe_numeric_conversion(series, default_value=0):
            try:
                numeric_series = pd.to_numeric(series, errors='coerce')
                return numeric_series.fillna(default_value)
            except:
                return pd.Series([default_value] * len(series))
        
        recent_sales['units_sold_clean'] = safe_numeric_conversion(recent_sales['units_sold'], 0)
        inventory_df['stock_quantity_clean'] = safe_numeric_conversion(inventory_df['stock_quantity'], 0)
        
        # Ensure product_id columns are consistent data types
        recent_sales['product_id'] = pd.to_numeric(recent_sales['product_id'], errors='coerce').fillna(0).astype(int)
        inventory_df['product_id'] = pd.to_numeric(inventory_df['product_id'], errors='coerce').fillna(0).astype(int)
        
        # Calculate sales by city and product
        sales_summary = recent_sales.groupby(['city_name', 'product_id', 'product_name']).agg({
            'units_sold_clean': 'sum'
        }).reset_index()
        sales_summary.columns = ['city_name', 'product_id', 'product_name', 'total_sales']
        
        # Merge with inventory data
        inventory_summary = inventory_df.groupby(['city_name', 'product_id', 'product_name']).agg({
            'stock_quantity_clean': 'sum'
        }).reset_index()
        inventory_summary.columns = ['city_name', 'product_id', 'product_name', 'current_stock']
        
        # Merge sales and inventory data
        combined_data = pd.merge(
            inventory_summary, 
            sales_summary, 
            on=['city_name', 'product_id', 'product_name'], 
            how='left'
        )
        combined_data['total_sales'] = combined_data['total_sales'].fillna(0)
        
        # Find overstocked products (high stock, low sales)
        overstocked = combined_data[
            (combined_data['current_stock'] >= stock_threshold) & 
            (combined_data['total_sales'] <= sales_threshold)
        ].copy()
        
        if overstocked.empty:
            return {
                "type": "error",
                "message": f"No overstocked products found with stock ≥{stock_threshold} and sales ≤{sales_threshold} in the last {days_param} days"
            }
        
        # Calculate additional metrics
        overstocked['stock_to_sales_ratio'] = overstocked.apply(
            lambda row: row['current_stock'] / max(row['total_sales'], 1), axis=1
        ).round(2)
        
        overstocked['excess_stock'] = overstocked['current_stock'] - (overstocked['total_sales'] * 2)  # Assuming 2x safety stock
        overstocked['excess_stock'] = overstocked['excess_stock'].apply(lambda x: max(x, 0))
        
        # Sort by excess stock (highest first)
        overstocked = overstocked.sort_values('excess_stock', ascending=False)
        
        # Calculate totals
        total_excess_stock = int(overstocked['excess_stock'].sum())
        total_affected_cities = int(overstocked['city_name'].nunique())
        total_affected_products = int(overstocked['product_id'].nunique())
        
        # Get top cities by excess stock
        city_summary = overstocked.groupby('city_name').agg({
            'excess_stock': 'sum',
            'current_stock': 'sum',
            'total_sales': 'sum',
            'product_id': 'nunique'
        }).reset_index()
        city_summary.columns = ['city_name', 'total_excess_stock', 'total_current_stock', 'total_sales', 'affected_products']
        city_summary = city_summary.sort_values('total_excess_stock', ascending=False)
        
        return {
            "type": "unsold_products",
            "message": f"📦 Top {limit} overstocked products analysis (Last {days_param} days):",
            "data": {
                "analysis_period": days_param,
                "stock_threshold": stock_threshold,
                "sales_threshold": sales_threshold,
                "limit": limit,
                "total_excess_stock": total_excess_stock,
                "total_affected_cities": total_affected_cities,
                "total_affected_products": total_affected_products,
                "overstocked_items": overstocked.head(limit).to_dict('records'),  # Use dynamic limit
                "city_summary": city_summary.to_dict('records')
            },
            "query": query,
            "show_discount_button": True
        }
        
    except Exception as e:
        return {
            "type": "error",
            "message": f"Failed to process unsold products query: {str(e)}"
        }

def handle_allocation_query(query):
    """Handle allocation-related queries with product name support"""
    try:
        # Extract numbers from the query
        numbers = re.findall(r'\d+', query)
        
        if len(numbers) < 1:
            return {
                "type": "error",
                "message": "Please specify units to allocate. Examples:\n• 'Allocate 1500 units'\n• 'Allocate 1000 units of Baby Formula'\n• 'Distribute 500 units Stay Warm Steel Bowl'"
            }
        
        # Get the units to allocate
        total_units = int(numbers[0])
        
        # Function to find product by name or ID
        def find_product_by_name_or_id(query, sales_df, numbers):
            """Find product by name fuzzy matching or exact ID"""
            
            # First check if there's a product ID in numbers (excluding the units)
            product_id_candidate = None
            if len(numbers) >= 2:
                # Check if second number could be a product ID (typically longer)
                for num_str in numbers[1:]:
                    num = int(num_str)
                    if len(num_str) > 2:  # Product IDs are typically longer
                        product_id_candidate = num
                        break
            
            # If we have a product ID candidate, try to find it
            if product_id_candidate:
                product_match = sales_df[sales_df['product_id'] == product_id_candidate]
                if not product_match.empty:
                    return product_id_candidate, product_match['product_name'].iloc[0].strip()
            
            # Try to find by product name (fuzzy matching)
            query_lower = query.lower()
            
            # Remove common words that might interfere with matching
            stop_words = ['allocate', 'distribute', 'units', 'of', 'for', 'to', 'the', 'and', 'or', 'with', 'in', 'is', 'are', 'a', 'an']
            # Also remove numbers from the query for name matching
            query_words = []
            for word in query_lower.split():
                if word not in stop_words and not word.isdigit() and len(word) > 2:
                    query_words.append(word)
            
            if not query_words:
                return None, None
            
            # Get unique products
            unique_products = sales_df[['product_id', 'product_name']].drop_duplicates()
            
            best_match = None
            best_score = 0
            
            for _, row in unique_products.iterrows():
                product_name = str(row['product_name']).lower().strip()
                
                # Calculate match score based on how many query words are found in product name
                score = 0
                for word in query_words:
                    if word in product_name:
                        score += len(word)  # Longer matches get higher scores
                
                # Bonus for exact substring match
                query_joined = ' '.join(query_words)
                if query_joined in product_name:
                    score += len(query_joined) * 2
                
                # Extra bonus for close matches
                if any(word in product_name for word in query_words) and len(query_words) > 1:
                    matching_words = sum(1 for word in query_words if word in product_name)
                    if matching_words >= len(query_words) * 0.5:  # At least 50% of words match
                        score += 10
                
                if score > best_score and score > 3:  # Minimum threshold
                    best_score = score
                    best_match = row
            
            if best_match is not None:
                return int(best_match['product_id']), best_match['product_name'].strip()
            
            return None, None
        
        # Load sales data
        try:
            sales_df = pd.read_csv('dataset/salesData.csv')
        except:
            return {
                "type": "error",
                "message": "Unable to load sales data for product matching"
            }
        
        # Try to find product by name or ID
        product_id, product_name = find_product_by_name_or_id(query, sales_df, numbers)
        
        # If no specific product found, use the most popular product
        if product_id is None:
            try:
                # Get top products by total sales
                top_products_csv = sales_df.groupby(['product_id', 'product_name'])['units_sold'].sum().sort_values(ascending=False).head(10)
                
                # Try each top product to find one that works with allocation API
                for (test_product_id, test_product_name), sales_count in top_products_csv.items():
                    try:
                        # Test allocation API with this product
                        test_result = prediction_api.get_inventory_allocation_recommendations(
                            total_units=100,  # Small test allocation
                            product_id=test_product_id
                        )
                        if "error" not in test_result:
                            product_id = test_product_id
                            product_name = test_product_name.strip()
                            break
                    except:
                        continue
                
                # If still no product found, use the most popular one anyway
                if product_id is None and not top_products_csv.empty:
                    first_product = top_products_csv.index[0]
                    product_id = first_product[0]
                    product_name = first_product[1].strip()
                        
            except Exception as e:
                print(f"Error finding popular product: {e}")
                # Final fallback
                product_id = 477344
                product_name = "Default Product"
        
        # Get product name for better display (if not already found through name matching)
        if product_name == "Default Product" or not product_name:
            try:
                products = prediction_api.get_available_products()
                product_info = next((p for p in products if p['product_id'] == product_id), None)
                if product_info:
                    product_name = product_info['product_name']
                else:
                    product_name = f"Product {product_id}"
            except:
                product_name = f"Product {product_id}"
        
        # Get allocation recommendations
        result = prediction_api.get_inventory_allocation_recommendations(
            total_units=total_units,
            product_id=product_id
        )
        
        if "error" in result:
            return {
                "type": "error",
                "message": f"Allocation failed for '{product_name}': {result['error']}"
            }
        
        # Add product name to the result for better display
        result['product_name'] = product_name
        result['product_id'] = product_id
        
        # Determine message based on whether product was specified or auto-selected
        if "of" in query.lower() or any(word in query.lower() for word in ["baby", "steel", "bowl", "wash", "formula", "net", "soap"]):
            message = f"Smart allocation for {total_units} units of '{product_name}' across demanding cities:"
        else:
            message = f"Smart allocation for {total_units} units of '{product_name}' (auto-selected popular product) across demanding cities:"
        
        return {
            "type": "allocation",
            "message": message,
            "data": result,
            "query": query
        }
        
    except Exception as e:
        return {
            "type": "error",
            "message": f"Failed to process allocation query: {str(e)}"
        }

def handle_prediction_query(query):
    """Handle prediction-related queries"""
    try:
        # Extract numbers from query
        numbers = re.findall(r'\d+', query)
        
        # Separate product IDs from days ahead parameter
        product_id_candidate = None
        days_ahead = 1  # Default value
        
        for num_str in numbers:
            num = int(num_str)
            if len(num_str) <= 2 and num <= 30:
                # This could be days ahead parameter
                days_ahead = num
            else:
                # This is likely a product ID
                product_id_candidate = num
        
        # Check if user specified a city
        cities = ['delhi', 'mumbai', 'bangalore', 'chennai', 'hyderabad', 'pune', 'kolkata', 'noida', 'gurugram', 'ahmedabad', 'jaipur', 'lucknow', 'kanpur', 'indore', 'surat', 'patna', 'bhopal', 'goa', 'kochi', 'nashik', 'vadodara', 'rajkot', 'vijayawada', 'coimbatore', 'guwahati', 'ranchi', 'nagpur', 'dehradun', 'chandigarh', 'ludhiana', 'jalandhar', 'meerut', 'agra', 'bareilly', 'gwalior', 'raipur', 'haridwar', 'rishikesh', 'bhiwadi', 'jodhpur', 'udaipur', 'kota', 'visakhapatnam', 'jamshedpur', 'pondicherry', 'patiala', 'kharar']
        found_city = None
        for city in cities:
            if city in query.lower():
                found_city = city
                break
        
        # Function to find product by name or ID
        def find_product_by_name_or_id(query, sales_df, product_id_candidate):
            """Find product by name fuzzy matching or exact ID"""
            # First try to find by product ID if we have a candidate
            if product_id_candidate:
                product_match = sales_df[sales_df['product_id'] == product_id_candidate]
                if not product_match.empty:
                    return product_id_candidate, product_match['product_name'].iloc[0].strip()
            
            # Try to find by product name (fuzzy matching)
            query_lower = query.lower()
            
            # Remove common words that might interfere with matching
            stop_words = ['predict', 'demand', 'for', 'product', 'show', 'get', 'what', 'is', 'the', 'of', 'in', 'with', 'and', 'or']
            query_words = [word for word in query_lower.split() if word not in stop_words and len(word) > 2]
            
            if not query_words:
                return None, None
            
            # Get unique products
            unique_products = sales_df[['product_id', 'product_name']].drop_duplicates()
            
            best_match = None
            best_score = 0
            
            for _, row in unique_products.iterrows():
                product_name = str(row['product_name']).lower().strip()
                
                # Calculate match score based on how many query words are found in product name
                score = 0
                for word in query_words:
                    if word in product_name:
                        score += len(word)  # Longer matches get higher scores
                
                # Bonus for exact substring match
                query_joined = ' '.join(query_words)
                if query_joined in product_name:
                    score += len(query_joined) * 2
                
                if score > best_score and score > 3:  # Minimum threshold
                    best_score = score
                    best_match = row
            
            if best_match is not None:
                return int(best_match['product_id']), best_match['product_name'].strip()
            
            return None, None
        
        # Load sales data
        sales_df = pd.read_csv('dataset/salesData.csv')
        
        # Try to find product by name or ID
        product_id, product_name = find_product_by_name_or_id(query, sales_df, product_id_candidate)
        
        if product_id is not None:
            # Get all cities where this product is sold
            try:
                product_cities = sales_df[sales_df['product_id'] == product_id]['city_name'].unique()
                
                if len(product_cities) == 0:
                    return {
                        "type": "error",
                        "message": f"Product '{product_name}' (ID: {product_id}) not found in sales data"
                    }
                
                # Get predictions for all cities
                city_predictions = []
                total_predicted_demand = 0
                
                for city in sorted(product_cities):
                    try:
                        result = prediction_api.predict_product_demand(
                            product_id=product_id,
                            city_name=city.lower(),
                            days_ahead=days_ahead
                        )
                        
                        if "error" not in result:
                            city_predictions.append({
                                'city_name': city,
                                'predicted_demand': result['predicted_demand'],
                                'current_stock': result['current_stock'],
                                'stock_days_remaining': result.get('stock_days_remaining', 0),
                                'recent_avg_sales': result.get('recent_avg_sales', 0)
                            })
                            total_predicted_demand += result['predicted_demand']
                    except:
                        continue
                
                if not city_predictions:
                    return {
                        "type": "error",
                        "message": f"Unable to generate predictions for product '{product_name}' (ID: {product_id})"
                    }
                
                # Sort by predicted demand (highest first)
                city_predictions.sort(key=lambda x: x['predicted_demand'], reverse=True)
                
                # Generate appropriate message based on days ahead
                if days_ahead == 1:
                    time_frame = "tomorrow"
                else:
                    time_frame = f"next {days_ahead} days"
                
                return {
                    "type": "city_wise_prediction",
                    "message": f"City-wise demand predictions for '{product_name}' (Product {product_id}) for {time_frame}:",
                    "data": {
                        "product_id": product_id,
                        "product_name": product_name,
                        "days_ahead": days_ahead,
                        "time_frame": time_frame,
                        "total_predicted_demand": total_predicted_demand,
                        "total_cities": len(city_predictions),
                        "city_predictions": city_predictions
                    },
                    "query": query
                }
                
            except Exception as e:
                return {
                    "type": "error",
                    "message": f"Failed to get city-wise predictions: {str(e)}"
                }
        
        # Original single city prediction logic for ID-based queries
        elif found_city and product_id_candidate:
            
            result = prediction_api.predict_product_demand(
                product_id=product_id_candidate,
                city_name=found_city,
                days_ahead=days_ahead
            )
            
            if "error" in result:
                return {
                    "type": "error",
                    "message": result["error"]
                }
            
            # Generate appropriate message based on days ahead
            if days_ahead == 1:
                time_frame = "tomorrow"
            else:
                time_frame = f"next {days_ahead} days"
            
            return {
                "type": "prediction",
                "message": f"Demand prediction for product {product_id_candidate} in {found_city.title()} for {time_frame}:",
                "data": {**result, "days_ahead": days_ahead, "time_frame": time_frame},
                "query": query
            }
        
        else:
            return {
                "type": "error",
                "message": "Please specify a product ID or product name for predictions. Examples:\n• 'Predict demand for product 477344'\n• 'Predict demand for Stay Warm Steel Bowl'\n• 'Predict demand for baby wash for 7 days'\n• 'Show demand for mosquito net for 15 days'\n• 'Demand prediction for product 477344 for 3 days'"
            }
        
    except Exception as e:
        return {
            "type": "error",
            "message": f"Failed to process prediction query: {str(e)}"
        }

def handle_analytics_query(query):
    """Handle analytics-related queries"""
    try:
        result = prediction_api.get_underperforming_cities(days=7)
        
        if "error" in result:
            return {
                "type": "error",
                "message": result["error"]
            }
        
        return {
            "type": "analytics",
            "message": "Underperforming cities analysis:",
            "data": result,
            "query": query
        }
        
    except Exception as e:
        return {
            "type": "error",
            "message": f"Failed to process analytics query: {str(e)}"
        }

def handle_restock_query(query):
    """Handle restock-related queries"""
    try:
        # Extract numbers from query for product ID detection
        numbers = re.findall(r'\d+', query)
        
        # Separate product IDs from other numbers
        product_id_candidate = None
        for num_str in numbers:
            num = int(num_str)
            # If it's a large number, likely a product ID
            if len(num_str) > 2:
                product_id_candidate = num
                break
        
        # Function to find product by name or ID (similar to prediction query)
        def find_product_by_name_or_id(query, sales_df, product_id_candidate):
            """Find product by name fuzzy matching or exact ID"""
            # First try to find by product ID if we have a candidate
            if product_id_candidate:
                product_match = sales_df[sales_df['product_id'] == product_id_candidate]
                if not product_match.empty:
                    return product_id_candidate, product_match['product_name'].iloc[0].strip()
            
            # Try to find by product name (fuzzy matching)
            query_lower = query.lower()
            
            # Remove common words that might interfere with matching
            stop_words = ['restock', 'restocking', 'alert', 'analysis', 'show', 'get', 'what', 'is', 'the', 'of', 'in', 'with', 'and', 'or', 'for']
            query_words = [word for word in query_lower.split() if word not in stop_words and len(word) > 2]
            
            if not query_words:
                return None, None
            
            # Get unique products
            unique_products = sales_df[['product_id', 'product_name']].drop_duplicates()
            
            best_match = None
            best_score = 0
            
            for _, row in unique_products.iterrows():
                product_name = str(row['product_name']).lower().strip()
                
                # Calculate match score based on how many query words are found in product name
                score = 0
                for word in query_words:
                    if word in product_name:
                        score += len(word)  # Longer matches get higher scores
                
                # Bonus for exact substring match
                query_joined = ' '.join(query_words)
                if query_joined in product_name:
                    score += len(query_joined) * 2
                
                if score > best_score and score > 3:  # Minimum threshold
                    best_score = score
                    best_match = row
            
            if best_match is not None:
                return int(best_match['product_id']), best_match['product_name'].strip()
            
            return None, None
        
        # Check if user specified a product
        product_id = None
        product_name = None
        
        # Load sales data for product matching
        try:
            sales_df = pd.read_csv('dataset/salesData.csv')
            product_id, product_name = find_product_by_name_or_id(query, sales_df, product_id_candidate)
        except:
            pass
        
        # Get restock alerts
        result = prediction_api.get_restock_alerts(days_threshold=7, limit=50)
        
        if "error" in result:
            return {
                "type": "error",
                "message": result["error"]
            }
        
        # If product specified, filter restock alerts for that product
        if product_id is not None:
            original_alerts = result.get('restock_alerts', [])
            product_alerts = [alert for alert in original_alerts if alert.get('product_id') == product_id]
            
            if not product_alerts:
                return {
                    "type": "error",
                    "message": f"No restock alerts found for product '{product_name}' (ID: {product_id}). This product may have sufficient stock levels."
                }
            
            # Update result with filtered data
            result['restock_alerts'] = product_alerts
            result['total_alerts'] = len(product_alerts)
            result['critical_count'] = len([alert for alert in product_alerts if alert.get('severity') == 'CRITICAL'])
            
            return {
                "type": "product_restock",
                "message": f"📧 Restock alerts for '{product_name}' (Product {product_id}):",
                "data": result,
                "query": query,
                "show_email_button": True,
                "product_id": product_id,
                "product_name": product_name
            }
        
        # General restock alerts (no specific product)
        return {
            "type": "restock",
            "message": "📧 Restock alerts with email interface demo:",
            "data": result,
            "query": query,
            "show_email_button": True
        }
        
    except Exception as e:
        return {
            "type": "error",
            "message": f"Failed to process restock query: {str(e)}"
        }

def handle_city_performance_query(query):
    """Handle city performance-related queries"""
    try:
        # Extract days parameter from query (similar to prediction query logic)
        numbers = re.findall(r'\d+', query)
        days_param = 30  # Default to 30 days
        
        # Look for days parameter (number with 1-2 digits, <= 30)
        for num_str in numbers:
            num = int(num_str)
            if len(num_str) <= 2 and num <= 30 and num > 0:
                days_param = num
                break
        
        # Extract city names from query
        cities = ['delhi', 'mumbai', 'bangalore', 'chennai', 'hyderabad', 'pune', 'kolkata', 'noida', 'gurugram', 'ahmedabad', 'jaipur', 'lucknow', 'kanpur', 'indore', 'surat', 'patna', 'bhopal', 'goa', 'kochi', 'nashik', 'vadodara', 'rajkot', 'vijayawada', 'coimbatore', 'guwahati', 'ranchi', 'nagpur', 'dehradun', 'chandigarh', 'ludhiana', 'jalandhar', 'meerut', 'agra', 'bareilly', 'gwalior', 'raipur', 'haridwar', 'rishikesh', 'bhiwadi', 'jodhpur', 'udaipur', 'kota', 'visakhapatnam', 'jamshedpur', 'pondicherry', 'patiala', 'kharar', 'rest of india']
        
        found_city = None
        for city in cities:
            if city in query.lower():
                found_city = city
                break
        
        # Get city performance data
        if found_city:
            # Single city performance
            try:
                # Get sales data for the specific city
                sales_df = pd.read_csv('dataset/salesData.csv')
                
                # Ensure city_name column is string type and handle case insensitive comparison
                sales_df['city_name'] = sales_df['city_name'].astype(str)
                city_data = sales_df[sales_df['city_name'].str.lower() == found_city.lower()]
                
                # Apply date filtering based on days parameter
                try:
                    city_data['date'] = pd.to_datetime(city_data['date'])
                    cutoff_date = city_data['date'].max() - pd.Timedelta(days=days_param-1)
                    city_data = city_data[city_data['date'] >= cutoff_date]
                except:
                    # If date filtering fails, continue with all available data
                    pass
                
                if city_data.empty:
                    return {
                        "type": "error",
                        "message": f"No performance data found for {found_city.title()} in the last {days_param} days"
                    }
                
                # Calculate city metrics - ensure numeric columns are properly handled and clean corrupted data
                # Clean and convert numeric columns
                def safe_numeric_conversion(series, default_value=0):
                    """Safely convert series to numeric, handling corrupted data"""
                    try:
                        # Convert to numeric, coercing errors to NaN
                        numeric_series = pd.to_numeric(series, errors='coerce')
                        # Fill NaN values with default
                        numeric_series = numeric_series.fillna(default_value)
                        return numeric_series
                    except:
                        # If all fails, return series of default values
                        return pd.Series([default_value] * len(series))
                
                # Clean the numeric columns
                city_data['units_sold_clean'] = safe_numeric_conversion(city_data['units_sold'], 0)
                city_data['gmv_clean'] = safe_numeric_conversion(city_data['gross_merchandise_value'], 0)
                if 'gross_selling_value' in city_data.columns:
                    city_data['gsv_clean'] = safe_numeric_conversion(city_data['gross_selling_value'], 0)
                else:
                    city_data['gsv_clean'] = 0
                
                # Calculate metrics with cleaned data
                total_units = int(city_data['units_sold_clean'].sum())
                total_gmv = float(city_data['gmv_clean'].sum())
                total_gsv = float(city_data['gsv_clean'].sum()) if 'gross_selling_value' in city_data.columns else 0.0
                unique_products = int(city_data['product_id'].nunique())
                unique_orders = int(city_data['internal_client_id'].nunique()) if 'internal_client_id' in city_data.columns else 0
                
                # Top products in this city - handle missing values and corrupted data
                try:
                    # Create a safe aggregation that handles corrupted data
                    city_data_clean = city_data.copy()
                    city_data_clean['units_sold_agg'] = city_data['units_sold_clean']
                    city_data_clean['gmv_agg'] = city_data['gmv_clean']
                    
                    top_products = city_data_clean.groupby(['product_id', 'product_name']).agg({
                        'units_sold_agg': 'sum',
                        'gmv_agg': 'sum'
                    }).reset_index()
                    
                    # Rename columns for consistency
                    top_products = top_products.rename(columns={
                        'units_sold_agg': 'units_sold',
                        'gmv_agg': 'gross_merchandise_value'
                    })
                    
                    top_products = top_products.sort_values('units_sold', ascending=False).head(10)
                except Exception as e:
                    print(f"Error creating top products: {e}")
                    # Create empty dataframe with correct structure
                    top_products = pd.DataFrame(columns=['product_id', 'product_name', 'units_sold', 'gross_merchandise_value'])
                
                # Daily performance (convert date column safely)
                try:
                    city_data['date'] = pd.to_datetime(city_data['date'])
                    city_data_daily = city_data.copy()
                    city_data_daily['units_sold_daily'] = city_data['units_sold_clean']
                    city_data_daily['gmv_daily'] = city_data['gmv_clean']
                    
                    daily_performance = city_data_daily.groupby('date').agg({
                        'units_sold_daily': 'sum',
                        'gmv_daily': 'sum'
                    }).reset_index()
                    
                    # Rename columns for consistency
                    daily_performance = daily_performance.rename(columns={
                        'units_sold_daily': 'units_sold',
                        'gmv_daily': 'gross_merchandise_value'
                    })
                    
                    daily_performance = daily_performance.sort_values('date')
                except Exception as e:
                    print(f"Error creating daily performance: {e}")
                    # If date conversion fails, create empty performance data
                    daily_performance = pd.DataFrame(columns=['date', 'units_sold', 'gross_merchandise_value'])
                
                return {
                    "type": "single_city_performance",
                    "message": f"📊 Performance analysis for {found_city.title()} (Last {days_param} days):",
                    "data": {
                        "city_name": found_city.title(),
                        "total_units": total_units,
                        "total_gmv": total_gmv,
                        "total_gsv": total_gsv,
                        "unique_products": unique_products,
                        "unique_orders": unique_orders,
                        "top_products": top_products.to_dict('records'),
                        "daily_performance": daily_performance.to_dict('records'),
                        "days_analyzed": days_param
                    },
                    "query": query
                }
                
            except Exception as e:
                return {
                    "type": "error",
                    "message": f"Failed to get performance data for {found_city}: {str(e)}"
                }
        
        else:
            # All cities performance
            try:
                # Get city performance data from database using the days parameter
                city_performance = db.get_city_performance(days=days_param)
                
                if city_performance.empty:
                    return {
                        "type": "error", 
                        "message": f"No city performance data available for the last {days_param} days"
                    }
                
                # Sort by total units sold
                city_performance = city_performance.sort_values('total_units', ascending=False)
                
                return {
                    "type": "city_performance",
                    "message": f"📊 City performance analysis (Last {days_param} days):",
                    "data": {
                        "total_cities": len(city_performance),
                        "city_performance": city_performance.to_dict('records'),
                        "days_analyzed": days_param
                    },
                    "query": query
                }
                
            except Exception as e:
                return {
                    "type": "error",
                    "message": f"Failed to get city performance data: {str(e)}"
                }
        
    except Exception as e:
        return {
            "type": "error",
            "message": f"Failed to process city performance query: {str(e)}"
        }



def handle_top_products_query(query):
    """Handle top products-related queries"""
    print(f"DEBUG: In handle_top_products_query with query: '{query}'")  # Debug line
    try:
        # Extract number from query to determine how many top products to show
        numbers = re.findall(r'\b\d+\b', query)
        
        # Default to 10 top products if no number specified
        limit = 10
        
        # Find a reasonable number from the query (typically between 3-50)
        for num_str in numbers:
            num = int(num_str)
            if 3 <= num <= 50:  # Reasonable range for top products
                limit = num
                break
        
        # Extract days from query for time period (optional)
        days = 30  # Default to last 30 days
        
        # Look for time-related keywords
        if 'week' in query.lower() or '7 day' in query.lower():
            days = 7
        elif '15 day' in query.lower():
            days = 15
        elif 'month' in query.lower() or '30 day' in query.lower():
            days = 30
        elif '60 day' in query.lower():
            days = 60
        elif '90 day' in query.lower():
            days = 90
        
        # Check for specific time period numbers
        for num_str in numbers:
            num = int(num_str)
            if 'day' in query.lower() and 7 <= num <= 90:  # Time period range
                days = num
                break
        
        # Get top products from database
        top_products = db.get_top_selling_products(days=days, limit=limit)
        
        if top_products.empty:
            return {
                "type": "error",
                "message": f"No product sales data available for the last {days} days"
            }
        
        # Enhance the data with additional metrics
        try:
            # Load sales data for additional calculations
            sales_df = pd.read_csv('dataset/salesData.csv')
            sales_df['date'] = pd.to_datetime(sales_df['date'])
            
            # Filter for the same time period
            from datetime import datetime, timedelta
            start_date = datetime.now().date() - timedelta(days=days)
            recent_sales = sales_df[sales_df['date'].dt.date >= start_date]
            
            # Calculate GMV for each product
            product_metrics = recent_sales.groupby(['product_id', 'product_name']).agg({
                'units_sold': 'sum',
                'gross_merchandise_value': lambda x: pd.to_numeric(x.astype(str).str.replace(',', ''), errors='coerce').sum(),
                'city_name': 'nunique'  # Number of cities where product is sold
            }).reset_index()
            
            product_metrics.columns = ['product_id', 'product_name', 'total_units', 'total_gmv', 'cities_count']
            
            # Sort by total units and take top N
            product_metrics = product_metrics.sort_values('total_units', ascending=False).head(limit)
            
            # Calculate percentages
            total_units_all = product_metrics['total_units'].sum()
            product_metrics['market_share'] = (product_metrics['total_units'] / total_units_all * 100).round(2)
            
        except Exception as e:
            print(f"Error calculating enhanced metrics: {e}")
            # Fallback to basic data
            product_metrics = top_products.groupby(['product_id', 'product_name']).agg({
                'total_sales': 'sum'
            }).reset_index()
            product_metrics.columns = ['product_id', 'product_name', 'total_units']
            product_metrics['total_gmv'] = 0
            product_metrics['cities_count'] = 1
            product_metrics['market_share'] = (product_metrics['total_units'] / product_metrics['total_units'].sum() * 100).round(2)
        
        return {
            "type": "top_products",
            "message": f"🏆 Top {limit} products analysis (Last {days} days):",
            "data": {
                "limit": limit,
                "days_analyzed": days,
                "total_products_analyzed": len(product_metrics),
                "products": product_metrics.to_dict('records'),
                "total_units_all_products": int(product_metrics['total_units'].sum()),
                "total_gmv_all_products": float(product_metrics['total_gmv'].sum()) if 'total_gmv' in product_metrics.columns else 0
            },
            "query": query
        }
        
    except Exception as e:
        return {
            "type": "error",
            "message": f"Failed to process top products query: {str(e)}"
        }


@app.route('/api/send_discount_email', methods=['POST'])
def send_discount_email():
    """Send discount trigger emails for overstocked products"""
    try:
        from email_service import send_alert
        
        # Get the current overstocked analysis data
        # We'll use a simple query to get the overstocked data
        query_result = handle_unsold_products_query("show unsold products")
        
        if query_result.get("type") == "error":
            return jsonify({
                "success": False,
                "message": query_result.get("message", "Failed to get overstocked data")
            })
        
        data = query_result.get("data", {})
        city_summary = data.get("city_summary", [])
        overstocked_items = data.get("overstocked_items", [])
        
        if not city_summary:
            return jsonify({
                "success": False,
                "message": "No overstocked products found to trigger discounts for"
            })
        
        sent_emails = []
        failed_emails = []
        
        # Send discount trigger email for each city with overstocked items
        for city_data in city_summary[:10]:  # Limit to top 10 cities
            city_name = city_data.get('city_name', 'Unknown').title()
            total_excess_stock = int(city_data.get('total_excess_stock', 0))
            affected_products = int(city_data.get('affected_products', 0))
            
            if total_excess_stock <= 0:
                continue
            
            # Get products for this city
            city_products = [item for item in overstocked_items if item.get('city_name', '').lower() == city_name.lower()]
            top_products = sorted(city_products, key=lambda x: x.get('excess_stock', 0), reverse=True)[:5]
            
            # Create product list for email
            product_list = ""
            for i, product in enumerate(top_products, 1):
                product_name = product.get('product_name', 'Unknown Product')[:40]
                excess_stock = int(product.get('excess_stock', 0))
                current_stock = int(product.get('current_stock', 0))
                total_sales = int(product.get('total_sales', 0))
                product_list += f"\n{i}. {product_name}\n   - Current Stock: {current_stock} units\n   - Sales (30 days): {total_sales} units\n   - Excess Stock: {excess_stock} units\n"
            
            subject = f"DISCOUNT TRIGGER: {city_name} - Overstocked Products Alert"
            
            discount_message = f"""
DISCOUNT TRIGGER ALERT - {city_name}

Dear Marketing & Sales Team,

Overstocked inventory detected for {city_name} warehouse requires immediate discount strategy.

SUMMARY:
- Total Excess Stock: {total_excess_stock} units
- Affected Products: {affected_products} items
- Recommended Action: Implement discount campaigns

TOP OVERSTOCKED PRODUCTS:{product_list}

RECOMMENDED DISCOUNT STRATEGY:

1. IMMEDIATE ACTIONS (24-48 hours):
   □ Launch 15-25% discount on overstocked items
   □ Create flash sale campaigns
   □ Notify customers via app notifications
   □ Update pricing in inventory system

2. MARKETING ACTIVITIES:
   □ Social media promotion campaigns
   □ Email marketing to local customers
   □ Partner with local delivery apps
   □ Bundle offers with popular products

3. TRACKING & MONITORING:
   □ Monitor daily sales velocity
   □ Adjust discount percentages based on response
   □ Track inventory reduction progress
   □ Report results after 7 days

PRIORITY: HIGH - Implement discounts within 24 hours

Would you like to trigger discounts for these overstocked products?

Alert ID: QC-DISCOUNT-{datetime.now().strftime('%Y%m%d%H%M%S')}-{city_name.upper()}

Generated: {datetime.now().strftime('%Y-%m-%d at %H:%M:%S')}

Please confirm discount implementation by replying to this email.

Best regards,
Quick Commerce AI Inventory System
            """
            
            # Send the email using the email service
            email_success = send_alert(
                alert_type=f"Discount Trigger Required - {city_name}",
                alert_message=discount_message,
                severity="INFO"
            )
            
            if email_success:
                sent_emails.append(city_name)
            else:
                failed_emails.append(city_name)
        
        # Prepare response message
        if sent_emails and not failed_emails:
            message = f"✅ Discount trigger emails sent successfully for {len(sent_emails)} cities: {', '.join(sent_emails)}"
            success = True
        elif sent_emails and failed_emails:
            message = f"⚠️ Partial success: Emails sent for {len(sent_emails)} cities ({', '.join(sent_emails)}). Failed for: {', '.join(failed_emails)}"
            success = True
        else:
            message = f"❌ Failed to send emails for all {len(failed_emails)} cities: {', '.join(failed_emails)}"
            success = False
        
        return jsonify({
            "success": success,
            "message": message,
            "sent_emails": sent_emails,
            "failed_emails": failed_emails,
            "total_cities": len(city_summary)
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"❌ Email system error: {str(e)}"
        })


@app.route('/api/send_email', methods=['POST'])
def send_email():
    """Send email alerts for restocking requirements"""
    try:
        from email_service import send_alert
        
        # Get the current restock analysis data
        result = prediction_api.get_restock_alerts(days_threshold=7, limit=50)
        
        if "error" in result:
            return jsonify({
                "success": False,
                "message": result["error"]
            })
        
        restock_alerts = result.get('restock_alerts', [])
        all_cities = []
        sent_emails = []
        failed_emails = []
        
        # Group alerts by city - get ALL cities displayed in the table
        city_alerts = {}
        for alert in restock_alerts:
            city = alert.get('city_name', alert.get('city', 'Unknown'))
            if city not in city_alerts:
                city_alerts[city] = []
            city_alerts[city].append(alert)
        
        # Get all cities that have alerts (displayed in the table)
        all_cities = list(city_alerts.keys())
        
        # Send email for each city displayed in the table
        for city in all_cities:
            city_name = city.title()
            
            # Determine severity based on city's alerts
            city_alert_list = city_alerts[city]
            has_critical = any(alert.get('severity') == 'CRITICAL' for alert in city_alert_list)
            has_warning = any(alert.get('severity') == 'WARNING' for alert in city_alert_list)
            
            # Set severity for email
            if has_critical:
                severity = "CRITICAL"
                urgency_text = "CRITICAL - Immediate action required"
                stock_level_text = "Less than 2 days remaining"
            elif has_warning:
                severity = "WARNING" 
                urgency_text = "WARNING - Action needed soon"
                stock_level_text = "Low stock levels detected"
            else:
                severity = "INFO"
                urgency_text = "INFO - Monitor closely"
                stock_level_text = "Stock levels require attention"
            
            subject = f"RESTOCKING ALERT: {city_name} - {severity}"
            
            alert_message = f"""
RESTOCKING ALERT - {city_name}

Dear Procurement Team,

Inventory levels detected for {city_name} warehouse require attention.

Stock level: {stock_level_text} - {urgency_text}

REQUIRED ACTIONS:

1. Generate PO for {city_name} warehouse

2. Contact suppliers for expedited delivery

3. Coordinate with warehouse team for receiving

4. Update inventory tracking systems

CHECKLIST:

□ Generate and submit PO

□ Confirm supplier availability

□ Notify warehouse team

□ Track delivery status

Alert ID: QC-{datetime.now().strftime('%Y%m%d%H%M%S')}-{city_name.upper()}

Generated: {datetime.now().strftime('%Y-%m-%d at %H:%M:%S')}

Please confirm completion by replying to this email.

Best regards,
Quick Commerce AI System
            """
            
            # Send the email using the email service
            email_success = send_alert(
                alert_type=f"Restocking Required - {city_name}",
                alert_message=alert_message,
                severity=severity
            )
            
            if email_success:
                sent_emails.append(city_name)
            else:
                failed_emails.append(city_name)
        
        # Prepare response message
        if sent_emails and not failed_emails:
            message = f"✅ Restocking alert emails sent successfully for {len(sent_emails)} cities: {', '.join(sent_emails)}"
            success = True
        elif sent_emails and failed_emails:
            message = f"⚠️ Partial success: Emails sent for {len(sent_emails)} cities ({', '.join(sent_emails)}). Failed for: {', '.join(failed_emails)}"
            success = True
        else:
            message = f"❌ Failed to send emails for all {len(failed_emails)} cities: {', '.join(failed_emails)}"
            success = False
        
        return jsonify({
            "success": success,
            "message": message,
            "sent_emails": sent_emails,
            "failed_emails": failed_emails,
            "total_cities": len(all_cities)
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"❌ Email system error: {str(e)}"
        })


@app.route('/api/send_unsold_products_email', methods=['POST'])
def send_unsold_products_email():
    """Send email report for unsold/overstocked products"""
    try:
        from email_service import send_alert
        
        # Get the current unsold products data
        query_result = handle_unsold_products_query("show unsold products")
        
        if query_result.get("type") == "error":
            return jsonify({
                "success": False,
                "message": query_result.get("message", "Failed to get unsold products data")
            })
        
        data = query_result.get("data", {})
        
        # Prepare email content
        email_subject = f"� URGENT: Implement Discounts to Clear {data.get('total_excess_stock', 0):,} Units - {datetime.now().strftime('%Y-%m-%d')}"
        
        email_message = f"""
Dear Quick Commerce Team,

🚨 URGENT ACTION REQUIRED - Unsold Products Analysis Report

📊 CRITICAL INVENTORY SUMMARY
• Analysis Period: Last {data.get('analysis_period', 30)} days
• Total Excess Stock: {data.get('total_excess_stock', 0):,} units
• Affected Cities: {data.get('total_affected_cities', 0)}
• Affected Products: {data.get('total_affected_products', 0)}

🏙️ TOP AFFECTED CITIES (Immediate Action Required):
"""
        
        # Add city summary
        city_summary = data.get('city_summary', [])[:5]  # Top 5 cities
        for i, city in enumerate(city_summary, 1):
            email_message += f"{i}. {city.get('city_name', 'Unknown').upper()}: {city.get('total_excess_stock', 0):,} excess units\n"
        
        email_message += f"""

� IMMEDIATE DISCOUNT STRATEGY TO CLEAR STOCK:

🎯 RECOMMENDED ACTIONS (Implement within 24 hours):
✓ Apply 20-35% discounts on all overstocked products
✓ Launch flash sales campaigns for slow-moving inventory
✓ Create bundle offers combining overstocked items with popular products
✓ Implement "Buy 2 Get 1 Free" offers for excess stock items
✓ Send targeted promotional emails to customers in affected cities
✓ Push app notifications for location-based discount offers

🚀 SALES ACCELERATION TACTICS:
✓ Partner with delivery apps for exclusive discount campaigns
✓ Offer free delivery for overstocked product purchases
✓ Create limited-time "Clearance Sale" sections
✓ Use social media advertising for local inventory clearance
✓ Implement dynamic pricing to move stock faster

📈 EXPECTED OUTCOMES:
• Reduce excess inventory by 60-80% within 7 days
• Improve cash flow through accelerated stock turnover
• Prevent inventory obsolescence and storage costs
• Increase customer acquisition through attractive offers

⏰ TIME-SENSITIVE: Stock clearance campaigns should begin immediately to maximize effectiveness and minimize holding costs.

Report Generated: {datetime.now().strftime('%Y-%m-%d at %H:%M:%S')}
Status: ACTION REQUIRED - No confirmation needed, proceed with discount implementation

Best regards,
Quick Commerce AI Analysis System
"""
        
        # Send the email
        email_success = send_alert(
            alert_type=email_subject,
            alert_message=email_message,
            severity="INFO"
        )
        
        if email_success:
            return jsonify({
                "success": True,
                "message": "� Urgent discount action email sent successfully! Immediate implementation recommended."
            })
        else:
            return jsonify({
                "success": False,
                "message": "Failed to send email report"
            })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "message": f"❌ Email system error: {str(e)}"
        })


@app.errorhandler(404)
def page_not_found(e):
    return render_template('error.html', error="Page not found"), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('error.html', error="Internal server error"), 500

if __name__ == '__main__':
    print("Starting Quick Commerce Demand Prediction Web Application...")
    print("Dashboard: http://localhost:5001")
    print("Predictions: http://localhost:5001/predict")
    print("Allocation: http://localhost:5001/allocation")
    print("Analytics: http://localhost:5001/analytics")
    print("Chat Interface: http://localhost:5001/chat")
    app.run(debug=True, host='0.0.0.0', port=5001)