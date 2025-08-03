import os
import asyncio
import json
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
import uuid
import requests
from contextlib import asynccontextmanager

# Database setup
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "lavanderia_db")

class DatabaseConnection:
    client: AsyncIOMotorClient = None
    database = None

db = DatabaseConnection()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    db.client = AsyncIOMotorClient(MONGO_URL)
    db.database = db.client[DB_NAME]
    
    # Create indexes
    await db.database.ventas.create_index("fecha")
    await db.database.gastos.create_index("fecha")
    await db.database.productos.create_index("nombre")
    await db.database.alertas.create_index("fecha")
    
    yield
    
    # Shutdown
    db.client.close()

app = FastAPI(lifespan=lifespan)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class Venta(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    cliente: str
    servicio: str
    cantidad: int
    precio_unitario: float
    total: float
    fecha: datetime = Field(default_factory=datetime.now)
    productos_usados: Dict[str, int] = {}

class Gasto(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    concepto: str
    categoria: str
    monto: float
    fecha: datetime = Field(default_factory=datetime.now)
    descripcion: Optional[str] = None

class Producto(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    nombre: str
    categoria: str  # detergente, suavizante, bolsas
    stock_actual: int
    stock_minimo: int
    precio_unitario: float
    unidad: str  # kg, litros, unidades

class Alerta(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tipo: str  # stock_bajo, gasto_elevado, nueva_venta
    mensaje: str
    fecha: datetime = Field(default_factory=datetime.now)
    leida: bool = False
    datos: Optional[Dict] = {}

class RecomendacionStock(BaseModel):
    producto_id: str
    nombre_producto: str
    stock_actual: int
    cantidad_recomendada: int
    razon_clima: str
    urgencia: str  # alta, media, baja

# WebSocket manager for real-time alerts
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except:
                pass

manager = ConnectionManager()

# Weather service
class WeatherService:
    def __init__(self):
        self.api_key = "demo_key"  # Free tier
        self.base_url = "http://api.openweathermap.org/data/2.5"

    async def get_weather_by_coords(self, lat: float, lon: float) -> Dict:
        """Get current weather by coordinates"""
        try:
            url = f"{self.base_url}/weather"
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.api_key,
                "units": "metric",
                "lang": "es"
            }
            
            response = requests.get(url, params=params)
            if response.status_code == 200:
                return response.json()
            else:
                # Return mock data for demo
                return {
                    "weather": [{"main": "Clear", "description": "cielo claro"}],
                    "main": {"temp": 25, "humidity": 60},
                    "wind": {"speed": 5}
                }
        except:
            # Return mock weather data
            return {
                "weather": [{"main": "Clear", "description": "cielo claro"}],
                "main": {"temp": 25, "humidity": 60},
                "wind": {"speed": 5}
            }

    async def get_forecast_by_coords(self, lat: float, lon: float) -> Dict:
        """Get 5-day forecast"""
        try:
            url = f"{self.base_url}/forecast"
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.api_key,
                "units": "metric",
                "lang": "es"
            }
            
            response = requests.get(url, params=params)
            if response.status_code == 200:
                return response.json()
            else:
                # Return mock forecast
                return {"list": []}
        except:
            return {"list": []}

weather_service = WeatherService()

# Recommendation engine
class RecommendationEngine:
    def __init__(self):
        self.weather_multipliers = {
            "Rain": {"detergente": 1.3, "suavizante": 1.5, "bolsas": 1.2},
            "Drizzle": {"detergente": 1.2, "suavizante": 1.4, "bolsas": 1.1},
            "Clear": {"detergente": 0.9, "suavizante": 0.8, "bolsas": 0.9},
            "Clouds": {"detergente": 1.0, "suavizante": 1.1, "bolsas": 1.0}
        }

    async def generate_recommendations(self, lat: float, lon: float) -> List[RecomendacionStock]:
        # Get weather data
        weather_data = await weather_service.get_weather_by_coords(lat, lon)
        forecast_data = await weather_service.get_forecast_by_coords(lat, lon)
        
        # Get current products
        productos = await db.database.productos.find().to_list(1000)
        
        recommendations = []
        weather_condition = weather_data.get("weather", [{}])[0].get("main", "Clear")
        
        for producto in productos:
            multiplier = self.weather_multipliers.get(weather_condition, {}).get(producto["categoria"], 1.0)
            
            # Calculate base consumption (could be based on historical data)
            base_weekly_consumption = max(producto["stock_minimo"] * 2, 10)
            recommended_stock = int(base_weekly_consumption * multiplier)
            
            if producto["stock_actual"] < recommended_stock:
                cantidad_recomendada = recommended_stock - producto["stock_actual"]
                
                urgencia = "alta" if producto["stock_actual"] <= producto["stock_minimo"] else "media"
                
                reason = self._get_weather_reason(weather_condition, producto["categoria"])
                
                recommendations.append(RecomendacionStock(
                    producto_id=producto["id"],
                    nombre_producto=producto["nombre"],
                    stock_actual=producto["stock_actual"],
                    cantidad_recomendada=cantidad_recomendada,
                    razon_clima=reason,
                    urgencia=urgencia
                ))
        
        return recommendations

    def _get_weather_reason(self, weather: str, categoria: str) -> str:
        reasons = {
            "Rain": {
                "detergente": "Días lluviosos aumentan el uso de secadora",
                "suavizante": "Mayor demanda de suavizante por secado artificial",
                "bolsas": "Más clientes usan el servicio en días lluviosos"
            },
            "Clear": {
                "detergente": "Días soleados, menor demanda del servicio",
                "suavizante": "Menos uso de secadora en días claros",
                "bolsas": "Clientes tienden a lavar en casa con buen clima"
            }
        }
        
        return reasons.get(weather, {}).get(categoria, "Recomendación basada en clima actual")

recommendation_engine = RecommendationEngine()

# Alert service
async def create_alert(tipo: str, mensaje: str, datos: Dict = None):
    alerta = Alerta(
        tipo=tipo,
        mensaje=mensaje,
        datos=datos or {}
    )
    
    await db.database.alertas.insert_one(alerta.dict())
    await manager.broadcast({
        "type": "alert",
        "data": alerta.dict()
    })

# Background tasks
async def check_stock_levels():
    """Check for low stock and create alerts"""
    productos = await db.database.productos.find().to_list(1000)
    
    for producto in productos:
        if producto["stock_actual"] <= producto["stock_minimo"]:
            await create_alert(
                "stock_bajo",
                f"Stock bajo: {producto['nombre']} ({producto['stock_actual']} {producto['unidad']})",
                {"producto_id": producto["id"], "stock_actual": producto["stock_actual"]}
            )

async def check_daily_expenses():
    """Check for high daily expenses"""
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = today + timedelta(days=1)
    
    gastos_hoy = await db.database.gastos.find({
        "fecha": {"$gte": today, "$lt": tomorrow}
    }).to_list(1000)
    
    total_gastos = sum(gasto["monto"] for gasto in gastos_hoy)
    
    # Alert if daily expenses exceed 1000 (configurable)
    if total_gastos > 1000:
        await create_alert(
            "gasto_elevado",
            f"Gastos diarios elevados: ${total_gastos:.2f}",
            {"total": total_gastos, "fecha": today.isoformat()}
        )

# API Endpoints

@app.get("/api/")
async def root():
    return {"message": "Lavandería API funcionando"}

# Ventas endpoints
@app.post("/api/ventas")
async def crear_venta(venta: Venta, background_tasks: BackgroundTasks):
    # Update product stock
    for producto_id, cantidad_usada in venta.productos_usados.items():
        await db.database.productos.update_one(
            {"id": producto_id},
            {"$inc": {"stock_actual": -cantidad_usada}}
        )
    
    # Save sale
    await db.database.ventas.insert_one(venta.dict())
    
    # Create alert for new sale
    await create_alert(
        "nueva_venta",
        f"Nueva venta: {venta.servicio} - ${venta.total:.2f}",
        {"venta_id": venta.id, "total": venta.total}
    )
    
    # Schedule background checks
    background_tasks.add_task(check_stock_levels)
    
    return {"message": "Venta creada", "id": venta.id}

@app.get("/api/ventas")
async def obtener_ventas(limit: int = 50):
    ventas = await db.database.ventas.find().sort("fecha", -1).limit(limit).to_list(limit)
    # Remove MongoDB ObjectId fields to avoid serialization issues
    for venta in ventas:
        if '_id' in venta:
            del venta['_id']
    return ventas

@app.get("/api/ventas/estadisticas")
async def estadisticas_ventas():
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    # Daily stats
    ventas_hoy = await db.database.ventas.find({
        "fecha": {"$gte": today}
    }).to_list(1000)
    
    # Weekly stats
    ventas_semana = await db.database.ventas.find({
        "fecha": {"$gte": week_ago}
    }).to_list(1000)
    
    # Monthly stats
    ventas_mes = await db.database.ventas.find({
        "fecha": {"$gte": month_ago}
    }).to_list(1000)
    
    return {
        "hoy": {
            "total": sum(v["total"] for v in ventas_hoy),
            "cantidad": len(ventas_hoy)
        },
        "semana": {
            "total": sum(v["total"] for v in ventas_semana),
            "cantidad": len(ventas_semana)
        },
        "mes": {
            "total": sum(v["total"] for v in ventas_mes),
            "cantidad": len(ventas_mes)
        }
    }

# Gastos endpoints
@app.post("/api/gastos")
async def crear_gasto(gasto: Gasto, background_tasks: BackgroundTasks):
    await db.database.gastos.insert_one(gasto.dict())
    
    # Schedule expense check
    background_tasks.add_task(check_daily_expenses)
    
    return {"message": "Gasto creado", "id": gasto.id}

@app.get("/api/gastos")
async def obtener_gastos(limit: int = 50):
    gastos = await db.database.gastos.find().sort("fecha", -1).limit(limit).to_list(limit)
    # Remove MongoDB ObjectId fields to avoid serialization issues
    for gasto in gastos:
        if '_id' in gasto:
            del gasto['_id']
    return gastos

@app.get("/api/gastos/estadisticas")
async def estadisticas_gastos():
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    gastos_hoy = await db.database.gastos.find({
        "fecha": {"$gte": today}
    }).to_list(1000)
    
    gastos_semana = await db.database.gastos.find({
        "fecha": {"$gte": week_ago}
    }).to_list(1000)
    
    gastos_mes = await db.database.gastos.find({
        "fecha": {"$gte": month_ago}
    }).to_list(1000)
    
    return {
        "hoy": sum(g["monto"] for g in gastos_hoy),
        "semana": sum(g["monto"] for g in gastos_semana),
        "mes": sum(g["monto"] for g in gastos_mes)
    }

# Productos endpoints
@app.post("/api/productos")
async def crear_producto(producto: Producto):
    await db.database.productos.insert_one(producto.dict())
    return {"message": "Producto creado", "id": producto.id}

@app.get("/api/productos")
async def obtener_productos():
    productos = await db.database.productos.find().to_list(1000)
    # Remove MongoDB ObjectId fields to avoid serialization issues
    for producto in productos:
        if '_id' in producto:
            del producto['_id']
    return productos

@app.put("/api/productos/{producto_id}")
async def actualizar_producto(producto_id: str, producto: Producto):
    result = await db.database.productos.update_one(
        {"id": producto_id},
        {"$set": producto.dict()}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    return {"message": "Producto actualizado"}

# Weather and recommendations endpoints
@app.get("/api/clima")
async def obtener_clima(lat: float, lon: float):
    weather_data = await weather_service.get_weather_by_coords(lat, lon)
    return weather_data

@app.get("/api/recomendaciones")
async def obtener_recomendaciones(lat: float, lon: float):
    recommendations = await recommendation_engine.generate_recommendations(lat, lon)
    return [rec.dict() for rec in recommendations]

# Alerts endpoints
@app.get("/api/alertas")
async def obtener_alertas(limit: int = 20):
    alertas = await db.database.alertas.find().sort("fecha", -1).limit(limit).to_list(limit)
    # Remove MongoDB ObjectId fields to avoid serialization issues
    for alerta in alertas:
        if '_id' in alerta:
            del alerta['_id']
    return alertas

@app.put("/api/alertas/{alerta_id}/marcar-leida")
async def marcar_alerta_leida(alerta_id: str):
    result = await db.database.alertas.update_one(
        {"id": alerta_id},
        {"$set": {"leida": True}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    
    return {"message": "Alerta marcada como leída"}

# Dashboard endpoint
@app.get("/api/dashboard")
async def dashboard():
    # Get sales and expenses stats
    ventas_stats = await estadisticas_ventas()
    gastos_stats = await estadisticas_gastos()
    
    # Get low stock products
    productos_bajo_stock = await db.database.productos.find({
        "$expr": {"$lte": ["$stock_actual", "$stock_minimo"]}
    }).to_list(10)
    
    # Get recent alerts
    alertas_recientes = await db.database.alertas.find({
        "leida": False
    }).sort("fecha", -1).limit(5).to_list(5)
    
    # Calculate profit
    profit_hoy = ventas_stats["hoy"]["total"] - gastos_stats["hoy"]
    profit_semana = ventas_stats["semana"]["total"] - gastos_stats["semana"]
    profit_mes = ventas_stats["mes"]["total"] - gastos_stats["mes"]
    
    return {
        "ventas": ventas_stats,
        "gastos": gastos_stats,
        "ganancia": {
            "hoy": profit_hoy,
            "semana": profit_semana,
            "mes": profit_mes
        },
        "productos_bajo_stock": len(productos_bajo_stock),
        "alertas_pendientes": len(alertas_recientes)
    }

# WebSocket endpoint
@app.websocket("/api/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Handle ping/pong to keep connection alive
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)