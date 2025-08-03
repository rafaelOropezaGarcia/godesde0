#!/usr/bin/env python3
"""
Backend API Test Suite for Laundry Management System
Tests all core API endpoints and functionality
"""

import requests
import json
import time
import asyncio
import websockets
from datetime import datetime
from typing import Dict, List

# Get backend URL from environment
BACKEND_URL = "https://06eb9ef7-0c70-4104-a923-75afbbc2265c.preview.emergentagent.com/api"

class LaundryAPITester:
    def __init__(self):
        self.base_url = BACKEND_URL
        self.session = requests.Session()
        self.test_results = []
        self.created_ids = {
            'ventas': [],
            'gastos': [],
            'productos': [],
            'alertas': []
        }
    
    def log_test(self, test_name: str, success: bool, message: str = "", data: Dict = None):
        """Log test results"""
        result = {
            'test': test_name,
            'success': success,
            'message': message,
            'timestamp': datetime.now().isoformat(),
            'data': data
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}: {message}")
    
    def test_connectivity(self):
        """Test basic API connectivity"""
        try:
            response = self.session.get(f"{self.base_url}/")
            if response.status_code == 200:
                data = response.json()
                self.log_test("API Connectivity", True, f"API responding: {data.get('message', 'OK')}")
                return True
            else:
                self.log_test("API Connectivity", False, f"HTTP {response.status_code}")
                return False
        except Exception as e:
            self.log_test("API Connectivity", False, f"Connection error: {str(e)}")
            return False
    
    def test_productos_crud(self):
        """Test products CRUD operations"""
        print("\n=== Testing Productos (Products) CRUD ===")
        
        # Test data for laundry products
        test_productos = [
            {
                "nombre": "Detergente Ariel",
                "categoria": "detergente",
                "stock_actual": 50,
                "stock_minimo": 10,
                "precio_unitario": 25.50,
                "unidad": "kg"
            },
            {
                "nombre": "Suavizante Downy",
                "categoria": "suavizante", 
                "stock_actual": 30,
                "stock_minimo": 8,
                "precio_unitario": 18.75,
                "unidad": "litros"
            },
            {
                "nombre": "Bolsas Plásticas",
                "categoria": "bolsas",
                "stock_actual": 200,
                "stock_minimo": 50,
                "precio_unitario": 0.25,
                "unidad": "unidades"
            }
        ]
        
        # Test CREATE productos
        for producto in test_productos:
            try:
                response = self.session.post(f"{self.base_url}/productos", json=producto)
                if response.status_code == 200:
                    data = response.json()
                    producto_id = data.get('id')
                    if producto_id:
                        self.created_ids['productos'].append(producto_id)
                    self.log_test(f"Create Producto - {producto['nombre']}", True, f"Created with ID: {producto_id}")
                else:
                    self.log_test(f"Create Producto - {producto['nombre']}", False, f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_test(f"Create Producto - {producto['nombre']}", False, f"Error: {str(e)}")
        
        # Test GET productos
        try:
            response = self.session.get(f"{self.base_url}/productos")
            if response.status_code == 200:
                productos = response.json()
                self.log_test("Get Productos", True, f"Retrieved {len(productos)} products")
                
                # Test UPDATE producto if we have products
                if productos and len(productos) > 0:
                    producto_to_update = productos[0]
                    producto_id = producto_to_update.get('id')
                    
                    # Update stock
                    updated_data = producto_to_update.copy()
                    updated_data['stock_actual'] = 75
                    
                    update_response = self.session.put(f"{self.base_url}/productos/{producto_id}", json=updated_data)
                    if update_response.status_code == 200:
                        self.log_test("Update Producto", True, f"Updated product {producto_id}")
                    else:
                        self.log_test("Update Producto", False, f"HTTP {update_response.status_code}: {update_response.text}")
                
            else:
                self.log_test("Get Productos", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Get Productos", False, f"Error: {str(e)}")
    
    def test_ventas_crud(self):
        """Test sales CRUD operations"""
        print("\n=== Testing Ventas (Sales) CRUD ===")
        
        # First get available products for realistic sales
        productos_disponibles = []
        try:
            response = self.session.get(f"{self.base_url}/productos")
            if response.status_code == 200:
                productos_disponibles = response.json()
        except:
            pass
        
        # Test sales data
        test_ventas = [
            {
                "cliente": "María González",
                "servicio": "Lavado y Secado",
                "cantidad": 3,
                "precio_unitario": 15.0,
                "total": 45.0,
                "productos_usados": {productos_disponibles[0]['id']: 2} if productos_disponibles else {}
            },
            {
                "cliente": "Carlos Rodríguez", 
                "servicio": "Solo Lavado",
                "cantidad": 5,
                "precio_unitario": 8.0,
                "total": 40.0,
                "productos_usados": {productos_disponibles[0]['id']: 1} if productos_disponibles else {}
            },
            {
                "cliente": "Ana Martínez",
                "servicio": "Planchado",
                "cantidad": 2,
                "precio_unitario": 12.0,
                "total": 24.0,
                "productos_usados": {}
            }
        ]
        
        # Test CREATE ventas
        for venta in test_ventas:
            try:
                response = self.session.post(f"{self.base_url}/ventas", json=venta)
                if response.status_code == 200:
                    data = response.json()
                    venta_id = data.get('id')
                    if venta_id:
                        self.created_ids['ventas'].append(venta_id)
                    self.log_test(f"Create Venta - {venta['cliente']}", True, f"Sale created: ${venta['total']}")
                else:
                    self.log_test(f"Create Venta - {venta['cliente']}", False, f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_test(f"Create Venta - {venta['cliente']}", False, f"Error: {str(e)}")
        
        # Test GET ventas
        try:
            response = self.session.get(f"{self.base_url}/ventas")
            if response.status_code == 200:
                ventas = response.json()
                self.log_test("Get Ventas", True, f"Retrieved {len(ventas)} sales")
            else:
                self.log_test("Get Ventas", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Get Ventas", False, f"Error: {str(e)}")
        
        # Test GET ventas statistics
        try:
            response = self.session.get(f"{self.base_url}/ventas/estadisticas")
            if response.status_code == 200:
                stats = response.json()
                self.log_test("Get Ventas Statistics", True, f"Today: ${stats.get('hoy', {}).get('total', 0)}")
            else:
                self.log_test("Get Ventas Statistics", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Get Ventas Statistics", False, f"Error: {str(e)}")
    
    def test_gastos_crud(self):
        """Test expenses CRUD operations"""
        print("\n=== Testing Gastos (Expenses) CRUD ===")
        
        # Test expenses data
        test_gastos = [
            {
                "concepto": "Compra de detergente",
                "categoria": "inventario",
                "monto": 250.0,
                "descripcion": "Restock de detergente Ariel 10kg"
            },
            {
                "concepto": "Pago de electricidad",
                "categoria": "servicios",
                "monto": 180.0,
                "descripcion": "Factura mensual CFE"
            },
            {
                "concepto": "Mantenimiento de lavadoras",
                "categoria": "mantenimiento", 
                "monto": 450.0,
                "descripcion": "Servicio técnico lavadora #3"
            }
        ]
        
        # Test CREATE gastos
        for gasto in test_gastos:
            try:
                response = self.session.post(f"{self.base_url}/gastos", json=gasto)
                if response.status_code == 200:
                    data = response.json()
                    gasto_id = data.get('id')
                    if gasto_id:
                        self.created_ids['gastos'].append(gasto_id)
                    self.log_test(f"Create Gasto - {gasto['concepto']}", True, f"Expense created: ${gasto['monto']}")
                else:
                    self.log_test(f"Create Gasto - {gasto['concepto']}", False, f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_test(f"Create Gasto - {gasto['concepto']}", False, f"Error: {str(e)}")
        
        # Test GET gastos
        try:
            response = self.session.get(f"{self.base_url}/gastos")
            if response.status_code == 200:
                gastos = response.json()
                self.log_test("Get Gastos", True, f"Retrieved {len(gastos)} expenses")
            else:
                self.log_test("Get Gastos", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Get Gastos", False, f"Error: {str(e)}")
        
        # Test GET gastos statistics
        try:
            response = self.session.get(f"{self.base_url}/gastos/estadisticas")
            if response.status_code == 200:
                stats = response.json()
                self.log_test("Get Gastos Statistics", True, f"Today: ${stats.get('hoy', 0)}")
            else:
                self.log_test("Get Gastos Statistics", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Get Gastos Statistics", False, f"Error: {str(e)}")
    
    def test_dashboard(self):
        """Test dashboard API"""
        print("\n=== Testing Dashboard API ===")
        
        try:
            response = self.session.get(f"{self.base_url}/dashboard")
            if response.status_code == 200:
                dashboard = response.json()
                
                # Verify dashboard structure
                required_keys = ['ventas', 'gastos', 'ganancia', 'productos_bajo_stock', 'alertas_pendientes']
                missing_keys = [key for key in required_keys if key not in dashboard]
                
                if not missing_keys:
                    self.log_test("Dashboard Structure", True, "All required fields present")
                    
                    # Check specific data
                    ventas_hoy = dashboard.get('ventas', {}).get('hoy', {}).get('total', 0)
                    gastos_hoy = dashboard.get('gastos', {}).get('hoy', 0)
                    ganancia_hoy = dashboard.get('ganancia', {}).get('hoy', 0)
                    
                    self.log_test("Dashboard Data", True, 
                                f"Sales: ${ventas_hoy}, Expenses: ${gastos_hoy}, Profit: ${ganancia_hoy}")
                else:
                    self.log_test("Dashboard Structure", False, f"Missing keys: {missing_keys}")
                    
            else:
                self.log_test("Dashboard API", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Dashboard API", False, f"Error: {str(e)}")
    
    def test_weather_api(self):
        """Test weather API integration"""
        print("\n=== Testing Weather API ===")
        
        # Test with Mexico City coordinates
        lat, lon = 19.4326, -99.1332
        
        try:
            response = self.session.get(f"{self.base_url}/clima", params={"lat": lat, "lon": lon})
            if response.status_code == 200:
                weather = response.json()
                
                # Check for required weather fields
                if 'weather' in weather and 'main' in weather:
                    temp = weather.get('main', {}).get('temp', 'N/A')
                    description = weather.get('weather', [{}])[0].get('description', 'N/A')
                    self.log_test("Weather API", True, f"Temp: {temp}°C, Condition: {description}")
                else:
                    self.log_test("Weather API", False, "Invalid weather data structure")
            else:
                self.log_test("Weather API", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Weather API", False, f"Error: {str(e)}")
    
    def test_recommendations(self):
        """Test stock recommendations"""
        print("\n=== Testing Stock Recommendations ===")
        
        # Test with Mexico City coordinates
        lat, lon = 19.4326, -99.1332
        
        try:
            response = self.session.get(f"{self.base_url}/recomendaciones", params={"lat": lat, "lon": lon})
            if response.status_code == 200:
                recommendations = response.json()
                self.log_test("Stock Recommendations", True, f"Generated {len(recommendations)} recommendations")
                
                # Check recommendation structure
                if recommendations:
                    rec = recommendations[0]
                    required_fields = ['producto_id', 'nombre_producto', 'cantidad_recomendada', 'razon_clima', 'urgencia']
                    missing_fields = [field for field in required_fields if field not in rec]
                    
                    if not missing_fields:
                        self.log_test("Recommendation Structure", True, "All required fields present")
                    else:
                        self.log_test("Recommendation Structure", False, f"Missing fields: {missing_fields}")
                        
            else:
                self.log_test("Stock Recommendations", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Stock Recommendations", False, f"Error: {str(e)}")
    
    def test_alerts_system(self):
        """Test alerts system"""
        print("\n=== Testing Alerts System ===")
        
        # Test GET alerts
        try:
            response = self.session.get(f"{self.base_url}/alertas")
            if response.status_code == 200:
                alertas = response.json()
                self.log_test("Get Alerts", True, f"Retrieved {len(alertas)} alerts")
                
                # Test mark alert as read if we have alerts
                if alertas:
                    alerta_id = alertas[0].get('id')
                    if alerta_id:
                        mark_response = self.session.put(f"{self.base_url}/alertas/{alerta_id}/marcar-leida")
                        if mark_response.status_code == 200:
                            self.log_test("Mark Alert Read", True, f"Alert {alerta_id} marked as read")
                        else:
                            self.log_test("Mark Alert Read", False, f"HTTP {mark_response.status_code}")
                            
            else:
                self.log_test("Get Alerts", False, f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_test("Get Alerts", False, f"Error: {str(e)}")
    
    def test_websocket_connection(self):
        """Test WebSocket connection (basic connectivity)"""
        print("\n=== Testing WebSocket Connection ===")
        
        try:
            # Convert HTTP URL to WebSocket URL - WebSocket is at root level, not /api
            ws_url = self.base_url.replace('https://', 'wss://').replace('http://', 'ws://').replace('/api', '') + '/api/ws'
            
            async def test_ws():
                try:
                    async with websockets.connect(ws_url) as websocket:
                        # Send ping
                        await websocket.send("ping")
                        
                        # Wait for pong
                        response = await asyncio.wait_for(websocket.recv(), timeout=5)
                        
                        if response == "pong":
                            return True, "WebSocket ping/pong successful"
                        else:
                            return False, f"Unexpected response: {response}"
                            
                except asyncio.TimeoutError:
                    return False, "WebSocket connection timeout"
                except Exception as e:
                    return False, f"WebSocket error: {str(e)}"
            
            # Run async test
            success, message = asyncio.run(test_ws())
            self.log_test("WebSocket Connection", success, message)
            
        except Exception as e:
            self.log_test("WebSocket Connection", False, f"Error: {str(e)}")
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("🧪 Starting Backend API Tests for Laundry Management System")
        print("=" * 60)
        
        # Test basic connectivity first
        if not self.test_connectivity():
            print("❌ API not accessible, stopping tests")
            return False
        
        # Run all tests
        self.test_productos_crud()
        self.test_ventas_crud()
        self.test_gastos_crud()
        self.test_dashboard()
        self.test_weather_api()
        self.test_recommendations()
        self.test_alerts_system()
        self.test_websocket_connection()
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result['success'])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print("\n❌ FAILED TESTS:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  - {result['test']}: {result['message']}")
        
        return failed_tests == 0

if __name__ == "__main__":
    tester = LaundryAPITester()
    success = tester.run_all_tests()
    
    if success:
        print("\n🎉 All tests passed! Backend API is working correctly.")
    else:
        print("\n⚠️  Some tests failed. Check the details above.")