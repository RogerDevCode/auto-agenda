#!/usr/bin/env python3
"""
AutoAgenda - WF 03 Test Correcto
==================================
Test actualizado con la configuración correcta que funciona.

Configuración:
- URL: http://localhost:5678/webhook-test/availability (test mode)
- Payload: Incluye telegram_id (requerido)
- Modo: Test mode con webhookId

Uso:
1. En n8n, haz clic en "Execute Workflow"
2. Ejecuta este script dentro de 2 minutos
3. Verifica resultados

Author: AutoAgenda Team
Date: 2026-01-13
"""

import requests
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# ============================================================================
# CONFIGURACIÓN CORRECTA
# ============================================================================

WEBHOOK_URL = "http://localhost:5678/webhook-test/availability"
PROFESSIONAL_ID = "2eebc9bc-c2f8-46f8-9e78-7da0909fcca4"  # Dr. Roger Gallegos
TELEGRAM_ID = 5391760292  # ← CRÍTICO: Este campo es requerido
TIMEZONE = "America/Santiago"

# ============================================================================
# FUNCIONES DE TEST
# ============================================================================

def get_tomorrow_date():
    """Obtiene la fecha de mañana en formato ISO"""
    tz = ZoneInfo(TIMEZONE)
    tomorrow = datetime.now(tz) + timedelta(days=1)
    return tomorrow.strftime('%Y-%m-%d')

def test_availability():
    """Test principal: Solicita disponibilidad para mañana"""
    print("\n" + "="*60)
    print("🧪 AutoAgenda - WF 03 Test Correcto")
    print("="*60)
    
    target_date = get_tomorrow_date()
    print(f"\n📅 Fecha objetivo: {target_date}")
    
    # Payload correcto con todos los campos requeridos
    payload = {
        "professional_id": PROFESSIONAL_ID,
        "telegram_id": TELEGRAM_ID,  # ← IMPORTANTE
        "start_date": target_date,
        "end_date": target_date
    }
    
    print(f"\n📤 Enviando request a: {WEBHOOK_URL}")
    print(f"📋 Payload:")
    print(json.dumps(payload, indent=2))
    
    try:
        print("\n⏳ Esperando respuesta...")
        response = requests.post(WEBHOOK_URL, json=payload, timeout=10)
        
        print(f"\n📥 Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            # Verificar estructura de respuesta
            if 'status' in data and data['status'] == 'SUCCESS':
                print("✅ Workflow ejecutado correctamente")
                
                slots = data.get('slots', [])
                count = data.get('count', 0)
                debug_busy = data.get('debug_busy', 0)
                
                print(f"\n📊 Resultados:")
                print(f"   Total slots disponibles: {count}")
                print(f"   Eventos ocupados detectados: {debug_busy}")
                
                if count > 0:
                    print(f"\n🕒 Primeros 5 slots:")
                    for i, slot in enumerate(slots[:5], 1):
                        print(f"   {i}. {slot.get('time', 'N/A')} - {slot.get('date', 'N/A')}")
                else:
                    print("\n⚠️  No hay slots disponibles")
                    print("   Posibles causas:")
                    print("   - Todos los horarios están ocupados")
                    print("   - No hay schedules para ese día")
                    print("   - Min notice (2h) bloquea todos los slots")
                
                print("\n" + "="*60)
                print("✅ TEST EXITOSO")
                print("="*60)
                return True
                
            elif 'status' in data and data['status'] == 'ERROR':
                print("❌ Workflow retornó error")
                print(f"   Error: {data.get('error_code', 'UNKNOWN')}")
                print(f"   Mensaje: {data.get('message', 'No message')}")
                print(f"   Detalles: {data.get('details', 'No details')}")
                return False
            else:
                print("⚠️  Respuesta inesperada")
                print(json.dumps(data, indent=2))
                return False
                
        elif response.status_code == 404:
            print("❌ Webhook no encontrado (404)")
            print("\n💡 SOLUCIÓN:")
            print("   1. Abre n8n: http://localhost:5678")
            print("   2. Abre workflow '03_Availability_Engine'")
            print("   3. Haz clic en 'Execute Workflow' (botón naranja)")
            print("   4. Ejecuta este test nuevamente (dentro de 2 minutos)")
            
            try:
                error_data = response.json()
                print(f"\n📋 Detalle del error:")
                print(json.dumps(error_data, indent=2))
            except:
                pass
            
            return False
            
        elif response.status_code == 500:
            print("❌ Error interno del workflow (500)")
            print("\n💡 SOLUCIÓN:")
            print("   1. Ve a n8n → Executions")
            print("   2. Abre la ejecución más reciente")
            print("   3. Identifica qué nodo está en rojo")
            print("   4. Revisa el mensaje de error")
            
            try:
                error_data = response.json()
                print(f"\n📋 Respuesta del servidor:")
                print(json.dumps(error_data, indent=2))
            except:
                print(f"\n📋 Respuesta raw:")
                print(response.text)
            
            return False
        else:
            print(f"❌ Error HTTP {response.status_code}")
            print(response.text)
            return False
            
    except requests.exceptions.Timeout:
        print("❌ Timeout: El webhook no respondió en 10 segundos")
        print("\n💡 Posibles causas:")
        print("   - n8n no está corriendo")
        print("   - Workflow está procesando (muy lento)")
        print("   - Problema de red")
        return False
        
    except requests.exceptions.ConnectionError:
        print("❌ Error de conexión")
        print("\n💡 SOLUCIÓN:")
        print("   1. Verifica que n8n esté corriendo:")
        print("      docker ps | grep n8n")
        print("   2. Verifica que puedas acceder a:")
        print("      http://localhost:5678")
        return False
        
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        return False

def test_with_gcal_conflict():
    """Test avanzado: Verificar detección de conflictos con Google Calendar"""
    print("\n" + "="*60)
    print("🧪 Test Avanzado: Detección de Conflictos GCal")
    print("="*60)
    print("\n⚠️  Este test requiere:")
    print("   1. Un evento en Google Calendar para mañana")
    print("   2. Ejemplo: 10:00-11:00 en dev.n8n.stax@gmail.com")
    print("\n📋 Ejecutando test básico primero...")
    
    if test_availability():
        print("\n💡 Para validar conflictos:")
        print("   1. Revisa los slots retornados")
        print("   2. Verifica que el horario del evento GCal NO aparezca")
        print("   3. Verifica 'debug_busy' > 0 si hay eventos")

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import sys
    
    print("\n" + "="*60)
    print("AutoAgenda - WF 03 Test Suite")
    print("="*60)
    print("\n⚠️  IMPORTANTE:")
    print("   Antes de ejecutar, haz clic en 'Execute Workflow' en n8n")
    print("   El webhook estará activo por ~2 minutos")
    print("\n" + "="*60)
    
    input("\nPresiona ENTER cuando hayas activado el workflow...")
    
    # Ejecutar test principal
    success = test_availability()
    
    # Exit code
    sys.exit(0 if success else 1)
