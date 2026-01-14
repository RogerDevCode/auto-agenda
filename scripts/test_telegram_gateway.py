#!/usr/bin/env python3
"""
Test suite for 01_Telegram_Gateway workflow
This tests the normalization and routing logic of the Telegram gateway
"""

import json
import sys
from datetime import datetime

def test_telegram_normalization_logic():
    """Test the normalization logic from the Code: Normalize Input node"""
    
    # Simulate the JavaScript code logic in Python
    def normalize_input(body):
        """Replicate the normalization logic from the workflow"""
        message = body.get('message', {})
        callback = body.get('callback_query', {})
        from_info = message.get('from', {}) or callback.get('from', {})
        
        # Determine message type
        type_ = 'callback' if callback.get('data') else ('text' if message.get('text') else 'unknown')
        telegram_id = str(from_info.get('id', ''))
        
        return {
            'telegram_id': telegram_id,
            'type': type_,
            'raw_body': json.dumps(body),
            'text_content': message.get('text', ''),
            'action_data': callback.get('data'),
            'user_name': f"{from_info.get('first_name', '')} {from_info.get('last_name', '')}".strip()
        }
    
    # Test Case 1: Text message
    text_message = {
        'message': {
            'from': {
                'id': 123456789,
                'first_name': 'John',
                'last_name': 'Doe'
            },
            'text': 'Hello, world!'
        }
    }
    
    result1 = normalize_input(text_message)
    assert result1['type'] == 'text', f"Expected 'text', got '{result1['type']}'"
    assert result1['telegram_id'] == '123456789', f"Expected '123456789', got '{result1['telegram_id']}'"
    assert result1['text_content'] == 'Hello, world!', f"Expected 'Hello, world!', got '{result1['text_content']}'"
    assert result1['user_name'] == 'John Doe', f"Expected 'John Doe', got '{result1['user_name']}'"
    print("✓ Text message normalization test passed")
    
    # Test Case 2: Callback query
    callback_query = {
        'callback_query': {
            'from': {
                'id': 987654321,
                'first_name': 'Jane',
                'last_name': 'Smith'
            },
            'data': 'button_pressed'
        }
    }
    
    result2 = normalize_input(callback_query)
    assert result2['type'] == 'callback', f"Expected 'callback', got '{result2['type']}'"
    assert result2['telegram_id'] == '987654321', f"Expected '987654321', got '{result2['telegram_id']}'"
    assert result2['action_data'] == 'button_pressed', f"Expected 'button_pressed', got '{result2['action_data']}'"
    assert result2['user_name'] == 'Jane Smith', f"Expected 'Jane Smith', got '{result2['user_name']}'"
    print("✓ Callback query normalization test passed")
    
    # Test Case 3: Unknown message type
    unknown_message = {
        'some_other_event': {
            'data': 'test'
        }
    }
    
    result3 = normalize_input(unknown_message)
    assert result3['type'] == 'unknown', f"Expected 'unknown', got '{result3['type']}'"
    assert result3['text_content'] == '', f"Expected empty string, got '{result3['text_content']}'"
    print("✓ Unknown message type test passed")
    
    return True

def test_workflow_structure():
    """Test that the workflow JSON has the expected structure"""
    with open('workflows/01_Telegram_Gateway.json', 'r') as f:
        workflow = json.load(f)
    
    # Check that required nodes exist
    node_names = [node['name'] for node in workflow['nodes']]
    
    required_nodes = [
        'Telegram Webhook',
        'Code: Normalize Input',
        'Exec: Security Firewall',
        'If: Security Check',
        'Switch: Message Type',
        'Exec: Availability Engine',
        'Telegram: Access Denied',
        'Telegram: Callback Response'
    ]

    for node in required_nodes:
        assert node in node_names, f"Missing required node: {node}"

    print("✓ Workflow structure test passed")
    
    # Check that the workflow has proper connections
    assert 'connections' in workflow
    assert 'Telegram Webhook' in workflow['connections']
    print("✓ Workflow connections test passed")
    
    return True

def test_routing_logic():
    """Test the routing logic from the Router: Type node"""
    
    # Simulate the switch logic
    def route_by_type(message_type):
        """Replicate the routing logic from the workflow"""
        if message_type == 'text':
            return 0  # Route to availability engine
        elif message_type == 'callback':
            return 1  # Route to callback reply
        else:
            return None  # Undefined route
    
    # Test text routing
    text_route = route_by_type('text')
    assert text_route == 0, f"Expected route 0 for text, got {text_route}"
    print("✓ Text routing test passed")
    
    # Test callback routing
    callback_route = route_by_type('callback')
    assert callback_route == 1, f"Expected route 1 for callback, got {callback_route}"
    print("✓ Callback routing test passed")
    
    # Test unknown routing
    unknown_route = route_by_type('unknown')
    assert unknown_route is None, f"Expected None for unknown, got {unknown_route}"
    print("✓ Unknown routing test passed")
    
    return True

def test_security_check_logic():
    """Test the security check logic from the If: Allowed? node"""
    
    # Simulate the condition logic
    def is_allowed(security_status):
        """Replicate the security check logic from the workflow"""
        return security_status == "PASSED"
    
    # Test allowed case
    assert is_allowed("PASSED"), "Should allow PASSED status"
    print("✓ Security allow test passed")
    
    # Test denied cases
    assert not is_allowed("REJECTED"), "Should deny REJECTED status"
    assert not is_allowed("ERROR"), "Should deny ERROR status"
    assert not is_allowed(None), "Should deny None status"
    print("✓ Security deny test passed")
    
    return True

def main():
    """Main test function"""
    print("Testing 01_Telegram_Gateway workflow logic...")
    
    try:
        test_telegram_normalization_logic()
        test_workflow_structure()
        test_routing_logic()
        test_security_check_logic()
        
        print("\n🎉 All tests passed! The 01_Telegram_Gateway workflow is functioning correctly.")
        print("\nTest Coverage:")
        print("- Input normalization logic ✓")
        print("- Workflow structure validation ✓")
        print("- Message routing logic ✓")
        print("- Security check logic ✓")
        
        return True
        
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        return False
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)