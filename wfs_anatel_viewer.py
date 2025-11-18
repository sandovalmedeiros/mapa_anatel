import folium
import requests
import json
import pandas as pd
import numpy as np
from folium import plugins
import urllib3
import warnings
from datetime import datetime

warnings.filterwarnings('ignore')
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class OptimizedAnatelViewer:
    """
    Visualizador otimizado e robusto para dados WFS da ANATEL
    Combina a robustez da versão simples com clustering avançado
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
        """Busca dados do WFS com robustez comprovada"""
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
        """Processa dados com segurança comprovada"""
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
            
            # Análise dos dados processados
            self._analyze_data()
            
            print(f"✅ {valid_count} estações processadas com sucesso")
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
    
    def _analyze_data(self):
        """Analisa distribuição dos dados para otimização"""
        print("\n📊 Análise dos dados:")
        
        # Estatísticas básicas
        total = len(self.df)
        states = self.df['uf'].nunique()
        services = self.df['servico'].nunique()
        
        print(f"   • Total de estações: {total}")
        print(f"   • Estados únicos: {states}")
        print(f"   • Tipos de serviço: {services}")
        
        # Distribuição por estado (top 5)
        print(f"\n🗺️ Top 5 estados:")
        for uf, count in self.df['uf'].value_counts().head(5).items():
            if uf:
                print(f"   • {uf}: {count} estações")
        
        # Distribuição por serviço
        print(f"\n📡 Distribuição por serviço:")
        for servico, count in self.df['servico'].value_counts().items():
            if servico:
                print(f"   • {servico}: {count} estações")
        
        # Análise de frequências
        valid_freq = self.df[self.df['frequencia'] > 0]
        if len(valid_freq) > 0:
            print(f"\n📻 Faixas de frequência:")
            comunitaria = len(valid_freq[(valid_freq['frequencia'] >= 87.8) & (valid_freq['frequencia'] <= 88.0)])
            fm_baixa = len(valid_freq[(valid_freq['frequencia'] > 88.0) & (valid_freq['frequencia'] <= 94.0)])
            fm_media = len(valid_freq[(valid_freq['frequencia'] > 94.0) & (valid_freq['frequencia'] <= 100.0)])
            fm_alta = len(valid_freq[(valid_freq['frequencia'] > 100.0) & (valid_freq['frequencia'] <= 108.0)])
            
            print(f"   • Comunitária (87.8-88.0): {comunitaria}")
            print(f"   • FM Baixa (88-94): {fm_baixa}")
            print(f"   • FM Média (94-100): {fm_media}")
            print(f"   • FM Alta (100-108): {fm_alta}")
    
    def create_optimized_map(self):
        """Cria mapa com clustering avançado mas robusto"""
        if self.df is None or self.df.empty:
            print("❌ Sem dados para mapear")
            return None
        
        print("\n🗺️ Criando mapa otimizado...")
        
        # Centro do mapa
        center_lat = self.df['latitude'].mean()
        center_lon = self.df['longitude'].mean()
        
        # Mapa base otimizado
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=4,
            prefer_canvas=True,  # Otimização de performance
            tiles=None
        )
        
        # Tiles otimizados
        self._add_tiles(m)
        
        # Múltiplas estratégias de clustering
        self._add_service_clustering(m)
        self._add_frequency_clustering(m)
        self._add_regional_clustering(m)
        self._add_power_clustering(m)
        
        # Visualizações adicionais
        self._add_heatmap(m)
        self._add_individual_markers(m)
        
        # Controles e informações
        self._add_controls(m)
        
        print(f"✅ Mapa otimizado criado com {len(self.df)} estações")
        return m
    
    def _add_tiles(self, map_obj):
        """Adiciona tiles otimizados"""
        
        # Tile padrão leve
        folium.TileLayer(
            'CartoDB positron',
            name='🗺️ Mapa Claro',
            overlay=False,
            control=True
        ).add_to(map_obj)
        
        # Tile escuro
        folium.TileLayer(
            'CartoDB dark_matter',
            name='🌙 Mapa Escuro',
            overlay=False,
            control=True
        ).add_to(map_obj)
        
        # Satélite
        folium.TileLayer(
            'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
            attr='Esri',
            name='🛰️ Satélite',
            overlay=False,
            control=True
        ).add_to(map_obj)
    
    def _add_service_clustering(self, map_obj):
        """Clustering por tipo de serviço"""
        
        service_group = folium.FeatureGroup(name='📡 Por Tipo de Serviço', show=True)
        
        colors = {
            'FM': '#e74c3c',
            'RTR': '#3498db',
            'RADCOM': '#2ecc71',
            'COMUNITARIA': '#2ecc71',
            'RADIOVIAS': '#f39c12'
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
                control=False,
                max_cluster_radius=60,
                disable_clustering_at_zoom=15,
                chunked_loading=True
            )
            
            for _, station in service_data.iterrows():
                try:
                    popup_html = self._create_popup(station, 'service')
                    tooltip_text = self._create_tooltip(station)
                    
                    folium.CircleMarker(
                        location=[float(station['latitude']), float(station['longitude'])],
                        radius=6,
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=tooltip_text,
                        color='white',
                        weight=2,
                        fillColor=colors.get(service, '#95a5a6'),
                        fillOpacity=0.7
                    ).add_to(cluster)
                    
                except Exception as e:
                    continue
            
            cluster.add_to(service_group)
        
        service_group.add_to(map_obj)
    
    def _add_frequency_clustering(self, map_obj):
        """Clustering por faixa de frequência"""
        
        freq_group = folium.FeatureGroup(name='📻 Por Faixa de Frequência', show=False)
        
        freq_configs = {
            'Comunitária (87.8-88.0)': {'range': (87.8, 88.0), 'color': '#2ecc71'},
            'FM Baixa (88-94)': {'range': (88.1, 94.0), 'color': '#e74c3c'},
            'FM Média (94-100)': {'range': (94.1, 100.0), 'color': '#3498db'},
            'FM Alta (100-108)': {'range': (100.1, 108.0), 'color': '#f39c12'},
            'Faixa Estendida (76-88)': {'range': (76.0, 87.9), 'color': '#9b59b6'}
        }
        
        for freq_name, config in freq_configs.items():
            min_freq, max_freq = config['range']
            freq_data = self.df[
                (self.df['frequencia'] >= min_freq) & 
                (self.df['frequencia'] <= max_freq)
            ]
            
            if len(freq_data) == 0:
                continue
            
            cluster = plugins.MarkerCluster(
                name=f'{freq_name} ({len(freq_data)})',
                overlay=True,
                control=False,
                max_cluster_radius=50
            )
            
            for _, station in freq_data.iterrows():
                try:
                    popup_html = self._create_popup(station, 'frequency')
                    
                    folium.CircleMarker(
                        location=[float(station['latitude']), float(station['longitude'])],
                        radius=5,
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"{station['frequencia']:.1f} MHz",
                        color='white',
                        weight=1,
                        fillColor=config['color'],
                        fillOpacity=0.8
                    ).add_to(cluster)
                    
                except Exception as e:
                    continue
            
            cluster.add_to(freq_group)
        
        freq_group.add_to(map_obj)
    
    def _add_regional_clustering(self, map_obj):
        """Clustering por região"""
        
        regional_group = folium.FeatureGroup(name='🌎 Por Região', show=False)
        
        regions = {
            'Norte': {'states': ['AM', 'PA', 'AC', 'RO', 'RR', 'AP', 'TO'], 'color': '#27ae60'},
            'Nordeste': {'states': ['BA', 'PE', 'CE', 'MA', 'PI', 'RN', 'PB', 'SE', 'AL'], 'color': '#3498db'},
            'Sudeste': {'states': ['SP', 'RJ', 'MG', 'ES'], 'color': '#e74c3c'},
            'Sul': {'states': ['RS', 'SC', 'PR'], 'color': '#2980b9'},
            'Centro-Oeste': {'states': ['GO', 'MT', 'MS', 'DF'], 'color': '#f39c12'}
        }
        
        for region_name, config in regions.items():
            region_data = self.df[self.df['uf'].isin(config['states'])]
            
            if len(region_data) == 0:
                continue
            
            cluster = plugins.MarkerCluster(
                name=f'{region_name} ({len(region_data)})',
                overlay=True,
                control=False,
                max_cluster_radius=80
            )
            
            for _, station in region_data.iterrows():
                try:
                    popup_html = self._create_popup(station, 'region')
                    
                    folium.CircleMarker(
                        location=[float(station['latitude']), float(station['longitude'])],
                        radius=4,
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"{station['uf']} - {station['localidade']}",
                        color='white',
                        weight=1,
                        fillColor=config['color'],
                        fillOpacity=0.6
                    ).add_to(cluster)
                    
                except Exception as e:
                    continue
            
            cluster.add_to(regional_group)
        
        regional_group.add_to(map_obj)
    
    def _add_power_clustering(self, map_obj):
        """Clustering por potência"""
        
        power_group = folium.FeatureGroup(name='⚡ Por Potência', show=False)
        
        power_configs = {
            'Baixa Potência (≤1 kW)': {'range': (0, 1), 'color': '#2ecc71'},
            'Potência Média (1-10 kW)': {'range': (1, 10), 'color': '#f39c12'},
            'Alta Potência (10-50 kW)': {'range': (10, 50), 'color': '#e67e22'},
            'Muito Alta (>50 kW)': {'range': (50, 1000), 'color': '#e74c3c'}
        }
        
        for power_name, config in power_configs.items():
            min_power, max_power = config['range']
            power_data = self.df[
                (self.df['erp'] > min_power) & 
                (self.df['erp'] <= max_power)
            ]
            
            if len(power_data) == 0:
                continue
            
            cluster = plugins.MarkerCluster(
                name=f'{power_name} ({len(power_data)})',
                overlay=True,
                control=False,
                max_cluster_radius=70
            )
            
            for _, station in power_data.iterrows():
                try:
                    popup_html = self._create_popup(station, 'power')
                    
                    folium.CircleMarker(
                        location=[float(station['latitude']), float(station['longitude'])],
                        radius=int(min(10, max(3, station['erp']/5))),  # Raio baseado na potência
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"{station['erp']:.1f} kW",
                        color='white',
                        weight=1,
                        fillColor=config['color'],
                        fillOpacity=0.7
                    ).add_to(cluster)
                    
                except Exception as e:
                    continue
            
            cluster.add_to(power_group)
        
        power_group.add_to(map_obj)
    
    def _add_heatmap(self, map_obj):
        """Adiciona heatmap de densidade"""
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
                    name='🔥 Densidade de Cobertura',
                    min_opacity=0.2,
                    radius=20,
                    blur=15,
                    gradient={
                        0.4: 'blue',
                        0.6: 'cyan',
                        0.7: 'lime',
                        0.8: 'yellow',
                        1.0: 'red'
                    },
                    overlay=True,
                    control=True,
                    show=False
                ).add_to(map_obj)
                
        except Exception as e:
            print(f"⚠️ Erro no heatmap: {e}")
    
    def _add_individual_markers(self, map_obj):
        """Adiciona marcadores individuais para estações principais"""
        try:
            # Top 50 estações por potência
            top_stations = self.df.nlargest(50, 'erp')
            
            individual_group = folium.FeatureGroup(
                name='📍 Top 50 Estações (Zoom Alto)',
                show=False
            )
            
            for _, station in top_stations.iterrows():
                try:
                    popup_html = self._create_detailed_popup(station)
                    
                    # Cor baseada na potência
                    if station['erp'] > 50:
                        icon_color = 'red'
                    elif station['erp'] > 25:
                        icon_color = 'orange'
                    else:
                        icon_color = 'green'
                    
                    folium.Marker(
                        location=[float(station['latitude']), float(station['longitude'])],
                        popup=folium.Popup(popup_html, max_width=350),
                        tooltip=self._create_tooltip(station),
                        icon=folium.Icon(
                            color=icon_color,
                            icon='radio',
                            prefix='fa'
                        )
                    ).add_to(individual_group)
                    
                except Exception as e:
                    continue
            
            individual_group.add_to(map_obj)
            
        except Exception as e:
            print(f"⚠️ Erro nos marcadores individuais: {e}")
    
    def _create_popup(self, station, popup_type='basic'):
        """Cria popup seguro baseado no tipo"""
        try:
            nome = station.get('nome_estacao', '') or station.get('indicativo', '') or 'Estação FM'
            freq = station.get('frequencia', 0)
            localidade = station.get('localidade', '')
            uf = station.get('uf', '')
            servico = station.get('servico', '')
            erp = station.get('erp', 0)
            
            # Garantir strings seguras
            nome = str(nome)[:50] if nome else 'Estação FM'
            freq_str = f"{freq:.1f}" if freq > 0 else "N/A"
            localidade = str(localidade) if localidade else 'N/A'
            uf = str(uf) if uf else 'N/A'
            servico = str(servico) if servico else 'FM'
            erp_str = f"{erp:.1f}" if erp > 0 else "N/A"
            
            # Popup específico por tipo
            if popup_type == 'frequency':
                highlight = f"<b>Frequência:</b> <span style='color: #e74c3c;'>{freq_str} MHz</span><br>"
            elif popup_type == 'power':
                highlight = f"<b>Potência:</b> <span style='color: #e74c3c;'>{erp_str} kW</span><br>"
            elif popup_type == 'region':
                highlight = f"<b>Região:</b> <span style='color: #e74c3c;'>{uf}</span><br>"
            else:
                highlight = f"<b>Serviço:</b> <span style='color: #e74c3c;'>{servico}</span><br>"
            
            return f"""
            <div style="font-family: Arial; width: 220px;">
                <h4 style="margin: 0 0 8px 0; color: #2c3e50;">
                    📻 {nome}
                </h4>
                <div style="font-size: 12px;">
                    {highlight}
                    <b>Frequência:</b> {freq_str} MHz<br>
                    <b>Local:</b> {localidade}, {uf}<br>
                    <b>Potência:</b> {erp_str} kW
                </div>
            </div>
            """
        except Exception as e:
            return f"<div>Estação FM<br>Erro: {str(e)[:50]}</div>"
    
    def _create_detailed_popup(self, station):
        """Cria popup detalhado para marcadores individuais"""
        try:
            nome = station.get('nome_estacao', '') or station.get('indicativo', '') or 'Estação FM'
            freq = station.get('frequencia', 0)
            indicativo = station.get('indicativo', '')
            localidade = station.get('localidade', '')
            uf = station.get('uf', '')
            servico = station.get('servico', '')
            erp = station.get('erp', 0)
            situacao = station.get('situacao', '')
            lat = float(station['latitude'])
            lon = float(station['longitude'])
            
            # Strings seguras
            nome = str(nome)[:40] if nome else 'Estação FM'
            freq_str = f"{freq:.1f}" if freq > 0 else "N/A"
            indicativo = str(indicativo) if indicativo else 'N/A'
            localidade = str(localidade) if localidade else 'N/A'
            uf = str(uf) if uf else 'N/A'
            servico = str(servico) if servico else 'FM'
            erp_str = f"{erp:.1f}" if erp > 0 else "N/A"
            situacao = str(situacao) if situacao else 'N/A'
            
            return f"""
            <div style="font-family: Arial; width: 280px;">
                <h4 style="margin: 0 0 10px 0; color: #2c3e50; 
                           border-bottom: 2px solid #3498db; padding-bottom: 5px;">
                    📻 {nome}
                </h4>
                <table style="width: 100%; font-size: 12px;">
                    <tr><td><b>Frequência:</b></td><td>{freq_str} MHz</td></tr>
                    <tr><td><b>Indicativo:</b></td><td>{indicativo}</td></tr>
                    <tr><td><b>Localidade:</b></td><td>{localidade}</td></tr>
                    <tr><td><b>UF:</b></td><td>{uf}</td></tr>
                    <tr><td><b>Serviço:</b></td><td>{servico}</td></tr>
                    <tr><td><b>Potência:</b></td><td>{erp_str} kW</td></tr>
                    <tr><td><b>Situação:</b></td><td>{situacao}</td></tr>
                    <tr><td><b>Coordenadas:</b></td><td>{lat:.4f}, {lon:.4f}</td></tr>
                </table>
            </div>
            """
        except Exception as e:
            return f"<div>Estação FM - Erro: {str(e)[:50]}</div>"
    
    def _create_tooltip(self, station):
        """Cria tooltip seguro"""
        try:
            nome = station.get('nome_estacao', '') or station.get('indicativo', '') or 'Estação'
            freq = station.get('frequencia', 0)
            
            nome = str(nome)[:25] if nome else 'Estação'
            freq_str = f"{freq:.1f}" if freq > 0 else "N/A"
            
            return f"{nome} - {freq_str} MHz"
        except:
            return "Estação FM"
    
    def _add_controls(self, map_obj):
        """Adiciona controles e informações"""
        
        # Controle de camadas
        folium.LayerControl(position='topright', collapsed=False).add_to(map_obj)
        
        # Tela cheia
        plugins.Fullscreen(
            position='topleft',
            title='Tela Cheia',
            title_cancel='Sair'
        ).add_to(map_obj)
        
        # Medição
        plugins.MeasureControl(
            position='bottomleft',
            primary_length_unit='kilometers'
        ).add_to(map_obj)
        
        # Minimapa
        minimap = plugins.MiniMap(
            tile_layer='CartoDB positron',
            position='bottomright',
            width=150,
            height=150,
            toggle_display=True
        )
        map_obj.add_child(minimap)
        
        # Informações do dataset
        self._add_info_panel(map_obj)
        
        # Legenda
        self._add_legend(map_obj)
    
    def _add_info_panel(self, map_obj):
        """Adiciona painel de informações"""
        try:
            total = len(self.df)
            states = self.df['uf'].nunique()
            
            # Calcular potência média segura
            valid_power = self.df[self.df['erp'] > 0]['erp']
            avg_power = valid_power.mean() if len(valid_power) > 0 else 0.0
            
            info_html = f"""
            <div style="position: fixed; top: 10px; left: 60px; width: 250px;
                        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                        color: white; border-radius: 10px; z-index: 9999;
                        font-size: 12px; padding: 15px;
                        box-shadow: 0 4px 15px rgba(0,0,0,0.3);">
                <h4 style="margin: 0 0 10px 0; text-align: center;">
                    📡 ANATEL - Estações FM
                </h4>
                <div style="text-align: center;">
                    <div style="font-size: 14px; font-weight: bold; margin: 8px 0 2px 0;">
                        {states}
                    </div>
                    <div style="font-size: 10px; opacity: 0.9;">ESTADOS COBERTOS</div>
                    
                    <div style="font-size: 12px; font-weight: bold; margin: 8px 0 2px 0;">
                        {avg_power:.1f} kW
                    </div>
                    <div style="font-size: 10px; opacity: 0.9;">POTÊNCIA MÉDIA</div>
                    
                    <div style="margin-top: 10px; font-size: 10px; opacity: 0.8;">
                        Atualizado: {datetime.now().strftime('%d/%m/%Y %H:%M')}
                    </div>
                </div>
            </div>
            """
            
            map_obj.get_root().html.add_child(folium.Element(info_html))
            
        except Exception as e:
            print(f"⚠️ Erro no painel de informações: {e}")
    
    def _add_legend(self, map_obj):
        """Adiciona legenda interativa"""
        try:
            legend_html = """
            <div style="position: fixed; bottom: 20px; left: 20px; width: 220px;
                        background: rgba(255, 255, 255, 0.95); border: 2px solid #3498db;
                        border-radius: 10px; z-index: 9999; font-size: 11px; padding: 15px;
                        box-shadow: 0 4px 15px rgba(0,0,0,0.2);">
                
                <h4 style="margin: 0 0 12px 0; color: #2c3e50; text-align: center;
                           border-bottom: 1px solid #bdc3c7; padding-bottom: 5px;">
                    🎨 Legendas das Camadas
                </h4>
                
                <div style="margin-bottom: 8px;">
                    <div style="font-weight: bold; color: #34495e; margin-bottom: 4px;">
                        📡 Por Tipo de Serviço:
                    </div>
                    <div style="margin-left: 8px;">
                        <div><span style="color: #e74c3c; font-size: 14px;">●</span> FM Comercial</div>
                        <div><span style="color: #3498db; font-size: 14px;">●</span> RTR Amazônia</div>
                        <div><span style="color: #2ecc71; font-size: 14px;">●</span> Rádio Comunitária</div>
                        <div><span style="color: #f39c12; font-size: 14px;">●</span> Radiovias</div>
                    </div>
                </div>
                
                <div style="margin-bottom: 8px;">
                    <div style="font-weight: bold; color: #34495e; margin-bottom: 4px;">
                        📻 Por Frequência:
                    </div>
                    <div style="margin-left: 8px;">
                        <div><span style="color: #2ecc71; font-size: 14px;">●</span> 87.8-88.0 MHz</div>
                        <div><span style="color: #e74c3c; font-size: 14px;">●</span> 88-94 MHz</div>
                        <div><span style="color: #3498db; font-size: 14px;">●</span> 94-100 MHz</div>
                        <div><span style="color: #f39c12; font-size: 14px;">●</span> 100-108 MHz</div>
                        <div><span style="color: #9b59b6; font-size: 14px;">●</span> Faixa Estendida</div>
                    </div>
                </div>
                
                <div style="margin-bottom: 8px;">
                    <div style="font-weight: bold; color: #34495e; margin-bottom: 4px;">
                        ⚡ Por Potência:
                    </div>
                    <div style="margin-left: 8px;">
                        <div><span style="color: #2ecc71; font-size: 14px;">●</span> Baixa (≤1 kW)</div>
                        <div><span style="color: #f39c12; font-size: 14px;">●</span> Média (1-10 kW)</div>
                        <div><span style="color: #e67e22; font-size: 14px;">●</span> Alta (10-50 kW)</div>
                        <div><span style="color: #e74c3c; font-size: 14px;">●</span> Muito Alta (>50 kW)</div>
                    </div>
                </div>
                
                <div style="font-size: 10px; color: #7f8c8d; text-align: center; margin-top: 10px;
                            border-top: 1px solid #ecf0f1; padding-top: 5px;">
                    💡 Use o controle de camadas para alternar visualizações
                </div>
            </div>
            """
            
            map_obj.get_root().html.add_child(folium.Element(legend_html))
            
        except Exception as e:
            print(f"⚠️ Erro na legenda: {e}")
    
    def save_map(self, filename="mapa_anatel_otimizado.html"):
        """Salva mapa otimizado"""
        try:
            map_obj = self.create_optimized_map()
            if map_obj:
                print(f"💾 Salvando mapa otimizado...")
                map_obj.save(filename)
                print(f"✅ Mapa salvo: {filename}")
                return filename
            else:
                print("❌ Falha ao criar mapa")
                return None
        except Exception as e:
            print(f"❌ Erro ao salvar: {e}")
            return None
    
    def get_statistics(self):
        """Retorna estatísticas do processamento"""
        if self.df is None:
            return None
        
        stats = {
            'total_stations': len(self.df),
            'unique_states': self.df['uf'].nunique(),
            'unique_services': self.df['servico'].nunique(),
            'frequency_distribution': {
                'comunitaria': len(self.df[(self.df['frequencia'] >= 87.8) & (self.df['frequencia'] <= 88.0)]),
                'fm_baixa': len(self.df[(self.df['frequencia'] > 88.0) & (self.df['frequencia'] <= 94.0)]),
                'fm_media': len(self.df[(self.df['frequencia'] > 94.0) & (self.df['frequencia'] <= 100.0)]),
                'fm_alta': len(self.df[(self.df['frequencia'] > 100.0) & (self.df['frequencia'] <= 108.0)])
            },
            'top_states': self.df['uf'].value_counts().head(5).to_dict(),
            'service_distribution': self.df['servico'].value_counts().to_dict(),
            'power_stats': {
                'mean': self.df[self.df['erp'] > 0]['erp'].mean(),
                'max': self.df['erp'].max(),
                'min': self.df[self.df['erp'] > 0]['erp'].min()
            }
        }
        
        return stats

def main():
    """Função principal otimizada"""
    print("🚀 VISUALIZADOR ANATEL - VERSÃO OTIMIZADA E ROBUSTA")
    print("=" * 60)
    print("🎯 Funcionalidades incluídas:")
    print("   ✅ Clustering por tipo de serviço")
    print("   ✅ Clustering por faixa de frequência")
    print("   ✅ Clustering por região geográfica")
    print("   ✅ Clustering por potência")
    print("   ✅ Heatmap de densidade de cobertura")
    print("   ✅ Marcadores individuais (top 50)")
    print("   ✅ Múltiplas camadas de tiles")
    print("   ✅ Controles avançados (tela cheia, medição, minimapa)")
    print("   ✅ Painel de informações em tempo real")
    print("   ✅ Legenda interativa detalhada")
    print("   ✅ Performance otimizada com canvas rendering")
    print("=" * 60)
    
    viewer = OptimizedAnatelViewer()
    
    # Buscar dados
    if viewer.fetch_data():
        print("\n📊 Dados processados com sucesso!")
        
        # Mostrar estatísticas
        stats = viewer.get_statistics()
        if stats:
            print(f"\n📈 ESTATÍSTICAS DETALHADAS:")
            print(f"   • Total de estações: {stats['total_stations']:,}")
            print(f"   • Estados únicos: {stats['unique_states']}")
            print(f"   • Tipos de serviço: {stats['unique_services']}")
            print(f"   • Potência média: {stats['power_stats']['mean']:.1f} kW")
            print(f"   • Potência máxima: {stats['power_stats']['max']:.1f} kW")
            
            print(f"\n🎯 DISTRIBUIÇÃO POR FAIXA DE FREQUÊNCIA:")
            freq_dist = stats['frequency_distribution']
            print(f"   • Comunitária (87.8-88.0): {freq_dist['comunitaria']}")
            print(f"   • FM Baixa (88-94): {freq_dist['fm_baixa']}")
            print(f"   • FM Média (94-100): {freq_dist['fm_media']}")
            print(f"   • FM Alta (100-108): {freq_dist['fm_alta']}")
        
        # Criar mapa
        filename = viewer.save_map()
        
        if filename:
            print(f"\n✅ SUCESSO! Mapa otimizado criado")
            print(f"📁 Arquivo: {filename}")
            print(f"🌐 Para visualizar: Abra o arquivo no seu navegador")
            
            print(f"\n🎮 COMO USAR O MAPA:")
            print(f"   🔄 Use o controle de camadas (canto superior direito)")
            print(f"   🎯 Alterne entre diferentes estratégias de clustering")
            print(f"   🔍 Clique nos marcadores para ver detalhes")
            print(f"   📏 Use a ferramenta de medição (canto inferior esquerdo)")
            print(f"   🖥️ Ative tela cheia (canto superior esquerdo)")
            print(f"   🗺️ Use o minimapa (canto inferior direito)")
            
            return viewer, filename
        else:
            print(f"\n❌ Falha ao criar mapa")
            return None, None
    else:
        print("\n❌ Falha ao carregar dados")
        return None, None

if __name__ == "__main__":
    viewer_instance, map_file = main()
    
    if viewer_instance and map_file:
        print(f"\n🎉 PROCESSO CONCLUÍDO!")
        print(f"📋 O mapa inclui:")
        print(f"   📡 {len(viewer_instance.df):,} estações FM processadas")
        print(f"   🗺️ {viewer_instance.df['uf'].nunique()} estados brasileiros")
        print(f"   🎛️ 5 estratégias diferentes de visualização")
        print(f"   🎨 Interface profissional e responsiva")
        
        # Instruções para Jupyter (se aplicável)
        try:
            from IPython.display import display
            print(f"\n📝 Para Jupyter Notebook:")
            print(f"   viewer = OptimizedAnatelViewer()")
            print(f"   viewer.fetch_data()")
            print(f"   display(viewer.create_optimized_map())")
        except ImportError:
            print(f"\n🔗 Para visualização:")
            print(f"   Abra '{map_file}' no navegador de sua preferência")
    else:
        print(f"\n💡 DICA: Verifique conectividade com:")
        print(f"   https://sistemas.anatel.gov.br/geoserver/ANATEL/wfs")
 