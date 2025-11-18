import folium
import requests
import json
import pandas as pd
import numpy as np
from folium import plugins
import urllib3
import warnings

warnings.filterwarnings('ignore')
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class AnatelViewer:
    def __init__(self):
        self.wfs_url = (
            "https://sistemas.anatel.gov.br/geoserver/ANATEL/wfs?"
            "service=WFS&version=1.0.0&request=GetFeature&"
            "typeName=ANATEL:vw_fm&outputFormat=application/json"
        )
        self.data = None
        self.df = None
        
    def fetch_data(self):
        print("Conectando ao WFS da ANATEL...")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json'
        }
        
        try:
            response = requests.get(self.wfs_url, headers=headers, timeout=45, verify=False)
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                self.data = response.json()
                
                if 'features' in self.data:
                    print(f"Features carregadas: {len(self.data['features'])}")
                    self.process_data()
                    return True
            
            print("Erro ao carregar dados")
            return False
                
        except Exception as e:
            print(f"Erro: {e}")
            return False
    
    def process_data(self):
        print("Processando dados...")
        
        processed = []
        
        for feature in self.data['features']:
            try:
                if not feature or 'geometry' not in feature:
                    continue
                
                geom = feature['geometry']
                props = feature.get('properties', {})
                
                if (geom and 
                    geom.get('type') == 'Point' and 
                    'coordinates' in geom and 
                    len(geom['coordinates']) >= 2):
                    
                    coords = geom['coordinates']
                    lat, lon = float(coords[1]), float(coords[0])
                    
                    if -90 <= lat <= 90 and -180 <= lon <= 180:
                        row = {
                            'latitude': lat,
                            'longitude': lon,
                            'frequencia': self.safe_float(props.get('frequencia', 0)),
                            'localidade': self.safe_string(props.get('localidade', '')),
                            'uf': self.safe_string(props.get('uf', '')),
                            'servico': self.safe_string(props.get('servico', 'FM')),
                            'erp': self.safe_float(props.get('erp', 0)),
                            'nome_estacao': self.safe_string(props.get('nome_estacao', '')),
                            'indicativo': self.safe_string(props.get('indicativo', '')),
                            'situacao': self.safe_string(props.get('situacao', 'Licenciada'))
                        }
                        processed.append(row)
                        
            except:
                continue
        
        if processed:
            self.df = pd.DataFrame(processed)
            print(f"Estacoes processadas: {len(self.df)}")
            return True
        else:
            print("Nenhuma estacao valida")
            return False
    
    def safe_float(self, value):
        try:
            if value is None or value == '':
                return 0.0
            if isinstance(value, (int, float)):
                return float(value)
            if isinstance(value, str):
                clean_str = str(value).strip().replace(',', '.')
                if clean_str in ['', 'nan', 'None', 'null']:
                    return 0.0
                return float(clean_str)
            return float(str(value).replace(',', '.'))
        except:
            return 0.0
    
    def safe_string(self, value):
        try:
            if value is None:
                return ''
            if isinstance(value, str):
                clean = str(value).strip()
                return clean if clean not in ['nan', 'None', 'null'] else ''
            return str(value)
        except:
            return ''
    
    def create_map(self):
        if self.df is None or self.df.empty:
            print("Sem dados para mapear")
            return None
        
        print("Criando mapa...")
        
        center_lat = self.df['latitude'].mean()
        center_lon = self.df['longitude'].mean()
        
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=4,
            prefer_canvas=True
        )
        
        # Adicionar tiles
        folium.TileLayer('CartoDB positron', name='Mapa Claro').add_to(m)
        folium.TileLayer('CartoDB dark_matter', name='Mapa Escuro').add_to(m)
        
        # Clustering por servico
        self.add_service_clusters(m)
        
        # Heatmap
        self.add_heatmap(m)
        
        # Controles
        folium.LayerControl().add_to(m)
        
        # Info
        self.add_info(m)
        
        print(f"Mapa criado com {len(self.df)} estacoes")
        return m
    
    def add_service_clusters(self, map_obj):
        colors = {
            'FM': 'red',
            'RTR': 'blue',
            'RADCOM': 'green',
            'COMUNITARIA': 'green',
            'RADIOVIAS': 'orange'
        }
        
        services = self.df['servico'].unique()
        
        for service in services:
            if not service:
                continue
                
            service_data = self.df[self.df['servico'] == service]
            
            if len(service_data) == 0:
                continue
            
            cluster = plugins.MarkerCluster(
                name=f'{service} ({len(service_data)})',
                overlay=True,
                control=False
            )
            
            for _, station in service_data.iterrows():
                try:
                    popup_text = self.create_popup(station)
                    tooltip_text = self.create_tooltip(station)
                    
                    folium.CircleMarker(
                        location=[float(station['latitude']), float(station['longitude'])],
                        radius=6,
                        popup=folium.Popup(popup_text, max_width=250),
                        tooltip=tooltip_text,
                        color='white',
                        weight=2,
                        fillColor=colors.get(service, 'gray'),
                        fillOpacity=0.7
                    ).add_to(cluster)
                    
                except:
                    continue
            
            cluster.add_to(map_obj)
    
    def create_popup(self, station):
        try:
            nome = station.get('nome_estacao', '') or station.get('indicativo', '') or 'Estacao FM'
            freq = station.get('frequencia', 0)
            localidade = station.get('localidade', '')
            uf = station.get('uf', '')
            servico = station.get('servico', '')
            erp = station.get('erp', 0)
            
            nome = str(nome)[:50] if nome else 'Estacao FM'
            freq_str = f"{freq:.1f}" if freq > 0 else "N/A"
            localidade = str(localidade) if localidade else 'N/A'
            uf = str(uf) if uf else 'N/A'
            servico = str(servico) if servico else 'FM'
            erp_str = f"{erp:.1f}" if erp > 0 else "N/A"
            
            return f"""
            <div style="font-family: Arial; width: 200px;">
                <h4 style="margin: 0 0 8px 0; color: #2c3e50;">
                    {nome}
                </h4>
                <div style="font-size: 12px;">
                    <b>Frequencia:</b> {freq_str} MHz<br>
                    <b>Local:</b> {localidade}, {uf}<br>
                    <b>Servico:</b> {servico}<br>
                    <b>Potencia:</b> {erp_str} kW
                </div>
            </div>
            """
        except:
            return "<div>Estacao FM</div>"
    
    def create_tooltip(self, station):
        try:
            nome = station.get('nome_estacao', '') or station.get('indicativo', '') or 'Estacao'
            freq = station.get('frequencia', 0)
            
            nome = str(nome)[:30]
            freq_str = f"{freq:.1f}" if freq > 0 else "N/A"
            
            return f"{nome} - {freq_str} MHz"
        except:
            return "Estacao FM"
    
    def add_heatmap(self, map_obj):
        try:
            heat_data = []
            
            for _, station in self.df.iterrows():
                try:
                    lat = float(station['latitude'])
                    lon = float(station['longitude'])
                    weight = max(1.0, float(station.get('erp', 1)))
                    
                    heat_data.append([lat, lon, weight])
                except:
                    continue
            
            if heat_data:
                plugins.HeatMap(
                    heat_data,
                    name='Densidade',
                    min_opacity=0.2,
                    radius=15,
                    blur=10,
                    overlay=True,
                    control=True,
                    show=False
                ).add_to(map_obj)
                
        except Exception as e:
            print(f"Erro no heatmap: {e}")
    
    def add_info(self, map_obj):
        try:
            total = len(self.df)
            states = self.df['uf'].nunique()
            
            info_html = f"""
            <div style="position: fixed; top: 10px; left: 50px; 
                        background: white; padding: 10px; border-radius: 5px;
                        box-shadow: 0 2px 10px rgba(0,0,0,0.3); z-index: 9999;">
                <h4 style="margin: 0;">ANATEL FM</h4>
                <p style="margin: 5px 0;">Estacoes: {total:,}</p>
                <p style="margin: 5px 0;">Estados: {states}</p>
            </div>
            """
            
            map_obj.get_root().html.add_child(folium.Element(info_html))
            
        except Exception as e:
            print(f"Erro nas informacoes: {e}")
    
    def save_map(self, filename="mapa_anatel.html"):
        try:
            map_obj = self.create_map()
            if map_obj:
                print(f"Salvando mapa...")
                map_obj.save(filename)
                print(f"Mapa salvo: {filename}")
                return filename
            else:
                print("Falha ao criar mapa")
                return None
        except Exception as e:
            print(f"Erro ao salvar: {e}")
            return None

def main():
    print("VISUALIZADOR ANATEL")
    print("=" * 30)
    
    viewer = AnatelViewer()
    
    if viewer.fetch_data():
        print("Dados carregados com sucesso!")
        print(f"Total: {len(viewer.df)} estacoes")
        print(f"Estados: {viewer.df['uf'].nunique()}")
        print(f"Servicos: {viewer.df['servico'].nunique()}")
        
        filename = viewer.save_map()
        
        if filename:
            print("SUCESSO!")
            print(f"Abra '{filename}' no navegador")
            return viewer
        else:
            print("Falha ao criar mapa")
            return None
    else:
        print("Falha ao carregar dados")
        return None

if __name__ == "__main__":
    viewer = main()
