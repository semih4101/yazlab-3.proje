from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, Station, Vehicle, Shipment, Route, Scenario
from route_optimizer import RouteOptimizer
from datetime import datetime, date, timedelta
from functools import wraps

api_bp = Blueprint('api', __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({'error': 'Giriş gerekli'}), 401
        if not current_user.is_admin:
            return jsonify({'error': 'Yetkisiz erişim'}), 403
        return f(*args, **kwargs)
    return decorated_function

@api_bp.route('/stations', methods=['GET'])
@login_required
def get_stations():
    """Tüm istasyonları getir"""
    stations = Station.query.filter_by(is_active=True).all()
    return jsonify([station.to_dict() for station in stations])

@api_bp.route('/stations/<int:station_id>', methods=['GET'])
@login_required
def get_station(station_id):
    """Belirli bir istasyonu getir"""
    station = Station.query.get_or_404(station_id)
    return jsonify(station.to_dict())

@api_bp.route('/vehicles', methods=['GET'])
@login_required
def get_vehicles():
    """Tüm araçları getir"""
    vehicles = Vehicle.query.filter_by(is_active=True).all()
    return jsonify([vehicle.to_dict() for vehicle in vehicles])

@api_bp.route('/shipments/pending', methods=['GET'])
@login_required
@admin_required
def get_pending_shipments():
    """Bekleyen kargoları getir"""
    shipments = Shipment.query.filter_by(status='pending').all()
    
    # Group by station
    grouped = {}
    for shipment in shipments:
        if shipment.station_id not in grouped:
            grouped[shipment.station_id] = {
                'station': shipment.station.to_dict(),
                'count': 0,
                'total_weight': 0,
                'shipments': []
            }
        grouped[shipment.station_id]['count'] += 1
        grouped[shipment.station_id]['total_weight'] += shipment.weight
        grouped[shipment.station_id]['shipments'].append(shipment.to_dict())
    
    return jsonify(grouped)

@api_bp.route('/plan-routes', methods=['POST'])
@login_required
@admin_required
def plan_routes():
    """Rota planlaması yap"""
    try:
        data = request.get_json()
        
        scenario_type = data.get('scenario_type')  # unlimited_vehicles, limited_vehicles_max_weight, limited_vehicles_max_count
        scenario_name = data.get('scenario_name')
        
        if not scenario_type or not scenario_name:
            return jsonify({'error': 'Senaryo tipi ve ismi gerekli'}), 400
        
        # Get pending shipments
        pending_shipments = Shipment.query.filter_by(status='pending').all()
        
        if not pending_shipments:
            return jsonify({'error': 'Planlanacak kargo bulunamadı'}), 400
        
        # Group shipments by station
        shipment_data = {}
        for shipment in pending_shipments:
            if shipment.station_id not in shipment_data:
                shipment_data[shipment.station_id] = {
                    'station': shipment.station,
                    'count': 0,
                    'total_weight': 0,
                    'shipments': []
                }
            shipment_data[shipment.station_id]['count'] += 1
            shipment_data[shipment.station_id]['total_weight'] += shipment.weight
            shipment_data[shipment.station_id]['shipments'].append(shipment)
        
        # Get available vehicles
        vehicles = Vehicle.query.filter_by(is_active=True).all()
        vehicle_list = [v.to_dict() for v in vehicles]
        
        # Initialize optimizer
        optimizer = RouteOptimizer()
        
        # Run optimization based on scenario type
        routes_data = []
        accepted_shipments = pending_shipments
        
        if scenario_type == 'unlimited_vehicles':
            routes_data = optimizer.optimize_unlimited_vehicles(shipment_data, vehicle_list)
        
        elif scenario_type == 'limited_vehicles_max_weight':
            routes_data, accepted_shipments = optimizer.optimize_limited_vehicles_max_weight(
                shipment_data, vehicle_list
            )
        
        elif scenario_type == 'limited_vehicles_max_count':
            routes_data, accepted_shipments = optimizer.optimize_limited_vehicles_max_count(
                shipment_data, vehicle_list
            )
        
        else:
            return jsonify({'error': 'Geçersiz senaryo tipi'}), 400
        
        # Create scenario
        scenario = Scenario(
            name=scenario_name,
            scenario_type=scenario_type,
            planned_date=date.today(),
            total_vehicles_used=len(routes_data),
            total_distance=sum(r['total_distance'] for r in routes_data),
            total_cost=sum(r['total_cost'] for r in routes_data),
            total_shipments=len(accepted_shipments),
            total_weight=sum(s.weight for s in accepted_shipments),
            vehicles_rented=sum(1 for r in routes_data if r['vehicle'].get('is_rented', False)),
            status='active'
        )
        
        db.session.add(scenario)
        db.session.flush()  # Get scenario ID
        
        # Create routes and update shipments
        created_routes = []
        for route_data in routes_data:
            # Get or create vehicle
            vehicle_id = route_data['vehicle']['id']
            
            if route_data['vehicle'].get('is_rented', False):
                # Create rented vehicle
                new_vehicle = Vehicle(
                    name=f"Kiralık Araç {vehicle_id}",
                    capacity=route_data['vehicle']['capacity'],
                    rental_cost=route_data['vehicle']['rental_cost'],
                    is_rented=True,
                    is_active=True
                )
                db.session.add(new_vehicle)
                db.session.flush()
                vehicle_id = new_vehicle.id
            
            route = Route(
                vehicle_id=vehicle_id,
                scenario_id=scenario.id,
                route_order=route_data['route_order'],
                total_distance=route_data['total_distance'],
                total_cost=route_data['total_cost'],
                total_weight=route_data['total_weight'],
                path_coordinates=route_data['path_coordinates']
            )
            
            db.session.add(route)
            db.session.flush()
            
            # Update shipments
            shipments_in_route = route_data.get('shipments', [])
            for shipment in shipments_in_route:
                if hasattr(shipment, 'id'):  # It's a model object
                    shipment_obj = shipment
                else:  # It's a dict
                    shipment_obj = Shipment.query.get(shipment['id'])
                
                if shipment_obj:
                    shipment_obj.status = 'planned'
                    shipment_obj.planned_date = datetime.now()
                    shipment_obj.scenario_id = scenario.id
                    shipment_obj.route_id = route.id
            
            created_routes.append(route.to_dict())
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'scenario': scenario.to_dict(),
            'routes': created_routes,
            'message': f'{len(created_routes)} rota başarıyla oluşturuldu'
        })
    
    except Exception as e:
        db.session.rollback()
        import traceback
        error_trace = traceback.format_exc()
        print(f"ERROR in plan_routes: {str(e)}")
        print(error_trace)
        return jsonify({'error': f'Sunucu hatası: {str(e)}', 'trace': error_trace}), 500

@api_bp.route('/scenarios', methods=['GET'])
@login_required
def get_scenarios():
    """Tüm senaryoları getir"""
    scenarios = Scenario.query.order_by(Scenario.created_at.desc()).all()
    return jsonify([scenario.to_dict() for scenario in scenarios])

@api_bp.route('/scenarios/<int:scenario_id>', methods=['GET'])
@login_required
def get_scenario(scenario_id):
    """Belirli bir senaryoyu getir"""
    scenario = Scenario.query.get_or_404(scenario_id)
    routes = Route.query.filter_by(scenario_id=scenario_id).all()
    
    routes_data = []
    for route in routes:
        route_dict = route.to_dict()
        
        # Add station details
        stations = []
        for station_id in route.route_order:
            station = Station.query.get(station_id)
            if station:
                stations.append(station.to_dict())
        route_dict['stations'] = stations
        
        # Add shipment details
        route_dict['shipments'] = [s.to_dict() for s in route.shipments]
        
        # Ensure path_coordinates is present
        if not route_dict.get('path_coordinates'):
            route_dict['path_coordinates'] = []
        
        routes_data.append(route_dict)
    
    return jsonify({
        'scenario': scenario.to_dict(),
        'routes': routes_data
    })

@api_bp.route('/scenarios/<int:scenario_id>/routes', methods=['GET'])
@login_required
def get_scenario_routes(scenario_id):
    """Senaryo rotalarını getir"""
    routes = Route.query.filter_by(scenario_id=scenario_id).all()
    
    routes_data = []
    for route in routes:
        route_dict = route.to_dict()
        
        # Add station details
        stations = []
        for station_id in route.route_order:
            station = Station.query.get(station_id)
            if station:
                stations.append(station.to_dict())
        route_dict['stations'] = stations
        
        # Add shipment details
        route_dict['shipments'] = [s.to_dict() for s in route.shipments]
        
        routes_data.append(route_dict)
    
    return jsonify(routes_data)

@api_bp.route('/routes/<int:route_id>', methods=['GET'])
@login_required
def get_route(route_id):
    """Belirli bir rotayı getir"""
    route = Route.query.get_or_404(route_id)
    
    # Check access
    if not current_user.is_admin:
        # User can only see their own shipments' routes
        user_shipments = [s.id for s in route.shipments if s.user_id == current_user.id]
        if not user_shipments:
            return jsonify({'error': 'Bu rotaya erişim yetkiniz yok'}), 403
    
    route_dict = route.to_dict()
    
    # Add station details
    stations = []
    for station_id in route.route_order:
        station = Station.query.get(station_id)
        if station:
            stations.append(station.to_dict())
    route_dict['stations'] = stations
    
    # Add shipment details (only user's own if not admin)
    if current_user.is_admin:
        route_dict['shipments'] = [s.to_dict() for s in route.shipments]
    else:
        route_dict['shipments'] = [s.to_dict() for s in route.shipments if s.user_id == current_user.id]
    
    return jsonify(route_dict)

@api_bp.route('/stats', methods=['GET'])
@login_required
@admin_required
def get_stats():
    """İstatistikleri getir"""
    total_stations = Station.query.filter_by(is_active=True).count()
    total_vehicles = Vehicle.query.filter_by(is_active=True).count()
    total_shipments = Shipment.query.count()
    total_scenarios = Scenario.query.count()
    
    pending_shipments = Shipment.query.filter_by(status='pending').count()
    planned_shipments = Shipment.query.filter_by(status='planned').count()
    in_transit_shipments = Shipment.query.filter_by(status='in_transit').count()
    delivered_shipments = Shipment.query.filter_by(status='delivered').count()
    
    return jsonify({
        'total_stations': total_stations,
        'total_vehicles': total_vehicles,
        'total_shipments': total_shipments,
        'total_scenarios': total_scenarios,
        'shipment_status': {
            'pending': pending_shipments,
            'planned': planned_shipments,
            'in_transit': in_transit_shipments,
            'delivered': delivered_shipments
        }
    })

@api_bp.route('/user/shipments', methods=['GET'])
@login_required
def get_user_shipments():
    """Kullanici kargolarini getir"""
    shipments = Shipment.query.filter_by(user_id=current_user.id).all()
    return jsonify([s.to_dict() for s in shipments])
