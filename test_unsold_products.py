#!/usr/bin/env python3
"""
Test script for the new unsold products functionality
"""

import sys
import os
sys.path.append(os.path.dirname(__file__))

from app import handle_unsold_products_query

def test_unsold_products():
    """Test the unsold products query handling"""
    
    print("🧪 Testing Unsold Products Functionality\n")
    
    # Test queries
    test_queries = [
        "show unsold products",
        "list overstocked items",
        "excess stock analysis",
        "dead stock analysis",
        "show surplus inventory"
    ]
    
    for query in test_queries:
        print(f"📝 Testing query: '{query}'")
        try:
            result = handle_unsold_products_query(query)
            
            if result['type'] == 'error':
                print(f"❌ Error: {result['message']}")
            else:
                data = result['data']
                print(f"✅ Success!")
                print(f"   - Analysis Period: {data['analysis_period']} days")
                print(f"   - Total Excess Stock: {data['total_excess_stock']} units")
                print(f"   - Affected Cities: {data['total_affected_cities']}")
                print(f"   - Affected Products: {data['total_affected_products']}")
                print(f"   - Overstocked Items Found: {len(data['overstocked_items'])}")
                print(f"   - Show Discount Button: {result.get('show_discount_button', False)}")
                
                if data['city_summary']:
                    top_city = data['city_summary'][0]
                    print(f"   - Top Affected City: {top_city['city_name']} ({top_city['total_excess_stock']} excess units)")
                
        except Exception as e:
            print(f"❌ Exception: {str(e)}")
        
        print("-" * 60)
    
    print("\n🎯 All tests completed!")

if __name__ == "__main__":
    test_unsold_products()
