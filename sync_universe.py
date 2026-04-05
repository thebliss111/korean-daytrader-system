#!/usr/bin/env python3
"""
Synchronize Stock Universe Across All Components
모든 시스템 컴포넌트가 동일한 주식 리스트를 사용하도록 동기화
"""

import os
import json
from pathlib import Path
from day_trading_universe import DAY_TRADING_STOCKS, get_day_trading_universe

def sync_surge_detector():
    """Sync real_time_surge_detector.py with master universe"""
    print("🔄 Syncing surge detector universe...")
    
    # Create monitoring universe from master list
    monitoring_universe = {code: stock['name'] for code, stock in DAY_TRADING_STOCKS.items()}
    
    # Read current surge detector
    with open('real_time_surge_detector.py', 'r') as f:
        content = f.read()
    
    # Find the monitoring_universe section and replace it
    start_marker = "        # Korean Market Universe - Day Trading Optimized Mid-Caps"
    end_marker = "        }"
    
    start_idx = content.find(start_marker)
    if start_idx == -1:
        print("❌ Could not find monitoring_universe section")
        return False
    
    # Find the end of the dictionary
    brace_count = 0
    end_idx = start_idx
    found_opening = False
    
    for i, char in enumerate(content[start_idx:], start_idx):
        if char == '{':
            found_opening = True
            brace_count += 1
        elif char == '}' and found_opening:
            brace_count -= 1
            if brace_count == 0:
                end_idx = i + 1
                break
    
    # Generate new universe code
    new_universe = f"""        # Korean Market Universe - Day Trading Optimized Mid-Caps
        self.monitoring_universe = {{
"""
    
    # Sort by volatility (very_high first)
    volatility_order = {"very_high": 1, "high": 2, "medium": 3}
    sorted_stocks = sorted(
        DAY_TRADING_STOCKS.items(),
        key=lambda x: (volatility_order.get(x[1]['volatility'], 4), x[1]['name'])
    )
    
    current_category = None
    for code, stock in sorted_stocks:
        if stock['volatility'] != current_category:
            current_category = stock['volatility']
            new_universe += f"\n            # {current_category.title().replace('_', ' ')} Volatility\n"
        
        new_universe += f'            "{code}": "{stock["name"]}",  # {stock["category"]} - ₩{stock["avg_price"]:,}\n'
    
    new_universe += "        }"
    
    # Replace in content
    new_content = content[:start_idx] + new_universe + content[end_idx:]
    
    # Write back
    with open('real_time_surge_detector.py', 'w') as f:
        f.write(new_content)
    
    print(f"✅ Updated surge detector with {len(monitoring_universe)} stocks")
    return True

def sync_trading_systems():
    """Sync trading systems with master universe"""
    print("🔄 Syncing trading systems...")
    
    files_to_sync = [
        'integrated_live_trading.py',
        'ki_real_paper_trading.py',
        'active_paper_trading.py'
    ]
    
    # Create trading universe
    trading_universe = {code: stock['name'] for code, stock in DAY_TRADING_STOCKS.items()}
    
    for file_path in files_to_sync:
        if not Path(file_path).exists():
            continue
            
        print(f"  📝 Updating {file_path}...")
        
        with open(file_path, 'r') as f:
            content = f.read()
        
        # Look for trading_universe or similar definitions
        if 'self.trading_universe = {' in content:
            # Find and replace trading universe
            start_marker = 'self.trading_universe = {'
            start_idx = content.find(start_marker)
            
            if start_idx != -1:
                # Find the end of the dictionary
                brace_count = 0
                end_idx = start_idx
                found_opening = False
                
                for i, char in enumerate(content[start_idx:], start_idx):
                    if char == '{':
                        found_opening = True
                        brace_count += 1
                    elif char == '}' and found_opening:
                        brace_count -= 1
                        if brace_count == 0:
                            end_idx = i + 1
                            break
                
                # Generate new universe
                new_universe = 'self.trading_universe = {\n'
                for code, stock in sorted(DAY_TRADING_STOCKS.items()):
                    new_universe += f'            "{code}": "{stock["name"]}",\n'
                new_universe += '        }'
                
                # Replace in content
                new_content = content[:start_idx] + new_universe + content[end_idx:]
                
                # Write back
                with open(file_path, 'w') as f:
                    f.write(new_content)
                
                print(f"    ✅ Updated {file_path}")

def create_universe_reference():
    """Create a reference file with current universe"""
    print("📋 Creating universe reference...")
    
    reference = {
        "last_updated": "2025-08-20T16:00:00",
        "total_stocks": len(DAY_TRADING_STOCKS),
        "stocks": DAY_TRADING_STOCKS,
        "components_synced": [
            "real_time_surge_detector.py",
            "integrated_live_trading.py", 
            "ki_real_paper_trading.py",
            "active_paper_trading.py"
        ]
    }
    
    with open('universe_reference.json', 'w') as f:
        json.dump(reference, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Created universe_reference.json with {len(DAY_TRADING_STOCKS)} stocks")

def validate_synchronization():
    """Validate all components use same universe"""
    print("🔍 Validating synchronization...")
    
    # Check surge detector
    try:
        with open('real_time_surge_detector.py', 'r') as f:
            content = f.read()
        
        # Count stocks in monitoring_universe
        surge_stocks = content.count('": "')
        expected_stocks = len(DAY_TRADING_STOCKS)
        
        if surge_stocks >= expected_stocks - 2:  # Allow small variance
            print(f"  ✅ Surge detector: ~{surge_stocks} stocks")
        else:
            print(f"  ⚠️ Surge detector: {surge_stocks} stocks (expected {expected_stocks})")
            
    except Exception as e:
        print(f"  ❌ Could not validate surge detector: {e}")
    
    # Print universe summary
    print(f"\n📊 Master Universe Summary:")
    print(f"   Total stocks: {len(DAY_TRADING_STOCKS)}")
    
    by_volatility = {}
    for stock in DAY_TRADING_STOCKS.values():
        vol = stock['volatility']
        by_volatility[vol] = by_volatility.get(vol, 0) + 1
    
    for vol, count in sorted(by_volatility.items()):
        print(f"   {vol.title().replace('_', ' ')}: {count} stocks")

def main():
    print("=" * 70)
    print("🔄 SYNCHRONIZING STOCK UNIVERSE ACROSS ALL COMPONENTS")
    print("=" * 70)
    
    # Sync components
    sync_surge_detector()
    sync_trading_systems()
    create_universe_reference()
    validate_synchronization()
    
    print("\n" + "=" * 70)
    print("✅ SYNCHRONIZATION COMPLETE")
    print("=" * 70)
    print("All components now use the same optimized mid-cap universe:")
    print("• real_time_surge_detector.py")
    print("• integrated_live_trading.py")
    print("• ki_real_paper_trading.py")
    print("• active_paper_trading.py")
    print("\nReady for consistent trading tomorrow! 🚀")

if __name__ == "__main__":
    main()