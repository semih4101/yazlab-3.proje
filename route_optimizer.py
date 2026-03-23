import numpy as np
from geopy.distance import geodesic
from models import Station, DistanceMatrix, db
from config import Config
import heapq
import requests

class RouteOptimizer:
    """
    Kargo rota optimizasyon sınıfı
    VRP (Vehicle Routing Problem) çözümü için algoritmalar içerir
    """
    
    def __init__(self):
        self.cost_per_km = Config.COST_PER_KM
        self.rental_cost = Config.RENTAL_COST
        self.rental_capacity = Config.RENTAL_VEHICLE_CAPACITY
        self.university_coords = (Config.UNIVERSITY['lat'], Config.UNIVERSITY['lon'])
    
    def calculate_distance(self, coord1, coord2):
        """İki nokta arası mesafe hesapla (Haversine formülü)"""
        return geodesic(coord1, coord2).kilometers
    
    def get_or_calculate_distance(self, station1_id, station2_id):
        """İki istasyon arası mesafeyi veritabanından al veya hesapla"""
        # Check if distance already exists
        distance_record = DistanceMatrix.query.filter_by(
            from_station_id=station1_id,
            to_station_id=station2_id
        ).first()
        
        if distance_record:
            return distance_record.distance, distance_record.path_coordinates
        
        # Calculate new distance using OSRM
        station1 = Station.query.get(station1_id)
        station2 = Station.query.get(station2_id)
        
        coord1 = (station1.latitude, station1.longitude)
        coord2 = (station2.latitude, station2.longitude)
        
        # Try to get real route from OSRM
        distance, path_coords = self.get_route_from_osrm(coord1, coord2)
        
        # If OSRM fails, fallback to straight line
        if distance is None:
            distance = self.calculate_distance(coord1, coord2)
            path_coords = self.generate_path(coord1, coord2)
        
        # Save to database
        distance_record = DistanceMatrix(
            from_station_id=station1_id,
            to_station_id=station2_id,
            distance=distance,
            path_coordinates=path_coords
        )
        db.session.add(distance_record)
        
        # Also save reverse direction
        distance_record_reverse = DistanceMatrix(
            from_station_id=station2_id,
            to_station_id=station1_id,
            distance=distance,
            path_coordinates=list(reversed(path_coords))
        )
        db.session.add(distance_record_reverse)
        
        db.session.commit()
        
        return distance, path_coords
    
    def get_route_from_osrm(self, coord1, coord2):
        """OSRM API kullanarak gerçek yol rotası al"""
        try:
            # OSRM demo server (lon,lat formatında!)
            url = f"http://router.project-osrm.org/route/v1/driving/{coord1[1]},{coord1[0]};{coord2[1]},{coord2[0]}"
            params = {
                'overview': 'full',
                'geometries': 'geojson'
            }
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                
                if data['code'] == 'Ok' and 'routes' in data:
                    route = data['routes'][0]
                    
                    # Mesafe (metre -> km)
                    distance = route['distance'] / 1000
                    
                    # Koordinatlar (GeoJSON formatında lon,lat -> lat,lon'a çevir)
                    coordinates = route['geometry']['coordinates']
                    path_coords = [[coord[1], coord[0]] for coord in coordinates]
                    
                    return distance, path_coords
            
            return None, None
            
        except Exception as e:
            print(f"OSRM error: {e}")
            return None, None
    
    def generate_path(self, coord1, coord2, num_points=20):
        """İki nokta arasında yol koordinatları oluştur"""
        lats = np.linspace(coord1[0], coord2[0], num_points)
        lons = np.linspace(coord1[1], coord2[1], num_points)
        
        path = [[float(lat), float(lon)] for lat, lon in zip(lats, lons)]
        return path
    
    def dijkstra_shortest_path(self, start_station_id, end_station_id, all_station_ids):
        """Dijkstra algoritması ile en kısa yol bul"""
        distances = {sid: float('inf') for sid in all_station_ids}
        distances[start_station_id] = 0
        previous = {sid: None for sid in all_station_ids}
        
        pq = [(0, start_station_id)]
        visited = set()
        
        while pq:
            current_dist, current_id = heapq.heappop(pq)
            
            if current_id in visited:
                continue
            
            visited.add(current_id)
            
            if current_id == end_station_id:
                break
            
            for neighbor_id in all_station_ids:
                if neighbor_id != current_id and neighbor_id not in visited:
                    distance, _ = self.get_or_calculate_distance(current_id, neighbor_id)
                    new_dist = current_dist + distance
                    
                    if new_dist < distances[neighbor_id]:
                        distances[neighbor_id] = new_dist
                        previous[neighbor_id] = current_id
                        heapq.heappush(pq, (new_dist, neighbor_id))
        
        # Reconstruct path
        path = []
        current = end_station_id
        while current is not None:
            path.append(current)
            current = previous[current]
        path.reverse()
        
        return path, distances[end_station_id]
    
    def nearest_neighbor_route(self, station_ids, start_station_id):
        """En yakın komşu algoritması ile rota oluştur"""
        unvisited = set(station_ids)
        route = [start_station_id]
        
        # Only remove start_station if it's in the unvisited set
        if start_station_id in unvisited:
            unvisited.remove(start_station_id)
        
        current = start_station_id
        total_distance = 0
        
        while unvisited:
            nearest = min(unvisited, key=lambda x: self.get_or_calculate_distance(current, x)[0])
            distance, _ = self.get_or_calculate_distance(current, nearest)
            total_distance += distance
            route.append(nearest)
            current = nearest
            unvisited.remove(nearest)
        
        # Return to university (if we visited any stations)
        if len(route) > 1:
            distance_to_uni, _ = self.get_or_calculate_distance(current, start_station_id)
            total_distance += distance_to_uni
            route.append(start_station_id)
        
        return route, total_distance
    
    def optimize_unlimited_vehicles(self, shipment_data, vehicles):
        """
        Sınırsız araç senaryosu
        Minimum maliyetle kaç araç gerekir?
        """
        # Sort vehicles by capacity (largest first)
        sorted_vehicles = sorted(vehicles, key=lambda v: v['capacity'], reverse=True)
        
        # Group shipments by station
        station_shipments = {}
        for station_id, data in shipment_data.items():
            station_shipments[station_id] = {
                'weight': data['total_weight'],
                'count': data['count'],
                'shipments': data['shipments']
            }
        
        routes = []
        vehicle_index = 0
        remaining_stations = set(station_shipments.keys())
        
        university_station = Station.query.filter_by(name=Config.UNIVERSITY['name']).first()
        
        while remaining_stations:
            # Select vehicle
            if vehicle_index < len(sorted_vehicles):
                vehicle = sorted_vehicles[vehicle_index]
                vehicle_index += 1
            else:
                # Rent new vehicle
                vehicle = {
                    'id': len(routes) + len(sorted_vehicles) + 1,
                    'capacity': self.rental_capacity,
                    'rental_cost': self.rental_cost,
                    'is_rented': True
                }
            
            # Load stations into this vehicle
            route_stations = []
            route_weight = 0
            
            for station_id in list(remaining_stations):
                if route_weight + station_shipments[station_id]['weight'] <= vehicle['capacity']:
                    route_stations.append(station_id)
                    route_weight += station_shipments[station_id]['weight']
                    remaining_stations.remove(station_id)
            
            if not route_stations:
                # Can't fit any more, need to split largest station
                largest_station = max(remaining_stations, 
                                    key=lambda x: station_shipments[x]['weight'])
                route_stations.append(largest_station)
                remaining_stations.remove(largest_station)
                route_weight = min(vehicle['capacity'], station_shipments[largest_station]['weight'])
            
            # Calculate optimal route
            route_order, total_distance = self.nearest_neighbor_route(
                route_stations, university_station.id
            )
            
            # Calculate path coordinates
            path_coordinates = []
            for i in range(len(route_order) - 1):
                _, segment_path = self.get_or_calculate_distance(route_order[i], route_order[i+1])
                path_coordinates.extend(segment_path)
            
            # Calculate cost
            travel_cost = total_distance * self.cost_per_km
            rental_cost = vehicle.get('rental_cost', 0) if vehicle.get('is_rented', False) else 0
            total_cost = travel_cost + rental_cost
            
            # Collect shipments for this route
            route_shipments = []
            for station_id in route_stations:
                if station_id in station_shipments:
                    route_shipments.extend(station_shipments[station_id]['shipments'])
            
            routes.append({
                'vehicle': vehicle,
                'route_order': route_order,
                'stations': route_stations,
                'shipments': route_shipments,
                'total_distance': total_distance,
                'total_weight': route_weight,
                'total_cost': total_cost,
                'path_coordinates': path_coordinates
            })
        
        return routes
    
    def optimize_limited_vehicles_max_weight(self, shipment_data, vehicles):
        """
        Belirli sayıda araç - Maksimum ağırlık
        En fazla toplam ağırlık taşınsın
        """
        # Sort shipments by weight (heaviest first)
        all_shipments = []
        for station_id, data in shipment_data.items():
            for shipment in data['shipments']:
                all_shipments.append({
                    'shipment': shipment,
                    'station_id': station_id,
                    'weight': shipment.weight
                })
        
        all_shipments.sort(key=lambda x: x['weight'], reverse=True)
        
        # Initialize vehicles
        vehicle_loads = []
        for vehicle in vehicles:
            vehicle_loads.append({
                'vehicle': vehicle,
                'stations': set(),
                'shipments': [],
                'current_weight': 0,
                'capacity': vehicle['capacity']
            })
        
        # Greedy assignment
        accepted_shipments = []
        for shipment_data in all_shipments:
            # Find vehicle with most remaining capacity that can fit this shipment
            suitable_vehicles = [v for v in vehicle_loads 
                               if v['current_weight'] + shipment_data['weight'] <= v['capacity']]
            
            if suitable_vehicles:
                # Choose vehicle with least remaining capacity (best fit)
                best_vehicle = min(suitable_vehicles, 
                                 key=lambda v: v['capacity'] - v['current_weight'])
                
                best_vehicle['shipments'].append(shipment_data['shipment'])
                best_vehicle['stations'].add(shipment_data['station_id'])
                best_vehicle['current_weight'] += shipment_data['weight']
                accepted_shipments.append(shipment_data['shipment'])
        
        # Create routes
        routes = []
        university_station = Station.query.filter_by(name=Config.UNIVERSITY['name']).first()
        
        for vehicle_load in vehicle_loads:
            if vehicle_load['stations']:
                route_order, total_distance = self.nearest_neighbor_route(
                    list(vehicle_load['stations']), university_station.id
                )
                
                # Calculate path coordinates
                path_coordinates = []
                for i in range(len(route_order) - 1):
                    _, segment_path = self.get_or_calculate_distance(route_order[i], route_order[i+1])
                    path_coordinates.extend(segment_path)
                
                travel_cost = total_distance * self.cost_per_km
                
                routes.append({
                    'vehicle': vehicle_load['vehicle'],
                    'route_order': route_order,
                    'stations': list(vehicle_load['stations']),
                    'shipments': vehicle_load['shipments'],
                    'total_distance': total_distance,
                    'total_weight': vehicle_load['current_weight'],
                    'total_cost': travel_cost,
                    'path_coordinates': path_coordinates
                })
        
        return routes, accepted_shipments
    
    def optimize_limited_vehicles_max_count(self, shipment_data, vehicles):
        """
        Belirli sayıda araç - Maksimum kargo sayısı
        En fazla kargo sayısı taşınsın (gerekirse araç kirala)
        """
        # Sort shipments by weight (lightest first to fit more)
        all_shipments = []
        for station_id, data in shipment_data.items():
            for shipment in data['shipments']:
                all_shipments.append({
                    'shipment': shipment,
                    'station_id': station_id,
                    'weight': shipment.weight
                })
        
        all_shipments.sort(key=lambda x: x['weight'])
        
        # Initialize vehicles
        vehicle_loads = []
        for vehicle in vehicles:
            vehicle_loads.append({
                'vehicle': vehicle,
                'stations': set(),
                'shipments': [],
                'current_weight': 0,
                'capacity': vehicle['capacity']
            })
        
        # First pass: Greedy assignment to existing vehicles
        accepted_shipments = []
        unassigned_shipments = []
        
        for shipment_data in all_shipments:
            # Find vehicle with most remaining capacity that can fit this shipment
            suitable_vehicles = [v for v in vehicle_loads 
                               if v['current_weight'] + shipment_data['weight'] <= v['capacity']]
            
            if suitable_vehicles:
                # Choose vehicle with most remaining capacity (to fit more items)
                best_vehicle = max(suitable_vehicles, 
                                 key=lambda v: v['capacity'] - v['current_weight'])
                
                best_vehicle['shipments'].append(shipment_data['shipment'])
                best_vehicle['stations'].add(shipment_data['station_id'])
                best_vehicle['current_weight'] += shipment_data['weight']
                accepted_shipments.append(shipment_data['shipment'])
            else:
                # No suitable vehicle found - save for later
                unassigned_shipments.append(shipment_data)
        
        # Second pass: Pack unassigned shipments into rental vehicles (bin packing)
        rental_vehicles = []
        
        if unassigned_shipments:
            # Sort by weight descending for better bin packing
            unassigned_shipments.sort(key=lambda x: x['weight'], reverse=True)
            
            rental_vehicle_count = 0
            for shipment_data in unassigned_shipments:
                # Try to fit into existing rental vehicle
                placed = False
                
                for rental_vehicle in rental_vehicles:
                    if rental_vehicle['current_weight'] + shipment_data['weight'] <= rental_vehicle['capacity']:
                        rental_vehicle['shipments'].append(shipment_data['shipment'])
                        rental_vehicle['stations'].add(shipment_data['station_id'])
                        rental_vehicle['current_weight'] += shipment_data['weight']
                        accepted_shipments.append(shipment_data['shipment'])
                        placed = True
                        break
                
                # If not placed, create new rental vehicle
                if not placed:
                    rental_vehicle_count += 1
                    new_rental = {
                        'vehicle': {
                            'id': len(vehicles) + rental_vehicle_count,
                            'capacity': self.rental_capacity,
                            'rental_cost': self.rental_cost,
                            'is_rented': True
                        },
                        'stations': {shipment_data['station_id']},
                        'shipments': [shipment_data['shipment']],
                        'current_weight': shipment_data['weight'],
                        'capacity': self.rental_capacity
                    }
                    
                    rental_vehicles.append(new_rental)
                    accepted_shipments.append(shipment_data['shipment'])
            
            vehicle_loads.extend(rental_vehicles)
        
        # Create routes
        routes = []
        university_station = Station.query.filter_by(name=Config.UNIVERSITY['name']).first()
        
        for vehicle_load in vehicle_loads:
            if vehicle_load['stations']:
                route_order, total_distance = self.nearest_neighbor_route(
                    list(vehicle_load['stations']), university_station.id
                )
                
                # Calculate path coordinates
                path_coordinates = []
                for i in range(len(route_order) - 1):
                    _, segment_path = self.get_or_calculate_distance(route_order[i], route_order[i+1])
                    path_coordinates.extend(segment_path)
                
                travel_cost = total_distance * self.cost_per_km
                
                routes.append({
                    'vehicle': vehicle_load['vehicle'],
                    'route_order': route_order,
                    'stations': list(vehicle_load['stations']),
                    'shipments': vehicle_load['shipments'],
                    'total_distance': total_distance,
                    'total_weight': vehicle_load['current_weight'],
                    'total_cost': travel_cost,
                    'path_coordinates': path_coordinates
                })
        
        return routes, accepted_shipments
