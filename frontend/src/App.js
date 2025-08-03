import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';

const API_BASE = process.env.REACT_APP_BACKEND_URL;

function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [dashboardData, setDashboardData] = useState(null);
  const [ventas, setVentas] = useState([]);
  const [gastos, setGastos] = useState([]);
  const [productos, setProductos] = useState([]);
  const [alertas, setAlertas] = useState([]);
  const [recomendaciones, setRecomendaciones] = useState([]);
  const [clima, setClima] = useState(null);
  const [location, setLocation] = useState(null);
  const [loading, setLoading] = useState(false);
  const [socket, setSocket] = useState(null);

  // Form states
  const [ventaForm, setVentaForm] = useState({
    cliente: '',
    servicio: '',
    cantidad: 1,
    precio_unitario: 0,
    productos_usados: {}
  });

  const [gastoForm, setGastoForm] = useState({
    concepto: '',
    categoria: '',
    monto: 0,
    descripcion: ''
  });

  const [productoForm, setProductoForm] = useState({
    nombre: '',
    categoria: 'detergente',
    stock_actual: 0,
    stock_minimo: 10,
    precio_unitario: 0,
    unidad: 'kg'
  });

  // WebSocket connection
  useEffect(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${API_BASE.replace('https://', '').replace('http://', '')}/api/ws`;
    
    const ws = new WebSocket(wsUrl);
    
    ws.onopen = () => {
      console.log('WebSocket connected');
      setSocket(ws);
    };
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'alert') {
        setAlertas(prev => [data.data, ...prev]);
        // Show browser notification if supported
        if ('Notification' in window && Notification.permission === 'granted') {
          new Notification('Nueva Alerta', {
            body: data.data.mensaje,
            icon: '/favicon.ico'
          });
        }
      }
    };
    
    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setSocket(null);
    };
    
    // Keep connection alive
    const interval = setInterval(() => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send('ping');
      }
    }, 30000);
    
    return () => {
      clearInterval(interval);
      ws.close();
    };
  }, []);

  // Request notification permission
  useEffect(() => {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission();
    }
  }, []);

  // Get user location
  useEffect(() => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const { latitude, longitude } = position.coords;
          setLocation({ lat: latitude, lon: longitude });
        },
        (error) => {
          console.log('Geolocation error:', error);
          // Use default location (Mexico City)
          setLocation({ lat: 19.4326, lon: -99.1332 });
        }
      );
    } else {
      // Use default location
      setLocation({ lat: 19.4326, lon: -99.1332 });
    }
  }, []);

  // Load data when component mounts
  useEffect(() => {
    if (activeTab === 'dashboard') {
      loadDashboardData();
    } else if (activeTab === 'ventas') {
      loadVentas();
    } else if (activeTab === 'gastos') {
      loadGastos();
    } else if (activeTab === 'inventario') {
      loadProductos();
    } else if (activeTab === 'alertas') {
      loadAlertas();
    }
  }, [activeTab]);

  // Load weather and recommendations when location is available
  useEffect(() => {
    if (location) {
      loadWeather();
      loadRecommendations();
    }
  }, [location]);

  const loadDashboardData = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API_BASE}/api/dashboard`);
      setDashboardData(response.data);
    } catch (error) {
      console.error('Error loading dashboard:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadVentas = async () => {
    try {
      const response = await axios.get(`${API_BASE}/api/ventas`);
      setVentas(response.data);
    } catch (error) {
      console.error('Error loading ventas:', error);
    }
  };

  const loadGastos = async () => {
    try {
      const response = await axios.get(`${API_BASE}/api/gastos`);
      setGastos(response.data);
    } catch (error) {
      console.error('Error loading gastos:', error);
    }
  };

  const loadProductos = async () => {
    try {
      const response = await axios.get(`${API_BASE}/api/productos`);
      setProductos(response.data);
    } catch (error) {
      console.error('Error loading productos:', error);
    }
  };

  const loadAlertas = async () => {
    try {
      const response = await axios.get(`${API_BASE}/api/alertas`);
      setAlertas(response.data);
    } catch (error) {
      console.error('Error loading alertas:', error);
    }
  };

  const loadWeather = async () => {
    if (!location) return;
    try {
      const response = await axios.get(`${API_BASE}/api/clima`, {
        params: { lat: location.lat, lon: location.lon }
      });
      setClima(response.data);
    } catch (error) {
      console.error('Error loading weather:', error);
    }
  };

  const loadRecommendations = async () => {
    if (!location) return;
    try {
      const response = await axios.get(`${API_BASE}/api/recomendaciones`, {
        params: { lat: location.lat, lon: location.lon }
      });
      setRecomendaciones(response.data);
    } catch (error) {
      console.error('Error loading recommendations:', error);
    }
  };

  const createVenta = async (e) => {
    e.preventDefault();
    try {
      const ventaData = {
        ...ventaForm,
        total: ventaForm.cantidad * ventaForm.precio_unitario
      };
      
      await axios.post(`${API_BASE}/api/ventas`, ventaData);
      setVentaForm({
        cliente: '',
        servicio: '',
        cantidad: 1,
        precio_unitario: 0,
        productos_usados: {}
      });
      
      if (activeTab === 'ventas') {
        loadVentas();
      }
      
      alert('Venta registrada exitosamente');
    } catch (error) {
      console.error('Error creating venta:', error);
      alert('Error al registrar venta');
    }
  };

  const createGasto = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API_BASE}/api/gastos`, gastoForm);
      setGastoForm({
        concepto: '',
        categoria: '',
        monto: 0,
        descripcion: ''
      });
      
      if (activeTab === 'gastos') {
        loadGastos();
      }
      
      alert('Gasto registrado exitosamente');
    } catch (error) {
      console.error('Error creating gasto:', error);
      alert('Error al registrar gasto');
    }
  };

  const createProducto = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API_BASE}/api/productos`, productoForm);
      setProductoForm({
        nombre: '',
        categoria: 'detergente',
        stock_actual: 0,
        stock_minimo: 10,
        precio_unitario: 0,
        unidad: 'kg'
      });
      
      loadProductos();
      alert('Producto creado exitosamente');
    } catch (error) {
      console.error('Error creating producto:', error);
      alert('Error al crear producto');
    }
  };

  const marcarAlertaLeida = async (alertaId) => {
    try {
      await axios.put(`${API_BASE}/api/alertas/${alertaId}/marcar-leida`);
      setAlertas(prev => prev.map(a => 
        a.id === alertaId ? { ...a, leida: true } : a
      ));
    } catch (error) {
      console.error('Error marking alert as read:', error);
    }
  };

  const formatCurrency = (amount) => {
    return new Intl.NumberFormat('es-MX', {
      style: 'currency',
      currency: 'MXN'
    }).format(amount);
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('es-MX', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-blue-600 text-white shadow-lg">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <h1 className="text-2xl font-bold">🧺 Lavandería Pro</h1>
            <div className="flex items-center space-x-4">
              {clima && (
                <div className="hidden md:flex items-center space-x-2 text-sm">
                  <span>{clima.weather?.[0]?.description || 'N/A'}</span>
                  <span>{Math.round(clima.main?.temp || 0)}°C</span>
                </div>
              )}
              {socket && (
                <div className="flex items-center space-x-1">
                  <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
                  <span className="text-xs">Conectado</span>
                </div>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Navigation */}
      <nav className="bg-white shadow-sm border-b sticky top-0 z-10">
        <div className="container mx-auto px-4">
          <div className="flex space-x-0 overflow-x-auto">
            {[
              { id: 'dashboard', label: '📊 Dashboard', icon: '📊' },
              { id: 'ventas', label: '💰 Ventas', icon: '💰' },
              { id: 'gastos', label: '💸 Gastos', icon: '💸' },
              { id: 'inventario', label: '📦 Inventario', icon: '📦' },
              { id: 'recomendaciones', label: '🌤️ Clima & Stock', icon: '🌤️' },
              { id: 'alertas', label: '🔔 Alertas', icon: '🔔' }
            ].map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center space-x-2 px-4 py-3 text-sm font-medium border-b-2 whitespace-nowrap ${
                  activeTab === tab.id
                    ? 'border-blue-500 text-blue-600 bg-blue-50'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                <span className="text-base">{tab.icon}</span>
                <span className="hidden sm:inline">{tab.label.split(' ')[1]}</span>
              </button>
            ))}
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-6">
        {activeTab === 'dashboard' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <h2 className="text-2xl font-bold text-gray-800">Dashboard</h2>
              <button
                onClick={loadDashboardData}
                className="btn-primary"
              >
                🔄 Actualizar
              </button>
            </div>

            {loading ? (
              <div className="text-center py-12">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
                <p className="mt-4 text-gray-600">Cargando dashboard...</p>
              </div>
            ) : dashboardData && (
              <>
                {/* Stats Cards */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="stats-card bg-green-50 border-green-200">
                    <div className="text-green-600 text-2xl mb-2">💰</div>
                    <h3 className="text-sm font-medium text-green-800">Ventas Hoy</h3>
                    <p className="text-2xl font-bold text-green-700">
                      {formatCurrency(dashboardData.ventas.hoy.total)}
                    </p>
                    <p className="text-sm text-green-600">
                      {dashboardData.ventas.hoy.cantidad} servicios
                    </p>
                  </div>

                  <div className="stats-card bg-red-50 border-red-200">
                    <div className="text-red-600 text-2xl mb-2">💸</div>
                    <h3 className="text-sm font-medium text-red-800">Gastos Hoy</h3>
                    <p className="text-2xl font-bold text-red-700">
                      {formatCurrency(dashboardData.gastos.hoy)}
                    </p>
                  </div>

                  <div className="stats-card bg-blue-50 border-blue-200">
                    <div className="text-blue-600 text-2xl mb-2">📈</div>
                    <h3 className="text-sm font-medium text-blue-800">Ganancia Hoy</h3>
                    <p className="text-2xl font-bold text-blue-700">
                      {formatCurrency(dashboardData.ganancia.hoy)}
                    </p>
                  </div>

                  <div className="stats-card bg-yellow-50 border-yellow-200">
                    <div className="text-yellow-600 text-2xl mb-2">⚠️</div>
                    <h3 className="text-sm font-medium text-yellow-800">Alertas</h3>
                    <p className="text-2xl font-bold text-yellow-700">
                      {dashboardData.alertas_pendientes}
                    </p>
                    <p className="text-sm text-yellow-600">Stock bajo: {dashboardData.productos_bajo_stock}</p>
                  </div>
                </div>

                {/* Weekly/Monthly Stats */}
                <div className="grid md:grid-cols-2 gap-6">
                  <div className="card">
                    <h3 className="card-title">📊 Resumen Semanal</h3>
                    <div className="space-y-3">
                      <div className="flex justify-between">
                        <span>Ventas:</span>
                        <span className="font-semibold text-green-600">
                          {formatCurrency(dashboardData.ventas.semana.total)}
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span>Gastos:</span>
                        <span className="font-semibold text-red-600">
                          {formatCurrency(dashboardData.gastos.semana)}
                        </span>
                      </div>
                      <div className="flex justify-between border-t pt-3">
                        <span className="font-medium">Ganancia:</span>
                        <span className="font-bold text-blue-600">
                          {formatCurrency(dashboardData.ganancia.semana)}
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="card">
                    <h3 className="card-title">📊 Resumen Mensual</h3>
                    <div className="space-y-3">
                      <div className="flex justify-between">
                        <span>Ventas:</span>
                        <span className="font-semibold text-green-600">
                          {formatCurrency(dashboardData.ventas.mes.total)}
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span>Gastos:</span>
                        <span className="font-semibold text-red-600">
                          {formatCurrency(dashboardData.gastos.mes)}
                        </span>
                      </div>
                      <div className="flex justify-between border-t pt-3">
                        <span className="font-medium">Ganancia:</span>
                        <span className="font-bold text-blue-600">
                          {formatCurrency(dashboardData.ganancia.mes)}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {activeTab === 'ventas' && (
          <div className="space-y-6">
            <h2 className="text-2xl font-bold text-gray-800">💰 Ventas</h2>

            {/* Nueva Venta Form */}
            <div className="card">
              <h3 className="card-title">Registrar Nueva Venta</h3>
              <form onSubmit={createVenta} className="space-y-4">
                <div className="grid md:grid-cols-2 gap-4">
                  <div>
                    <label className="form-label">Cliente</label>
                    <input
                      type="text"
                      className="form-input"
                      value={ventaForm.cliente}
                      onChange={(e) => setVentaForm({...ventaForm, cliente: e.target.value})}
                      placeholder="Nombre del cliente"
                      required
                    />
                  </div>
                  <div>
                    <label className="form-label">Servicio</label>
                    <select
                      className="form-input"
                      value={ventaForm.servicio}
                      onChange={(e) => setVentaForm({...ventaForm, servicio: e.target.value})}
                      required
                    >
                      <option value="">Seleccionar servicio</option>
                      <option value="Lavado básico">Lavado básico</option>
                      <option value="Lavado premium">Lavado premium</option>
                      <option value="Lavado + Secado">Lavado + Secado</option>
                      <option value="Solo secado">Solo secado</option>
                      <option value="Planchado">Planchado</option>
                    </select>
                  </div>
                  <div>
                    <label className="form-label">Cantidad (kg)</label>
                    <input
                      type="number"
                      className="form-input"
                      value={ventaForm.cantidad}
                      onChange={(e) => setVentaForm({...ventaForm, cantidad: parseInt(e.target.value) || 1})}
                      min="1"
                      required
                    />
                  </div>
                  <div>
                    <label className="form-label">Precio por kg</label>
                    <input
                      type="number"
                      step="0.01"
                      className="form-input"
                      value={ventaForm.precio_unitario}
                      onChange={(e) => setVentaForm({...ventaForm, precio_unitario: parseFloat(e.target.value) || 0})}
                      min="0"
                      required
                    />
                  </div>
                </div>
                <div className="flex items-center justify-between">
                  <div className="text-lg font-semibold">
                    Total: {formatCurrency(ventaForm.cantidad * ventaForm.precio_unitario)}
                  </div>
                  <button type="submit" className="btn-primary">
                    💰 Registrar Venta
                  </button>
                </div>
              </form>
            </div>

            {/* Lista de Ventas */}
            <div className="card">
              <h3 className="card-title">Ventas Recientes</h3>
              <div className="space-y-3">
                {ventas.length === 0 ? (
                  <p className="text-gray-500 text-center py-8">No hay ventas registradas</p>
                ) : (
                  ventas.map((venta) => (
                    <div key={venta.id} className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
                      <div>
                        <p className="font-semibold">{venta.cliente}</p>
                        <p className="text-sm text-gray-600">
                          {venta.servicio} - {venta.cantidad}kg
                        </p>
                        <p className="text-xs text-gray-500">
                          {formatDate(venta.fecha)}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="font-bold text-green-600">
                          {formatCurrency(venta.total)}
                        </p>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'gastos' && (
          <div className="space-y-6">
            <h2 className="text-2xl font-bold text-gray-800">💸 Gastos</h2>

            {/* Nuevo Gasto Form */}
            <div className="card">
              <h3 className="card-title">Registrar Nuevo Gasto</h3>
              <form onSubmit={createGasto} className="space-y-4">
                <div className="grid md:grid-cols-2 gap-4">
                  <div>
                    <label className="form-label">Concepto</label>
                    <input
                      type="text"
                      className="form-input"
                      value={gastoForm.concepto}
                      onChange={(e) => setGastoForm({...gastoForm, concepto: e.target.value})}
                      placeholder="Descripción del gasto"
                      required
                    />
                  </div>
                  <div>
                    <label className="form-label">Categoría</label>
                    <select
                      className="form-input"
                      value={gastoForm.categoria}
                      onChange={(e) => setGastoForm({...gastoForm, categoria: e.target.value})}
                      required
                    >
                      <option value="">Seleccionar categoría</option>
                      <option value="Suministros">Suministros</option>
                      <option value="Servicios">Servicios (agua, luz, gas)</option>
                      <option value="Mantenimiento">Mantenimiento</option>
                      <option value="Salarios">Salarios</option>
                      <option value="Marketing">Marketing</option>
                      <option value="Otros">Otros</option>
                    </select>
                  </div>
                  <div>
                    <label className="form-label">Monto</label>
                    <input
                      type="number"
                      step="0.01"
                      className="form-input"
                      value={gastoForm.monto}
                      onChange={(e) => setGastoForm({...gastoForm, monto: parseFloat(e.target.value) || 0})}
                      min="0"
                      required
                    />
                  </div>
                  <div>
                    <label className="form-label">Descripción adicional</label>
                    <input
                      type="text"
                      className="form-input"
                      value={gastoForm.descripcion}
                      onChange={(e) => setGastoForm({...gastoForm, descripcion: e.target.value})}
                      placeholder="Detalles adicionales (opcional)"
                    />
                  </div>
                </div>
                <div className="flex justify-end">
                  <button type="submit" className="btn-primary">
                    💸 Registrar Gasto
                  </button>
                </div>
              </form>
            </div>

            {/* Lista de Gastos */}
            <div className="card">
              <h3 className="card-title">Gastos Recientes</h3>
              <div className="space-y-3">
                {gastos.length === 0 ? (
                  <p className="text-gray-500 text-center py-8">No hay gastos registrados</p>
                ) : (
                  gastos.map((gasto) => (
                    <div key={gasto.id} className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
                      <div>
                        <p className="font-semibold">{gasto.concepto}</p>
                        <p className="text-sm text-gray-600">{gasto.categoria}</p>
                        {gasto.descripcion && (
                          <p className="text-sm text-gray-500">{gasto.descripcion}</p>
                        )}
                        <p className="text-xs text-gray-500">
                          {formatDate(gasto.fecha)}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="font-bold text-red-600">
                          {formatCurrency(gasto.monto)}
                        </p>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'inventario' && (
          <div className="space-y-6">
            <h2 className="text-2xl font-bold text-gray-800">📦 Inventario</h2>

            {/* Nuevo Producto Form */}
            <div className="card">
              <h3 className="card-title">Agregar Nuevo Producto</h3>
              <form onSubmit={createProducto} className="space-y-4">
                <div className="grid md:grid-cols-2 gap-4">
                  <div>
                    <label className="form-label">Nombre del Producto</label>
                    <input
                      type="text"
                      className="form-input"
                      value={productoForm.nombre}
                      onChange={(e) => setProductoForm({...productoForm, nombre: e.target.value})}
                      placeholder="Ej: Detergente Ariel"
                      required
                    />
                  </div>
                  <div>
                    <label className="form-label">Categoría</label>
                    <select
                      className="form-input"
                      value={productoForm.categoria}
                      onChange={(e) => setProductoForm({...productoForm, categoria: e.target.value})}
                      required
                    >
                      <option value="detergente">Detergente</option>
                      <option value="suavizante">Suavizante</option>
                      <option value="bolsas">Bolsas</option>
                    </select>
                  </div>
                  <div>
                    <label className="form-label">Stock Actual</label>
                    <input
                      type="number"
                      className="form-input"
                      value={productoForm.stock_actual}
                      onChange={(e) => setProductoForm({...productoForm, stock_actual: parseInt(e.target.value) || 0})}
                      min="0"
                      required
                    />
                  </div>
                  <div>
                    <label className="form-label">Stock Mínimo</label>
                    <input
                      type="number"
                      className="form-input"
                      value={productoForm.stock_minimo}
                      onChange={(e) => setProductoForm({...productoForm, stock_minimo: parseInt(e.target.value) || 0})}
                      min="0"
                      required
                    />
                  </div>
                  <div>
                    <label className="form-label">Precio Unitario</label>
                    <input
                      type="number"
                      step="0.01"
                      className="form-input"
                      value={productoForm.precio_unitario}
                      onChange={(e) => setProductoForm({...productoForm, precio_unitario: parseFloat(e.target.value) || 0})}
                      min="0"
                      required
                    />
                  </div>
                  <div>
                    <label className="form-label">Unidad</label>
                    <select
                      className="form-input"
                      value={productoForm.unidad}
                      onChange={(e) => setProductoForm({...productoForm, unidad: e.target.value})}
                      required
                    >
                      <option value="kg">Kilogramos (kg)</option>
                      <option value="litros">Litros</option>
                      <option value="unidades">Unidades</option>
                    </select>
                  </div>
                </div>
                <div className="flex justify-end">
                  <button type="submit" className="btn-primary">
                    📦 Agregar Producto
                  </button>
                </div>
              </form>
            </div>

            {/* Lista de Productos */}
            <div className="card">
              <h3 className="card-title">Inventario Actual</h3>
              <div className="grid gap-4">
                {productos.length === 0 ? (
                  <p className="text-gray-500 text-center py-8">No hay productos en inventario</p>
                ) : (
                  productos.map((producto) => (
                    <div key={producto.id} className={`p-4 rounded-lg border-l-4 ${
                      producto.stock_actual <= producto.stock_minimo 
                        ? 'bg-red-50 border-red-400' 
                        : 'bg-gray-50 border-green-400'
                    }`}>
                      <div className="flex justify-between items-start">
                        <div>
                          <h4 className="font-semibold">{producto.nombre}</h4>
                          <p className="text-sm text-gray-600 capitalize">
                            {producto.categoria} - {formatCurrency(producto.precio_unitario)}/{producto.unidad}
                          </p>
                          <div className="flex items-center space-x-4 mt-2">
                            <span className={`text-sm font-medium ${
                              producto.stock_actual <= producto.stock_minimo 
                                ? 'text-red-600' 
                                : 'text-green-600'
                            }`}>
                              Stock: {producto.stock_actual} {producto.unidad}
                            </span>
                            <span className="text-sm text-gray-500">
                              Mínimo: {producto.stock_minimo} {producto.unidad}
                            </span>
                          </div>
                        </div>
                        {producto.stock_actual <= producto.stock_minimo && (
                          <div className="text-red-600 text-2xl">⚠️</div>
                        )}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'recomendaciones' && (
          <div className="space-y-6">
            <h2 className="text-2xl font-bold text-gray-800">🌤️ Clima & Recomendaciones</h2>

            {/* Weather Info */}
            {clima && (
              <div className="card">
                <h3 className="card-title">Clima Actual</h3>
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-lg font-semibold capitalize">
                      {clima.weather?.[0]?.description || 'N/A'}
                    </p>
                    <p className="text-sm text-gray-600">
                      Temperatura: {Math.round(clima.main?.temp || 0)}°C
                    </p>
                    <p className="text-sm text-gray-600">
                      Humedad: {clima.main?.humidity || 0}%
                    </p>
                  </div>
                  <div className="text-4xl">
                    {clima.weather?.[0]?.main === 'Rain' ? '🌧️' :
                     clima.weather?.[0]?.main === 'Clear' ? '☀️' :
                     clima.weather?.[0]?.main === 'Clouds' ? '☁️' : '🌤️'}
                  </div>
                </div>
              </div>
            )}

            {/* Stock Recommendations */}
            <div className="card">
              <div className="flex items-center justify-between mb-4">
                <h3 className="card-title">Recomendaciones de Stock</h3>
                <button
                  onClick={loadRecommendations}
                  className="btn-secondary"
                >
                  🔄 Actualizar
                </button>
              </div>
              
              <div className="space-y-4">
                {recomendaciones.length === 0 ? (
                  <p className="text-gray-500 text-center py-8">
                    No hay recomendaciones disponibles
                  </p>
                ) : (
                  recomendaciones.map((rec, index) => (
                    <div key={index} className={`p-4 rounded-lg border-l-4 ${
                      rec.urgencia === 'alta' ? 'bg-red-50 border-red-400' :
                      rec.urgencia === 'media' ? 'bg-yellow-50 border-yellow-400' :
                      'bg-blue-50 border-blue-400'
                    }`}>
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <h4 className="font-semibold">{rec.nombre_producto}</h4>
                          <p className="text-sm text-gray-600 mt-1">
                            {rec.razon_clima}
                          </p>
                          <div className="flex items-center space-x-4 mt-2">
                            <span className="text-sm">
                              Stock actual: <span className="font-medium">{rec.stock_actual}</span>
                            </span>
                            <span className="text-sm">
                              Recomendado: <span className="font-medium text-blue-600">
                                +{rec.cantidad_recomendada}
                              </span>
                            </span>
                          </div>
                        </div>
                        <div className={`px-2 py-1 rounded text-xs font-medium ${
                          rec.urgencia === 'alta' ? 'bg-red-200 text-red-800' :
                          rec.urgencia === 'media' ? 'bg-yellow-200 text-yellow-800' :
                          'bg-blue-200 text-blue-800'
                        }`}>
                          {rec.urgencia.toUpperCase()}
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'alertas' && (
          <div className="space-y-6">
            <h2 className="text-2xl font-bold text-gray-800">🔔 Alertas</h2>

            <div className="card">
              <h3 className="card-title">Alertas Recientes</h3>
              <div className="space-y-3">
                {alertas.length === 0 ? (
                  <p className="text-gray-500 text-center py-8">No hay alertas</p>
                ) : (
                  alertas.map((alerta) => (
                    <div
                      key={alerta.id}
                      className={`p-4 rounded-lg border-l-4 cursor-pointer ${
                        alerta.leida 
                          ? 'bg-gray-50 border-gray-300 opacity-75'
                          : alerta.tipo === 'stock_bajo' 
                            ? 'bg-red-50 border-red-400'
                            : alerta.tipo === 'gasto_elevado'
                              ? 'bg-yellow-50 border-yellow-400'
                              : 'bg-blue-50 border-blue-400'
                      }`}
                      onClick={() => !alerta.leida && marcarAlertaLeida(alerta.id)}
                    >
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <div className="flex items-center space-x-2">
                            <span className="text-lg">
                              {alerta.tipo === 'stock_bajo' ? '⚠️' :
                               alerta.tipo === 'gasto_elevado' ? '💸' :
                               alerta.tipo === 'nueva_venta' ? '💰' : '🔔'}
                            </span>
                            <p className={`font-medium ${alerta.leida ? 'text-gray-600' : 'text-gray-900'}`}>
                              {alerta.mensaje}
                            </p>
                          </div>
                          <p className="text-sm text-gray-500 mt-1">
                            {formatDate(alerta.fecha)}
                          </p>
                        </div>
                        {!alerta.leida && (
                          <div className="w-3 h-3 bg-blue-500 rounded-full"></div>
                        )}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;