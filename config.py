import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    # Geliştirme için SQLite, üretim için PostgreSQL
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///kargo_db.sqlite'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Kargo araçları konfigürasyonu
    DEFAULT_VEHICLES = [
        {'id': 1, 'capacity': 500, 'rental_cost': 0, 'name': 'Araç 1'},
        {'id': 2, 'capacity': 750, 'rental_cost': 0, 'name': 'Araç 2'},
        {'id': 3, 'capacity': 1000, 'rental_cost': 0, 'name': 'Araç 3'}
    ]
    
    # Kiralama parametreleri
    RENTAL_VEHICLE_CAPACITY = 500  # kg
    RENTAL_COST = 200  # birim
    COST_PER_KM = 1  # birim/km
    
    # Kocaeli İlçe Koordinatları (latitude, longitude)
    DISTRICTS = {
        'Başiskele': {'lat': 40.712175, 'lon': 29.928826},
        'Çayırova': {'lat': 40.8269, 'lon': 29.3717},
        'Darıca': {'lat': 40.7728, 'lon': 29.3903},
        'Derince': {'lat': 40.7650, 'lon': 29.8503},
        'Dilovası': {'lat': 40.7814, 'lon': 29.5336},
        'Gebze': {'lat': 40.8027, 'lon': 29.4308},
        'Gölcük': {'lat': 40.7172, 'lon': 29.8189},
        'Kandıra': {'lat': 41.0678, 'lon': 30.1547},
        'Karamürsel': {'lat': 40.6928, 'lon': 29.6144},
        'Kartepe': {'lat': 40.7553, 'lon': 30.0317},
        'Körfez': {'lat': 40.7731, 'lon': 29.7503},
        'İzmit': {'lat': 40.7654, 'lon': 29.9407}
    }
    
    # Kocaeli Üniversitesi koordinatları
    UNIVERSITY = {'name': 'Kocaeli Üniversitesi', 'lat': 40.8244, 'lon': 29.9189}
