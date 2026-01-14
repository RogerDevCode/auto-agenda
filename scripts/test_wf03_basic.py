#!/usr/bin/env python3
"""
AutoAgenda - WF 03 Test Básico
================================
Test minimalista para validar respuesta del webhook paso a paso.

Author: AutoAgenda Team
Date: 2026-01-13
"""

import requests
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Configuración
WEBHOOK_URL = "https://n8n.stax.ink/webhook/availability"
PROFESSIONAL_ID = "2eebc9bc-c2f8-46f8-9e78-7da0909fcca4"
TIMEZONE = "America/Santiago"

def test_basic_webhook():
    """Test 1: Verificar que el webhook responde"""
    print("\n" + "="*60)
    print("TEST 1: Webhook Responde")
    print("="*60)
    
    # Calcular mañana
    tomorrow = (datetime.now(ZoneInfo(TIMEZONE)) + timedelta(days=1)).date()
    tomorrow_str = tomorrow.isoformat()
    
    payload = {
        "professional_id": PROFESSIONAL_ID,
        "start_date": tomorrow_str,
        "end_date": tomorrow_str
    }
    
    print(f"\n📤 Enviando request a: {WEBHOOK_URL}")
    print(f"📋 Payload: {json.dumps(payload, indent=2)}")
    
    try:
        response = requests.post(WEBHOOK_URL, json=payload, timeout=10)
        
        print(f"\n📥 Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Webhook responde correctamente")
            
            # Mostrar respuesta
            data = response.json()
            print(f"\n📊 Respuesta recibida:")
            print(json.dumps(data, indent=2)[:500])  # Primeros 500 caracteres
            
            return True, data
        else:
            print(f"❌ Error: Status {response.status_code}")
            print(f"Respuesta: {response.text}")
            return False, None
            
    except Exception as e:
        print(f"❌ Error de conexión: {e}")
        return False, None

def test_response_structure(data):
    """Test 2: Verificar estructura de la respuesta"""
    print("\n" + "="*60)
    print("TEST 2: Estructura de Respuesta")
    print("="*60)
    
    if not data:
        print("❌ No hay datos para validar")
        return False
    
    # Verificar si es lista o dict
    if isinstance(data, list):
        print(f"📋 Respuesta es una LISTA con {len(data)} elementos")
        if len(data) > 0:
            print(f"📋 Primer elemento: {type(data[0])}")
            first_item = data[0]
            
            # Mostrar keys del primer elemento
            if isinstance(first_item, dict):
                print(f"📋 Keys disponibles: {list(first_item.keys())}")
                
                # Verificar si tiene 'slots'
                if 'slots' in first_item:
                    print("✅ Tiene campo 'slots'")
                    return True
                elif 'body' in first_item:
                    print("⚠️  Respuesta contiene 'body' (webhook data)")
                    print("   Esto significa que solo ejecutó el primer nodo")
                    return False
                else:
                    print(f"❌ Estructura inesperada: {list(first_item.keys())}")
                    return False
    
    elif isinstance(data, dict):
        print(f"📋 Respuesta es un DICT")
        print(f"📋 Keys disponibles: {list(data.keys())}")
        
        # Verificar campos esperados
        expected_fields = ['status', 'slots', 'count']
        missing = [f for f in expected_fields if f not in data]
        
        if not missing:
            print("✅ Tiene todos los campos esperados")
            return True
        else:
            print(f"⚠️  Faltan campos: {missing}")
            return False
    
    return False

def test_slots_content(data):
    """Test 3: Verificar contenido de slots"""
    print("\n" + "="*60)
    print("TEST 3: Contenido de Slots")
    print("="*60)
    
    # Extraer slots según estructura
    slots = None
    
    if isinstance(data, list) and len(data) > 0:
        first_item = data[0]
        if isinstance(first_item, dict) and 'slots' in first_item:
            slots = first_item['slots']
    elif isinstance(data, dict) and 'slots' in data:
        slots = data['slots']
    
    if slots is None:
        print("❌ No se encontraron slots en la respuesta")
        return False
    
    print(f"📊 Total de slots: {len(slots)}")
    
    if len(slots) == 0:
        print("⚠️  No hay slots disponibles")
        print("   Esto puede ser normal si:")
        print("   - Todos los horarios están ocupados")
        print("   - No hay schedules para ese día")
        print("   - Min notice (2h) bloquea todos los slots")
        return True
    
    # Mostrar primeros 3 slots
    print(f"\n📋 Primeros slots:")
    for i, slot in enumerate(slots[:3]):
        print(f"   {i+1}. {slot.get('time', 'N/A')} - {slot.get('date', 'N/A')}")
    
    print("✅ Slots encontrados correctamente")
    return True

def main():
    """Ejecutar todos los tests"""
    print("\n🧪 AutoAgenda - WF 03 Test Básico")
    print("="*60)
    
    # Test 1: Webhook responde
    success, data = test_basic_webhook()
    if not success:
        print("\n❌ TEST 1 FALLÓ - Deteniendo tests")
        return
    
    # Test 2: Estructura
    if test_response_structure(data):
        print("\n✅ TEST 2 PASÓ")
        
        # Test 3: Contenido
        if test_slots_content(data):
            print("\n✅ TEST 3 PASÓ")
            print("\n" + "="*60)
            print("🎉 TODOS LOS TESTS PASARON")
            print("="*60)
        else:
            print("\n⚠️  TEST 3 FALLÓ")
    else:
        print("\n⚠️  TEST 2 FALLÓ")
        print("\n💡 DIAGNÓSTICO:")
        print("   El workflow solo está ejecutando el primer nodo (Webhook)")
        print("   No está ejecutando los nodos siguientes")
        print("\n🔧 SOLUCIÓN:")
        print("   1. En n8n, haz clic en 'Execute Workflow'")
        print("   2. Verifica que TODOS los nodos se ejecuten")
        print("   3. El último nodo debe ser 'Code: Calculate Slots'")

if __name__ == "__main__":
    main()
