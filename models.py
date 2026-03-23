from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # İlişkiler
    shipments = db.relationship('Shipment', backref='sender', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


class Station(db.Model):
    __tablename__ = 'stations'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # İlişkiler
    shipments = db.relationship('Shipment', backref='station', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'is_active': self.is_active
        }
    
    def __repr__(self):
        return f'<Station {self.name}>'


class Vehicle(db.Model):
    __tablename__ = 'vehicles'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    capacity = db.Column(db.Float, nullable=False)  # kg
    rental_cost = db.Column(db.Float, default=0)  # birim
    is_rented = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # İlişkiler
    routes = db.relationship('Route', backref='vehicle', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'capacity': self.capacity,
            'rental_cost': self.rental_cost,
            'is_rented': self.is_rented,
            'is_active': self.is_active
        }
    
    def __repr__(self):
        return f'<Vehicle {self.name}>'


class Shipment(db.Model):
    __tablename__ = 'shipments'
    
    id = db.Column(db.Integer, primary_key=True)
    tracking_number = db.Column(db.String(50), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=False)
    scenario_id = db.Column(db.Integer, db.ForeignKey('scenarios.id'), nullable=True)
    weight = db.Column(db.Float, nullable=False)  # kg
    status = db.Column(db.String(50), default='pending')  # pending, planned, in_transit, delivered
    planned_date = db.Column(db.DateTime, nullable=True)
    delivery_date = db.Column(db.DateTime, nullable=True)
    route_id = db.Column(db.Integer, db.ForeignKey('routes.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'tracking_number': self.tracking_number,
            'user_id': self.user_id,
            'station_id': self.station_id,
            'station_name': self.station.name if self.station else None,
            'scenario_id': self.scenario_id,
            'weight': self.weight,
            'status': self.status,
            'planned_date': self.planned_date.strftime('%Y-%m-%d %H:%M:%S') if self.planned_date else None,
            'delivery_date': self.delivery_date.strftime('%Y-%m-%d %H:%M:%S') if self.delivery_date else None,
            'route_id': self.route_id,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def __repr__(self):
        return f'<Shipment {self.tracking_number}>'


class Route(db.Model):
    __tablename__ = 'routes'
    
    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False)
    scenario_id = db.Column(db.Integer, db.ForeignKey('scenarios.id'), nullable=False)
    route_order = db.Column(db.JSON, nullable=False)  # [station_id1, station_id2, ...]
    total_distance = db.Column(db.Float, default=0)  # km
    total_cost = db.Column(db.Float, default=0)  # birim
    total_weight = db.Column(db.Float, default=0)  # kg
    path_coordinates = db.Column(db.JSON, nullable=True)  # [[lat, lon], [lat, lon], ...]
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # İlişkiler
    shipments = db.relationship('Shipment', backref='route', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'vehicle_name': self.vehicle.name if self.vehicle else None,
            'scenario_id': self.scenario_id,
            'route_order': self.route_order,
            'total_distance': self.total_distance,
            'total_cost': self.total_cost,
            'total_weight': self.total_weight,
            'path_coordinates': self.path_coordinates,
            'shipment_count': len(self.shipments),
            'created_at': self.created_at.isoformat()
        }
    
    def __repr__(self):
        return f'<Route {self.id} - Vehicle {self.vehicle_id}>'


class Scenario(db.Model):
    __tablename__ = 'scenarios'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    scenario_type = db.Column(db.String(50), nullable=False)  # unlimited_vehicles, limited_vehicles_max_cargo, limited_vehicles_max_count
    planned_date = db.Column(db.Date, nullable=False)
    total_vehicles_used = db.Column(db.Integer, default=0)
    total_distance = db.Column(db.Float, default=0)
    total_cost = db.Column(db.Float, default=0)
    total_shipments = db.Column(db.Integer, default=0)
    total_weight = db.Column(db.Float, default=0)
    vehicles_rented = db.Column(db.Integer, default=0)
    status = db.Column(db.String(50), default='active')  # active, completed, archived
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # İlişkiler
    routes = db.relationship('Route', backref='scenario', lazy=True)
    shipments = db.relationship('Shipment', backref='scenario', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'scenario_type': self.scenario_type,
            'planned_date': self.planned_date.isoformat(),
            'total_vehicles_used': self.total_vehicles_used,
            'total_distance': self.total_distance,
            'total_cost': self.total_cost,
            'total_shipments': self.total_shipments,
            'total_weight': self.total_weight,
            'vehicles_rented': self.vehicles_rented,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }
    
    def __repr__(self):
        return f'<Scenario {self.name}>'


class DistanceMatrix(db.Model):
    __tablename__ = 'distance_matrix'
    
    id = db.Column(db.Integer, primary_key=True)
    from_station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=False)
    to_station_id = db.Column(db.Integer, db.ForeignKey('stations.id'), nullable=False)
    distance = db.Column(db.Float, nullable=False)  # km
    path_coordinates = db.Column(db.JSON, nullable=True)  # [[lat, lon], [lat, lon], ...]
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Unique constraint
    __table_args__ = (db.UniqueConstraint('from_station_id', 'to_station_id', name='_from_to_uc'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'from_station_id': self.from_station_id,
            'to_station_id': self.to_station_id,
            'distance': self.distance,
            'path_coordinates': self.path_coordinates
        }
    
    def __repr__(self):
        return f'<DistanceMatrix {self.from_station_id} -> {self.to_station_id}>'
