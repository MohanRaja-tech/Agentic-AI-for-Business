#!/usr/bin/env python3
"""
Test script for the enhanced unsold products functionality with limit support
"""

import sys
import os
sys.path.append(os.path.dirname(__file__))

from app import handle_unsold_products_query

def test_unsold_products_with_limits():
    """Test the unsold products query handling with different limits"""
    
    print("🧪 Testing Unsold Products with Limit Functionality\n")
    
    # Test queries with different limits
    test_queries = [
        "show unsold products",  # Default limit (50)
        "show top 10 unsold products",  # Limit: 10
        "list top 25 overstocked items",  # Limit: 25
        "show top 5 excess stock",  # Limit: 5
        "display 15 dead stock items",  # Limit: 15
        "show top 100 surplus inventory",  # Limit: 100
        "list 3 overstocked products",  # Limit: 3
    ]
    
    for query in test_queries:
        print(f"📝 Testing query: '{query}'")
        try:
            result = handle_unsold_products_query(query)
            
            if result['type'] == 'error':
                print(f"❌ Error: {result['message']}")
            else:
                data = result['data']
                limit = data.get('limit', 50)
                items_returned = len(data['overstocked_items'])
                
                print(f"✅ Success!")
                print(f"   - Requested Limit: {limit}")
                print(f"   - Items Returned: {items_returned}")
                print(f"   - Analysis Period: {data['analysis_period']} days")
                print(f"   - Total Excess Stock: {data['total_excess_stock']} units")
                print(f"   - Message: {result['message']}")
                
                # Show first few items as sample
                if data['overstocked_items']:
                    print(f"   - Sample Items:")
                    for i, item in enumerate(data['overstocked_items'][:3]):
                        product_name = item['product_name'][:30] + "..." if len(item['product_name']) > 30 else item['product_name']
                        print(f"     {i+1}. {product_name} - City: {item['city_name']} - Excess: {item['excess_stock']} units")
                
        except Exception as e:
            print(f"❌ Exception: {str(e)}")
        
        print("-" * 80)
    
    print("\n🎯 All limit tests completed!")

if __name__ == "__main__":
    test_unsold_products_with_limits()
