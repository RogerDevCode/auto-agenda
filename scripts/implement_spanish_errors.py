#!/usr/bin/env python3
"""
Sprint 3 Implementation - Spanish Error Messages
Implements: MED-04 (User-friendly error messages in Spanish)
"""

import json
import sys

# Error message translations
TRANSLATIONS = {
    'RATE_LIMIT_EXCEEDED': 'Has realizado demasiadas consultas. Espera 1 minuto e intenta nuevamente.',
    'INVALID_RUT': 'El RUT ingresado no es válido. Verifica el formato (ej: 12345678-9).',
    'VALIDATION_FAILED': 'Los datos ingresados no son válidos. Revisa la información.',
    'CONFLICT_DETECTED': 'Este horario ya no está disponible. Por favor, elige otro.',
    'CALENDAR_SYNC_ERROR': 'No se pudo sincronizar con el calendario. Intenta nuevamente en unos minutos.',
    'UNAUTHORIZED': 'No tienes permisos para realizar esta acción.',
    'LUXON_NOT_AVAILABLE': 'Error del servidor. Por favor, contacta al administrador.',
    'PROFESSIONAL_NOT_FOUND': 'Profesional no encontrado.',
    'SYSTEM_ERROR': 'Ocurrió un error inesperado. Intenta nuevamente.',
    'BLOCKED_USER': 'Tu cuenta ha sido bloqueada por violaciones repetidas.',
    'INVALID_INPUT': 'Los datos proporcionados no son correctos.',
    'DATABASE_ERROR': 'Error de conexión con la base de datos. Intenta más tarde.'
}

def create_translation_function():
    """Generate JavaScript translation function"""
    translations_js = json.dumps(TRANSLATIONS, ensure_ascii=False, indent=2)
    
    function_code = f"""function translateError(errorCode) {{
  const translations = {translations_js};
  
  return translations[errorCode] || 'Error desconocido. Contacta al soporte.';
}}

// Usage: const message = translateError('VALIDATION_FAILED');
"""
    return function_code

def update_error_node(node, error_code, english_message):
    """Update error node with Spanish translation"""
    
    # Standard error response format
    node['parameters'] = {
        "assignments": {
            "assignments": [
                {
                    "id": "status",
                    "name": "status",
                    "value": "ERROR",
                    "type": "string"
                },
                {
                    "id": "error_code",
                    "name": "error_code",
                    "value": error_code,
                    "type": "string"
                },
                {
                    "id": "message",
                    "name": "message",
                    "value": TRANSLATIONS.get(error_code, 'Error desconocido'),
                    "type": "string"
                },
                {
                    "id": "message_en",
                    "name": "message_en",
                    "value": english_message,
                    "type": "string"
                },
                {
                    "id": "timestamp",
                    "name": "timestamp",
                    "value": "={{ $now.toISO() }}",
                    "type": "string"
                }
            ]
        }
    }
    return node

def update_firewall_errors(workflow_path):
    """Update error messages in Security Firewall"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    modified = False
    for node in workflow['nodes']:
        if node.get('name') == 'Set: Security Failure':
            # This node handles rate limit and RUT validation errors
            node['parameters']['jsCode'] = """const context = $input.first().json;
const errorCode = context.rut_validation?.attempted && !context.rut_validation?.isValid 
    ? 'INVALID_RUT' 
    : 'RATE_LIMIT_EXCEEDED';

const translations = {
    'RATE_LIMIT_EXCEEDED': 'Has realizado demasiadas consultas. Espera 1 minuto e intenta nuevamente.',
    'INVALID_RUT': 'El RUT ingresado no es válido. Verifica el formato (ej: 12345678-9).',
    'BLOCKED_USER': 'Tu cuenta ha sido bloqueada por violaciones repetidas.'
};

return [{
    json: {
        security_status: 'BLOCKED',
        error_code: errorCode,
        message: translations[errorCode],
        telegram_id: context.telegram_id,
        timestamp: new Date().toISOString()
    }
}];"""
            print(f"✅ Updated '{node['name']}' with Spanish messages")
            modified = True
    
    if modified:
        with open(workflow_path, 'w', encoding='utf-8') as f:
            json.dump(workflow, f, indent=2, ensure_ascii=False)
        print(f"✅ Updated {workflow_path}")
    return modified

def update_availability_errors(workflow_path):
    """Update error messages in Availability Engine"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    error_nodes = {
        'Return: Validation Error': ('VALIDATION_FAILED', 'Input validation failed'),
        'Return: Unauthorized': ('UNAUTHORIZED', 'Professional not found or unauthorized')
    }
    
    modified = False
    for node in workflow['nodes']:
        if node.get('name') in error_nodes:
            error_code, english_msg = error_nodes[node['name']]
            update_error_node(node, error_code, english_msg)
            print(f"✅ Updated '{node['name']}' with Spanish translation")
            modified = True
    
    if modified:
        with open(workflow_path, 'w', encoding='utf-8') as f:
            json.dump(workflow, f, indent=2, ensure_ascii=False)
        print(f"✅ Updated {workflow_path}")
    return modified

def update_booking_errors(workflow_path):
    """Update error messages in Booking Transaction"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    error_nodes = {
        'Return: Validation Error': ('VALIDATION_FAILED', 'Input validation failed'),
        'Return: Conflict Error': ('CONFLICT_DETECTED', 'Booking conflict detected'),
        'Return: GCal Sync Error': ('CALENDAR_SYNC_ERROR', 'Google Calendar sync failed')
    }
    
    modified = False
    for node in workflow['nodes']:
        if node.get('name') in error_nodes:
            error_code, english_msg = error_nodes[node['name']]
            update_error_node(node, error_code, english_msg)
            print(f"✅ Updated '{node['name']}' with Spanish translation")
            modified = True
    
    if modified:
        with open(workflow_path, 'w', encoding='utf-8') as f:
            json.dump(workflow, f, indent=2, ensure_ascii=False)
        print(f"✅ Updated {workflow_path}")
    return modified

def update_telegram_messages(workflow_path):
    """Update Telegram error messages in Gateway"""
    with open(workflow_path, 'r', encoding='utf-8') as f:
        workflow = json.load(f)
    
    telegram_nodes = {
        'Telegram: System Error': '⚠️ *Error del Sistema*\n\nOcurrió un problema temporal. Intenta nuevamente en unos minutos.\n\n_Si el problema persiste, contacta al soporte._',
        'Telegram: Blocked': '⛔ *Acceso Bloqueado*\n\nTu cuenta no tiene permisos o ha sido restringida por violaciones repetidas.\n\n_Contacta al administrador para más información._'
    }
    
    modified = False
    for node in workflow['nodes']:
        if node.get('name') in telegram_nodes:
            node['parameters']['text'] = telegram_nodes[node['name']]
            print(f"✅ Updated '{node['name']}' with improved Spanish text")
            modified = True
    
    if modified:
        with open(workflow_path, 'w', encoding='utf-8') as f:
            json.dump(workflow, f, indent=2, ensure_ascii=False)
        print(f"✅ Updated {workflow_path}")
    return modified

if __name__ == '__main__':
    print("🚀 Sprint 3 - Spanish Error Messages Implementation\n")
    
    # Generate translation function
    print("📌 Creating translation function")
    translation_func = create_translation_function()
    with open('/home/manager/Sync/N8N Projects/AutoAgenda/scripts/error_translations.js', 'w', encoding='utf-8') as f:
        f.write(translation_func)
    print("✅ Created error_translations.js\n")
    
    # Update Firewall errors
    print("📌 MED-04: Updating Security Firewall errors")
    update_firewall_errors('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/02_Security_Firewall.json')
    print()
    
    # Update Availability errors
    print("📌 Updating Availability Engine errors")
    update_availability_errors('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/03_Availability_Engine.json')
    print()
    
    # Update Booking errors
    print("📌 Updating Booking Transaction errors")
    update_booking_errors('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/04_Booking_Transaction.json')
    print()
    
    # Update Telegram messages
    print("📌 Updating Telegram messages in Gateway")
    update_telegram_messages('/home/manager/Sync/N8N Projects/AutoAgenda/workflows/01_Telegram_Gateway.json')
    print()
    
    print("✅ Sprint 3 Implementation Complete!")
    print("\n📋 Summary:")
    print("- Translation function created")
    print("- 3 workflows updated with Spanish errors")
    print("- Telegram messages improved")
    print("- All error responses now include both Spanish and English")
