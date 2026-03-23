from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db, Station, Shipment, Route
from datetime import datetime
import secrets

user_bp = Blueprint('user', __name__)

@user_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_admin:
        return redirect(url_for('admin.dashboard'))
    
    user_shipments = Shipment.query.filter_by(user_id=current_user.id).order_by(Shipment.created_at.desc()).all()
    
    stats = {
        'total': len(user_shipments),
        'pending': len([s for s in user_shipments if s.status == 'pending']),
        'in_transit': len([s for s in user_shipments if s.status == 'in_transit']),
        'delivered': len([s for s in user_shipments if s.status == 'delivered'])
    }
    
    return render_template('user/dashboard.html', shipments=user_shipments, stats=stats)

@user_bp.route('/new-shipment', methods=['GET', 'POST'])
@login_required
def new_shipment():
    if request.method == 'POST':
        station_id = request.form.get('station_id')
        weight = request.form.get('weight')
        
        if not station_id or not weight:
            flash('Tüm alanları doldurun', 'danger')
            return redirect(url_for('user.new_shipment'))
        
        station = Station.query.get(station_id)
        if not station or not station.is_active:
            flash('Geçersiz istasyon', 'danger')
            return redirect(url_for('user.new_shipment'))
        
        try:
            weight = float(weight)
            if weight <= 0 or weight > 100:
                flash('Geçersiz ağırlık (0-100 kg arası olmalı)', 'danger')
                return redirect(url_for('user.new_shipment'))
        except ValueError:
            flash('Geçersiz ağırlık değeri', 'danger')
            return redirect(url_for('user.new_shipment'))
        
        # Generate tracking number
        tracking_number = 'KRG' + secrets.token_hex(6).upper()
        
        shipment = Shipment(
            tracking_number=tracking_number,
            user_id=current_user.id,
            station_id=station_id,
            weight=weight,
            status='pending'
        )
        
        db.session.add(shipment)
        db.session.commit()
        
        flash(f'Kargo başarıyla oluşturuldu. Takip No: {tracking_number}', 'success')
        return redirect(url_for('user.dashboard'))
    
    stations = Station.query.filter_by(is_active=True).all()
    # Convert stations to JSON-serializable format
    stations_data = [{
        'id': s.id,
        'name': s.name,
        'latitude': s.latitude,
        'longitude': s.longitude,
        'is_active': s.is_active
    } for s in stations]
    return render_template('user/new_shipment.html', stations=stations_data)

@user_bp.route('/track/<tracking_number>')
@login_required
def track_shipment(tracking_number):
    shipment = Shipment.query.filter_by(tracking_number=tracking_number).first_or_404()
    
    # Only owner or admin can track
    if shipment.user_id != current_user.id and not current_user.is_admin:
        flash('Bu kargoya erişim yetkiniz yok', 'danger')
        return redirect(url_for('user.dashboard'))
    
    route_info = None
    if shipment.route_id:
        route = Route.query.get(shipment.route_id)
        if route:
            route_info = route.to_dict()
    
    return render_template('user/track.html', shipment=shipment, route_info=route_info)

@user_bp.route('/my-shipments')
@login_required
def my_shipments():
    shipments = Shipment.query.filter_by(user_id=current_user.id).order_by(Shipment.created_at.desc()).all()
    return render_template('user/my_shipments.html', shipments=shipments)

@user_bp.route('/tracking')
@login_required
def tracking():
    """Kargo takip sayfasi"""
    return render_template('user/tracking.html')
