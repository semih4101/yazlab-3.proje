from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db, Station, Vehicle, Shipment, Route, Scenario, DistanceMatrix
from functools import wraps
from datetime import datetime, date

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            flash('Bu sayfaya erişim yetkiniz yok', 'danger')
            return redirect(url_for('user.dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    total_stations = Station.query.filter_by(is_active=True).count()
    total_vehicles = Vehicle.query.filter_by(is_active=True).count()
    pending_shipments = Shipment.query.filter_by(status='pending').count()
    total_scenarios = Scenario.query.count()
    
    recent_scenarios = Scenario.query.order_by(Scenario.created_at.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html',
                         total_stations=total_stations,
                         total_vehicles=total_vehicles,
                         pending_shipments=pending_shipments,
                         total_scenarios=total_scenarios,
                         recent_scenarios=recent_scenarios)


def _recalculate_scenario_stats(scenario: Scenario):
    """Senaryonun istatistiklerini rotalar ve kargolardan yeniden hesaplar."""
    routes = Route.query.filter_by(scenario_id=scenario.id).all()

    total_distance = sum(r.total_distance or 0 for r in routes)
    total_cost = sum(r.total_cost or 0 for r in routes)
    total_weight = sum(r.total_weight or 0 for r in routes)
    total_vehicles_used = len(routes)

    # Senaryodaki kargolar
    shipments = Shipment.query.filter_by(scenario_id=scenario.id).all()
    total_shipments = len(shipments)

    # Kiralık araç sayısı (benzersiz araçlardan is_rented True olanlar)
    vehicle_ids = {r.vehicle_id for r in routes if r.vehicle_id}
    vehicles = Vehicle.query.filter(Vehicle.id.in_(vehicle_ids)).all() if vehicle_ids else []
    vehicles_rented = sum(1 for v in vehicles if v.is_rented)

    scenario.total_distance = float(total_distance)
    scenario.total_cost = float(total_cost)
    scenario.total_weight = float(total_weight)
    scenario.total_vehicles_used = int(total_vehicles_used)
    scenario.total_shipments = int(total_shipments)
    scenario.vehicles_rented = int(vehicles_rented)

@admin_bp.route('/stations')
@login_required
@admin_required
def stations():
    stations = Station.query.all()
    return render_template('admin/stations.html', stations=stations)

@admin_bp.route('/stations/add', methods=['POST'])
@login_required
@admin_required
def add_station():
    name = request.form.get('name')
    latitude = request.form.get('latitude')
    longitude = request.form.get('longitude')
    
    if not all([name, latitude, longitude]):
        flash('Tüm alanları doldurun', 'danger')
        return redirect(url_for('admin.stations'))
    
    if Station.query.filter_by(name=name).first():
        flash('Bu isimde bir istasyon zaten var', 'danger')
        return redirect(url_for('admin.stations'))
    
    station = Station(
        name=name,
        latitude=float(latitude),
        longitude=float(longitude),
        is_active=True
    )
    
    db.session.add(station)
    db.session.commit()
    
    flash('İstasyon başarıyla eklendi', 'success')
    return redirect(url_for('admin.stations'))

@admin_bp.route('/stations/<int:station_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_station(station_id):
    station = Station.query.get_or_404(station_id)
    station.is_active = not station.is_active
    db.session.commit()
    
    status = 'aktif' if station.is_active else 'pasif'
    return jsonify({'success': True, 'message': f'İstasyon {status} duruma getirildi'})

@admin_bp.route('/vehicles')
@login_required
@admin_required
def vehicles():
    vehicles = Vehicle.query.all()
    return render_template('admin/vehicles.html', vehicles=vehicles)

@admin_bp.route('/vehicles/add', methods=['POST'])
@login_required
@admin_required
def add_vehicle():
    """Yeni araç ekle (normal veya kiralık)."""
    name = request.form.get('name', '').strip()
    capacity = request.form.get('capacity', '').strip()
    vehicle_type = request.form.get('vehicle_type', 'owned')  # owned|rented
    rental_cost = request.form.get('rental_cost', '').strip()

    if not name or not capacity:
        flash('İsim ve kapasite zorunlu alanlardır', 'danger')
        return redirect(url_for('admin.vehicles'))

    try:
        capacity_val = float(capacity)
        if capacity_val <= 0:
            raise ValueError
    except Exception:
        flash('Geçerli bir kapasite giriniz', 'danger')
        return redirect(url_for('admin.vehicles'))

    is_rented = vehicle_type == 'rented'
    rental_cost_val = 0.0
    if is_rented:
        try:
            rental_cost_val = float(rental_cost or 0)
            if rental_cost_val <= 0:
                flash('Kiralık araç için pozitif bir kiralama maliyeti giriniz', 'danger')
                return redirect(url_for('admin.vehicles'))
        except Exception:
            flash('Geçerli bir kiralama maliyeti giriniz', 'danger')
            return redirect(url_for('admin.vehicles'))

    vehicle = Vehicle(
        name=name,
        capacity=capacity_val,
        rental_cost=rental_cost_val,
        is_rented=is_rented,
        is_active=True
    )

    db.session.add(vehicle)
    db.session.commit()

    flash('Araç başarıyla eklendi', 'success')
    return redirect(url_for('admin.vehicles'))

@admin_bp.route('/vehicles/<int:vehicle_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_vehicle(vehicle_id):
    """Aracı aktif/pasif durumuna getir."""
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    vehicle.is_active = not vehicle.is_active
    db.session.commit()
    flash(f'Araç {"aktif" if vehicle.is_active else "pasif"} yapıldı', 'success')
    return redirect(url_for('admin.vehicles'))

@admin_bp.route('/vehicles/<int:vehicle_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_vehicle(vehicle_id):
    """Aracı sil. Eğer rota tarafından kullanılıyorsa silme ve uyar."""
    vehicle = Vehicle.query.get_or_404(vehicle_id)

    # Herhangi bir rota bu aracı kullanıyorsa silmeyi engelle
    route_exists = Route.query.filter_by(vehicle_id=vehicle.id).first() is not None
    if route_exists:
        flash('Bu araç rotalarda kullanılıyor, silinemez. İsterseniz pasif yapabilirsiniz.', 'warning')
        return redirect(url_for('admin.vehicles'))

    db.session.delete(vehicle)
    db.session.commit()
    flash('Araç silindi', 'success')
    return redirect(url_for('admin.vehicles'))

@admin_bp.route('/shipments')
@login_required
@admin_required
def shipments():
    status_filter = request.args.get('status', 'all')
    
    query = Shipment.query
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    
    shipments = query.order_by(Shipment.created_at.desc()).all()
    scenarios = Scenario.query.order_by(Scenario.created_at.desc()).all()
    return render_template('admin/shipments.html', shipments=shipments, status_filter=status_filter, scenarios=scenarios)


@admin_bp.route('/shipments/<int:shipment_id>/dispatch', methods=['POST'])
@login_required
@admin_required
def dispatch_shipment(shipment_id):
    """Kargoyu yola çıkarır ve doğrudan teslim edildi olarak işaretler. Senaryoyu tamamlandı yapabilir."""
    shipment = Shipment.query.get_or_404(shipment_id)

    if shipment.status == 'delivered':
        flash('Kargo zaten teslim edildi', 'info')
        return redirect(request.referrer or url_for('admin.shipments'))


    # Durumu teslim edilmişe çekiyoruz
    shipment.status = 'delivered'
    shipment.delivery_date = datetime.now()
    if not shipment.planned_date:
        shipment.planned_date = datetime.now()

    # Eğer kargo bir senaryoya bağlıysa, senaryo tamamlandı olarak işaretle
    if shipment.scenario_id:
        scenario = Scenario.query.get(shipment.scenario_id)
        if scenario:
            scenario.status = 'completed'

    db.session.commit()

    flash('Kargo yola çıkarıldı ve teslim edildi olarak işaretlendi', 'success')
    return redirect(request.referrer or url_for('admin.shipments'))


@admin_bp.route('/shipments/dispatch-scenario', methods=['POST'])
@login_required
@admin_required
def dispatch_scenario():
    """Seçilen senaryodaki tüm kargoları toplu şekilde teslim edilmiş olarak işaretler."""
    scenario_id = request.form.get('scenario_id')
    if not scenario_id:
        flash('Senaryo seçilmedi', 'danger')
        return redirect(request.referrer or url_for('admin.shipments'))

    scenario = Scenario.query.get(scenario_id)
    if not scenario:
        flash('Geçersiz senaryo', 'danger')
        return redirect(request.referrer or url_for('admin.shipments'))

    # Senaryoya bağlı tüm rotalardaki kargoları topla
    routes = Route.query.filter_by(scenario_id=scenario.id).all()
    total_updated = 0
    now = datetime.now()

    for route in routes:
        for shipment in route.shipments:
            if shipment.status != 'delivered':
                shipment.status = 'delivered'
                shipment.delivery_date = now
                if not shipment.planned_date:
                    shipment.planned_date = now
                total_updated += 1

    # Senaryo istatistiklerini güncelle ve tamamlandı yap
    _recalculate_scenario_stats(scenario)
    scenario.status = 'completed'
    db.session.commit()

    flash(f'Senaryo için {total_updated} kargo teslim edildi olarak işaretlendi', 'success')
    return redirect(url_for('admin.shipments'))


@admin_bp.route('/scenarios/<int:scenario_id>/recalculate', methods=['POST'])
@login_required
@admin_required
def recalculate_scenario(scenario_id):
    """Senaryo istatistiklerini manuel olarak yeniden hesapla."""
    scenario = Scenario.query.get_or_404(scenario_id)
    _recalculate_scenario_stats(scenario)
    db.session.commit()
    flash('Senaryo istatistikleri yeniden hesaplandı', 'success')
    return redirect(url_for('admin.scenario_detail', scenario_id=scenario.id))

@admin_bp.route('/route-planning')
@login_required
@admin_required
def route_planning():
    # Get next day's pending shipments
    tomorrow = date.today()
    pending_shipments = Shipment.query.filter_by(status='pending').all()
    
    # Group by station
    station_data = {}
    for shipment in pending_shipments:
        if shipment.station_id not in station_data:
            station_data[shipment.station_id] = {
                'station': shipment.station,
                'count': 0,
                'total_weight': 0,
                'shipments': []
            }
        station_data[shipment.station_id]['count'] += 1
        station_data[shipment.station_id]['total_weight'] += shipment.weight
        station_data[shipment.station_id]['shipments'].append(shipment)
    
    vehicles = Vehicle.query.filter_by(is_active=True).all()
    scenarios = Scenario.query.order_by(Scenario.created_at.desc()).all()
    
    return render_template('admin/route_planning.html',
                         station_data=station_data,
                         vehicles=vehicles,
                         scenarios=scenarios)

@admin_bp.route('/scenarios')
@login_required
@admin_required
def scenarios():
    scenarios = Scenario.query.order_by(Scenario.created_at.desc()).all()
    return render_template('admin/scenarios.html', scenarios=scenarios)

@admin_bp.route('/scenarios/<int:scenario_id>')
@login_required
@admin_required
def scenario_detail(scenario_id):
    scenario = Scenario.query.get_or_404(scenario_id)
    routes = Route.query.filter_by(scenario_id=scenario_id).all()
    
    # Get all stations for lookup
    all_stations = {s.id: s for s in Station.query.all()}
    
    # Convert routes to dict for JSON serialization in template
    routes_data = [r.to_dict() for r in routes]
    
    return render_template('admin/scenario_detail.html', 
                         scenario=scenario, 
                         routes=routes,
                         routes_data=routes_data,
                         stations=all_stations)

@admin_bp.route('/map')
@login_required
@admin_required
def map_view():
    """Tum rotaları harita üzerinde göster"""
    return render_template('admin/routes_map.html')

@admin_bp.route('/analysis')
@login_required
@admin_required
def analysis():
    """Senaryo analiz ve karsilastirmasi"""
    return render_template('admin/analysis.html')
