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

class SimpleAnatelWFSViewer:
    """
    Visualizador simplificado e robusto para dados WFS da ANATEL
    """
    
    def __init__(self):
        self.wfs_url = (
            "https://sistemas.anatel.gov.br/geoserver/ANATEL/wfs?"
            "service=WFS&version=1.0.0&request=GetFeature&"
            "typeName=ANATEL:vw_fm&outputFormat=application/json"
        )
        self.data = None
        self.df = None
        
    def fetch_data(self, max_features=None):
        """Busca dados do WFS"""
        print("🔍 Conectando ao WFS da ANATEL...")
        
        url = self.wfs_url
        if max_features:
            url += f"&maxFeatures={max_features}"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json'
        }
        
        try:
            print(f"📡 Fazendo requisição...")
            response = requests.get(url, headers=headers, timeout=45, verify=False)
            
            print(f"📊 Status: {response.status_code}")
            
            if response.status_code == 200:
                self.data = response.json()
                
                if 'features' in self.data:
                    print(f"✅ {len(self.data['features'])} features carregadas")
                    self._process_data()
                    return True
                else:
                    print("❌ Resposta sem features")
                    return False
            else:
                print(f"❌ Erro HTTP: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Erro: {e}")
            return False
    
    def _process_data(self):
        """Processa dados de forma super segura"""
        print("🔧 Processando dados...")
        
        processed = []
        valid_count = 0
        
        for i, feature in enumerate(self.data['features']):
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
                        # Processar com máxima segurança
                        row = {
                            'latitude': lat,
                            'longitude': lon,
                            'frequencia': self._safe_float(props.get('frequencia', 0)),
                            'localidade': self._safe_string(props.get('localidade', '')),
                            'uf': self._safe_string(props.get('uf', '')),
                            'servico': self._safe_string(props.get('servico', 'FM')),
                            'erp': self._safe_float(props.get('erp', 0)),
                            'nome_estacao': self._safe_string(props.get('nome_estacao', '')),
                            'indicativo': self._safe_string(props.get('indicativo', '')),
                            'situacao': self._safe_string(props.get('situacao', 'Licenciada'))
                        }
                        
                        processed.append(row)
                        valid_count += 1
                        
            except Exception as e:
                continue
        
        if processed:
            self.df = pd.DataFrame(processed)
            print(f"✅ {valid_count} estações processadas")
            return True
        else:
            print("❌ Nenhuma estação válida")
            return False
    
    def _safe_float(self, value):
        """Conversão ultra segura para float"""
        try:
            if value is None or value == '' or pd.isna(value):
                return 0.0
            if isinstance(value, (int, float)):
                return float(value) if not pd.isna(value) else 0.0
            if isinstance(value, str):
                # Limpar string antes de converter
                clean_str = str(value).strip().replace(',', '.')
                if clean_str in ['', 'nan', 'None', 'null']:
                    return 0.0
                return float(clean_str)
            return float(str(value).replace(',', '.'))
        except:
            return 0.0
    
    def _safe_string(self, value):
        """Conversão ultra segura para string"""
        try:
            if value is None or pd.isna(value):
                return ''
            if isinstance(value, str):
                clean = str(value).strip()
                return clean if clean not in ['nan', 'None', 'null'] else ''
            return str(value)
        except:
            return ''
    
    def create_simple_map(self):
        """Cria mapa simples mas eficiente"""
        if self.df is None or self.df.empty:
            print("❌ Sem dados para mapear")
            return None
        
        print("🗺️ Criando mapa...")
        
        # Centro do mapa
        center_lat = self.df['latitude'].mean()
        center_lon = self.df['longitude'].mean()
        
        # Mapa base simples
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=4,
            prefer_canvas=True,
            tiles='OpenStreetMap'
        )
        
        # Adicionar tiles alternativos
        folium.TileLayer(
            'CartoDB positron',
            name='Mapa Claro',
            overlay=False,
            control=True
        ).add_to(m)
        
        folium.TileLayer(
            'CartoDB dark_matter',
            name='Mapa Escuro',
            overlay=False,
            control=True
        ).add_to(m)
        
        # Clustering simples mas eficiente
        self._add_simple_clusters(m)
        
        # Heatmap
        self._add_simple_heatmap(m)
        
        # Controles
        folium.LayerControl().add_to(m)
        
        # Informações
        self._add_simple_info(m)
        
        print(f"✅ Mapa criado com {len(self.df)} estações")
        return m
    
    def _add_simple_clusters(self, map_obj):
        """Adiciona clustering simples por serviço"""
        
        # Cores por serviço
        colors = {
            'FM': 'red',
            'RTR': 'blue',
            'RADCOM': 'green',
            'COMUNITARIA': 'green',
            'RADIOVIAS': 'orange'
        }
        
        # Agrupar por serviço
        services = self.df['servico'].unique()
        
        for service in services:
            if not service or service == '':
                continue
                
            service_data = self.df[self.df['servico'] == service]
            
            if len(service_data) == 0:
                continue
            
            # Cluster para este serviço
            cluster = plugins.MarkerCluster(
                name=f'{service} ({len(service_data)})',
                overlay=True,
                control=False
            )
            
            # Adicionar marcadores com popups seguros
            for _, station in service_data.iterrows():
                try:
                    lat = float(station['latitude'])
                    lon = float(station['longitude'])
                    
                    # Popup super simples
                    popup_text = self._create_safe_popup(station)
                    tooltip_text = self._create_safe_tooltip(station)
                    
                    folium.CircleMarker(
                        location=[lat, lon],
                        radius=6,
                        popup=folium.Popup(popup_text, max_width=250),
                        tooltip=tooltip_text,
                        color='white',
                        weight=2,
                        fillColor=colors.get(service, 'gray'),
                        fillOpacity=0.7
                    ).add_to(cluster)
                    
                except Exception as e:
                    print(f"⚠️ Erro ao adicionar marcador: {e}")
                    continue
            
            cluster.add_to(map_obj)
    
    def _create_safe_popup(self, station):
        """Cria popup com máxima segurança"""
        try:
            nome = station.get('nome_estacao', '') or station.get('indicativo', '') or 'Estação FM'
            freq = station.get('frequencia', 0)
            localidade = station.get('localidade', '')
            uf = station.get('uf', '')
            servico = station.get('servico', '')
            erp = station.get('erp', 0)
            
            # Garantir que todos são strings
            nome = str(nome) if nome else 'Estação FM'
            freq_str = f"{freq:.1f}" if freq > 0 else "N/A"
            localidade = str(localidade) if localidade else 'N/A'
            uf = str(uf) if uf else 'N/A'
            servico = str(servico) if servico else 'FM'
            erp_str = f"{erp:.1f}" if erp > 0 else "N/A"
            
            return f"""
            <div style="font-family: Arial; width: 200px;">
                <h4 style="margin: 0 0 8px 0; color: #2c3e50;">
                    📻 {nome}
                </h4>
                <div style="font-size: 12px;">
                    <b>Frequência:</b> {freq_str} MHz<br>
                    <b>Local:</b> {localidade}, {uf}<br>
                    <b>Serviço:</b> {servico}<br>
                    <b>Potência:</b> {erp_str} kW
                </div>
            </div>
            """
        except Exception as e:
            return f"<div>Estação FM<br>Erro: {str(e)}</div>"
    
    def _create_safe_tooltip(self, station):
        """Cria tooltip com máxima segurança"""
        try:
            nome = station.get('nome_estacao', '') or station.get('indicativo', '') or 'Estação'
            freq = station.get('frequencia', 0)
            
            nome = str(nome)[:30]  # Limitar tamanho
            freq_str = f"{freq:.1f}" if freq > 0 else "N/A"
            
            return f"{nome} - {freq_str} MHz"
        except:
            return "Estação FM"
    
    def _add_simple_heatmap(self, map_obj):
        """Adiciona heatmap simples"""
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
            print(f"⚠️ Erro no heatmap: {e}")
    
    def _add_simple_info(self, map_obj):
        """Adiciona informações básicas"""
        try:
            total = len(self.df)
            states = self.df['uf'].nunique()
            
            info_html = f"""
            <div style="position: fixed; top: 10px; left: 50px; 
                        background: white; padding: 10px; border-radius: 5px;
                        box-shadow: 0 2px 10px rgba(0,0,0,0.3); z-index: 9999;">
                <h4 style="margin: 0;">📡 ANATEL FM</h4>
                <p style="margin: 5px 0;">Estações: {total:,}</p>
                <p style="margin: 5px 0;">Estados: {states}</p>
            </div>
            """
            
            map_obj.get_root().html.add_child(folium.Element(info_html))
            
        except Exception as e:
            print(f"⚠️ Erro nas informações: {e}")
    
    def save_map(self, filename="mapa_anatel_simples.html"):
        """Salva mapa com tratamento de erro"""
        try:
            map_obj = self.create_simple_map()
            if map_obj:
                print(f"💾 Salvando mapa...")
                map_obj.save(filename)
                print(f"✅ Mapa salvo: {filename}")
                return filename
            else:
                print("❌ Falha ao criar mapa")
                return None
        except Exception as e:
            print(f"❌ Erro ao salvar: {e}")
            return None

def main():
    """Função principal simplificada"""
    print("🚀 VISUALIZADOR ANATEL - VERSÃO SIMPLIFICADA")
    print("=" * 50)
    
    viewer = SimpleAnatelWFSViewer()
    
    # Buscar dados
    if viewer.fetch_data():
        print("\n📊 Dados carregados com sucesso!")
        print(f"   • Total: {len(viewer.df)} estações")
        print(f"   • Estados: {viewer.df['uf'].nunique()}")
        print(f"   • Serviços: {viewer.df['servico'].nunique()}")
        
        # Criar mapa
        filename = viewer.save_map()
        
        if filename:
            print(f"\n✅ SUCESSO!")
            print(f"🌐 Abra '{filename}' no navegador")
            return viewer
        else:
            print(f"\n❌ Falha ao criar mapa")
            return None
    else:
        print("\n❌ Falha ao carregar dados")
        return None

if __name__ == "__main__":
    viewer = main()
