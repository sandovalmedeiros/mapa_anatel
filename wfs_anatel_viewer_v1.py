import folium
import requests
import json
import pandas as pd
from urllib.parse import urlparse
import ssl
import urllib3

# Desabilitar warnings SSL para conexões com certificados problemáticos
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class AnatelWFSViewer:
    """
    Visualizador de dados WFS da ANATEL para estações FM
    """
    
    def __init__(self):
        self.wfs_url = (
            "https://sistemas.anatel.gov.br/geoserver/ANATEL/wfs?"
            "service=WFS&version=1.0.0&request=GetFeature&"
            "typeName=ANATEL:vw_fm&outputFormat=application/json"
        )
        self.data = None
        self.df = None
        
    def fetch_wfs_data(self, max_features=None):
        """
        Busca dados do serviço WFS da ANATEL
        
        Args:
            max_features (int): Número máximo de features a retornar
        """
        print("🔍 Conectando ao WFS da ANATEL...")
        
        # URL com parâmetros opcionais
        url = self.wfs_url
        if max_features:
            url += f"&maxFeatures={max_features}"
        
        # Headers para simular um navegador real
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        try:
            # Fazer requisição com SSL verificação desabilitada se necessário
            print(f"📡 Fazendo requisição para: {url}")
            
            # Tentar primeiro com verificação SSL
            try:
                response = requests.get(url, headers=headers, timeout=30, verify=True)
            except (ssl.SSLError, requests.exceptions.SSLError):
                print("⚠️ Erro SSL, tentando sem verificação...")
                response = requests.get(url, headers=headers, timeout=30, verify=False)
            
            print(f"📊 Status da resposta: {response.status_code}")
            print(f"📝 Content-Type: {response.headers.get('content-type', 'N/A')}")
            
            if response.status_code == 200:
                # Verificar se é JSON válido
                try:
                    self.data = response.json()
                    
                    if 'features' in self.data:
                        num_features = len(self.data['features'])
                        print(f"✅ Dados carregados com sucesso!")
                        print(f"📈 Total de features encontradas: {num_features}")
                        
                        if num_features == 0:
                            print("⚠️ Nenhuma feature encontrada no resultado")
                            return False
                        
                        # Mostrar estrutura dos dados
                        self._analyze_data_structure()
                        return True
                    else:
                        print("❌ Resposta não contém 'features'")
                        print(f"Chaves disponíveis: {list(self.data.keys())}")
                        return False
                        
                except json.JSONDecodeError as e:
                    print(f"❌ Erro ao decodificar JSON: {e}")
                    print(f"Primeiros 500 caracteres da resposta: {response.text[:500]}")
                    return False
            else:
                print(f"❌ Erro HTTP: {response.status_code}")
                print(f"Resposta: {response.text[:500]}")
                return False
                
        except requests.exceptions.Timeout:
            print("❌ Timeout na conexão")
            return False
        except requests.exceptions.ConnectionError as e:
            print(f"❌ Erro de conexão: {e}")
            return False
        except Exception as e:
            print(f"❌ Erro inesperado: {e}")
            return False
    
    def _analyze_data_structure(self):
        """
        Analisa a estrutura dos dados retornados
        """
        if not self.data or 'features' not in self.data:
            return
        
        print("\n🔍 Analisando estrutura dos dados...")
        
        # Analisar primeira feature
        if self.data['features']:
            try:
                first_feature = self.data['features'][0]
                
                # Verificar se first_feature não é None
                if first_feature is None:
                    print("⚠️ Primeira feature é None, tentando próxima...")
                    # Procurar primeira feature válida
                    for i, feature in enumerate(self.data['features'][:5]):
                        if feature is not None:
                            first_feature = feature
                            print(f"✅ Usando feature {i} como exemplo")
                            break
                    
                    if first_feature is None:
                        print("❌ Todas as features testadas são None")
                        return
                
                # Analisar geometria
                geometry = first_feature.get('geometry') if first_feature else None
                if geometry:
                    print(f"📐 Tipo de geometria: {geometry.get('type', 'N/A')}")
                else:
                    print("📐 Tipo de geometria: Não encontrada")
                
                # Propriedades disponíveis
                properties = first_feature.get('properties') if first_feature else {}
                if properties:
                    print(f"📋 Propriedades disponíveis ({len(properties)}):")
                    for key, value in properties.items():
                        value_str = str(value)[:50] if value is not None else "None"
                        print(f"   • {key}: {type(value).__name__} = {value_str}")
                else:
                    print("📋 Nenhuma propriedade encontrada")
                    
            except Exception as e:
                print(f"❌ Erro ao analisar estrutura: {e}")
                print("🔍 Tentando análise alternativa...")
                
                # Análise mais segura
                try:
                    print(f"📊 Total de features: {len(self.data['features'])}")
                    
                    # Verificar quantas features são válidas
                    valid_features = [f for f in self.data['features'] if f is not None]
                    print(f"✅ Features válidas: {len(valid_features)}")
                    
                    if valid_features:
                        first_valid = valid_features[0]
                        print(f"📋 Chaves da primeira feature válida: {list(first_valid.keys()) if first_valid else 'Nenhuma'}")
                        
                except Exception as e2:
                    print(f"❌ Erro na análise alternativa: {e2}")
        
        # Converter para DataFrame para análise
        self._convert_to_dataframe()
    
    def _convert_to_dataframe(self):
        """
        Converte dados GeoJSON para DataFrame pandas
        """
        if not self.data or 'features' not in self.data:
            return
        
        # Extrair propriedades e coordenadas
        rows = []
        valid_features = 0
        invalid_features = 0
        
        for i, feature in enumerate(self.data['features']):
            try:
                if feature is None:
                    invalid_features += 1
                    continue
                
                properties = feature.get('properties', {})
                geometry = feature.get('geometry', {})
                
                if geometry and geometry.get('type') == 'Point' and 'coordinates' in geometry:
                    coords = geometry['coordinates']
                    if len(coords) >= 2:
                        row = properties.copy() if properties else {}
                        row['longitude'] = coords[0]
                        row['latitude'] = coords[1]
                        rows.append(row)
                        valid_features += 1
                    else:
                        invalid_features += 1
                else:
                    invalid_features += 1
                    
            except Exception as e:
                print(f"⚠️ Erro ao processar feature {i}: {e}")
                invalid_features += 1
                continue
        
        print(f"📊 Processamento concluído:")
        print(f"   • Features válidas: {valid_features}")
        print(f"   • Features inválidas: {invalid_features}")
        
        if rows:
            self.df = pd.DataFrame(rows)
            print(f"📊 DataFrame criado com {len(self.df)} registros")
            print(f"📏 Colunas: {list(self.df.columns)}")
            
            # Mostrar estatísticas básicas
            if not self.df.empty:
                print("\n📈 Estatísticas dos dados:")
                print(f"   • Coordenadas válidas: {self.df[['latitude', 'longitude']].notna().all(axis=1).sum()}")
                
                # Verificar colunas importantes
                important_cols = ['frequencia', 'localidade', 'uf', 'servico', 'erp']
                for col in important_cols:
                    if col in self.df.columns:
                        unique_count = self.df[col].nunique()
                        non_null_count = self.df[col].notna().sum()
                        print(f"   • {col}: {unique_count} valores únicos, {non_null_count} não-nulos")
                        
                # Mostrar algumas amostras de dados
                print("\n📋 Amostra dos dados (primeiras 3 linhas):")
                for i, row in self.df.head(3).iterrows():
                    print(f"   Linha {i+1}:")
                    for col in ['latitude', 'longitude'] + [c for c in important_cols if c in self.df.columns]:
                        value = row.get(col, 'N/A')
                        print(f"      {col}: {value}")
        else:
            print("❌ Nenhuma linha válida encontrada para o DataFrame")
    
    def create_map(self):
        """
        Cria mapa Folium com os dados do WFS
        """
        if not self.data or 'features' not in self.data:
            print("❌ Nenhum dado disponível para criar o mapa")
            return None
        
        print("\n🗺️ Criando mapa interativo...")
        
        # Calcular centro do mapa baseado nos dados
        if self.df is not None and not self.df.empty:
            center_lat = self.df['latitude'].mean()
            center_lon = self.df['longitude'].mean()
        else:
            # Centro do Brasil como fallback
            center_lat = -14.2350
            center_lon = -51.9253
        
        # Criar mapa base
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=4,
            tiles='OpenStreetMap'
        )
        
        # Adicionar tiles alternativos
        folium.TileLayer(
            'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
            attr='Esri',
            name='Satélite',
            overlay=False,
            control=True
        ).add_to(m)
        
        # Cores por tipo de serviço
        service_colors = {
            'FM': 'red',
            'RTR': 'blue', 
            'RADCOM': 'green',
            'COMUNITARIA': 'green',
            'RADIOVIAS': 'orange'
        }
        
        # Adicionar marcadores
        added_markers = 0
        skipped_markers = 0
        
        for i, feature in enumerate(self.data['features']):
            try:
                if feature is None:
                    skipped_markers += 1
                    continue
                    
                properties = feature.get('properties', {})
                geometry = feature.get('geometry', {})
                
                if geometry and geometry.get('type') == 'Point' and 'coordinates' in geometry:
                    coords = geometry['coordinates']
                    if len(coords) >= 2:
                        lat, lon = coords[1], coords[0]
                        
                        # Verificar se coordenadas são válidas
                        if -90 <= lat <= 90 and -180 <= lon <= 180:
                            
                            # Determinar cor do marcador
                            service = str(properties.get('servico', '') or '').upper()
                            color = service_colors.get(service, 'gray')
                            
                            # Criar popup com informações
                            popup_content = self._create_popup_content(properties)
                            
                            # Criar tooltip
                            nome = properties.get('nome_estacao') or properties.get('indicativo') or f'Estação {i+1}'
                            freq = properties.get('frequencia', 'N/A')
                            tooltip_text = f"{nome} - {freq} MHz"
                            
                            # Adicionar marcador
                            folium.CircleMarker(
                                location=[lat, lon],
                                radius=7,
                                popup=folium.Popup(popup_content, max_width=300),
                                tooltip=tooltip_text,
                                color='white',
                                weight=2,
                                fillColor=color,
                                fillOpacity=0.7
                            ).add_to(m)
                            
                            added_markers += 1
                        else:
                            skipped_markers += 1
                    else:
                        skipped_markers += 1
                else:
                    skipped_markers += 1
                    
            except Exception as e:
                print(f"⚠️ Erro ao processar feature {i}: {e}")
                skipped_markers += 1
                continue
        
        print(f"📍 Marcadores adicionados: {added_markers}")
        print(f"⚠️ Marcadores ignorados: {skipped_markers}")
        
        # Adicionar controle de camadas
        folium.LayerControl().add_to(m)
        
        # Adicionar legenda
        self._add_legend(m, service_colors)
        
        # Adicionar informações do dataset
        self._add_info_box(m, added_markers)
        
        print(f"✅ Mapa criado com {added_markers} marcadores")
        return m
    
    def _create_popup_content(self, properties):
        """
        Cria conteúdo HTML para o popup
        """
        # Identificar campos disponíveis
        content = "<div style='font-family: Arial, sans-serif; max-width: 250px;'>"
        content += "<h4 style='margin: 0 0 10px 0; color: #2c3e50;'>📡 Estação FM</h4>"
        
        # Campos importantes em ordem de prioridade
        important_fields = [
            ('nome_estacao', 'Nome'),
            ('indicativo', 'Indicativo'),
            ('frequencia', 'Frequência'),
            ('localidade', 'Localidade'),
            ('municipio', 'Município'),
            ('uf', 'UF'),
            ('servico', 'Serviço'),
            ('erp', 'Potência'),
            ('situacao', 'Situação'),
            ('entidade', 'Entidade')
        ]
        
        content += "<table style='width: 100%; font-size: 12px;'>"
        
        for field, label in important_fields:
            if field in properties and properties[field] is not None:
                value = str(properties[field])
                if value and value.lower() not in ['null', 'none', '']:
                    content += f"""
                    <tr>
                        <td style='font-weight: bold; padding: 2px 5px 2px 0; color: #34495e;'>{label}:</td>
                        <td style='padding: 2px 0; color: #7f8c8d;'>{value}</td>
                    </tr>
                    """
        
        content += "</table></div>"
        return content
    
    def _add_legend(self, map_obj, service_colors):
        """
        Adiciona legenda ao mapa
        """
        legend_html = """
        <div style="position: fixed; 
                    bottom: 50px; left: 50px; width: 150px; height: auto; 
                    background-color: white; border:2px solid grey; z-index:9999; 
                    font-size:12px; padding: 10px; border-radius: 5px;
                    box-shadow: 0 0 15px rgba(0,0,0,0.2);">
            <h4 style="margin-top:0; color: #2c3e50;">Legenda</h4>
        """
        
        service_names = {
            'FM': 'FM Comercial',
            'RTR': 'RTR Amazônia',
            'RADCOM': 'Rádio Comunitária',
            'RADIOVIAS': 'Radiovias'
        }
        
        for service, color in service_colors.items():
            name = service_names.get(service, service)
            legend_html += f'<p style="margin: 5px 0;"><span style="color: {color}; font-size: 16px;">●</span> {name}</p>'
        
        legend_html += "</div>"
        map_obj.get_root().html.add_child(folium.Element(legend_html))
    
    def _add_info_box(self, map_obj, marker_count):
        """
        Adiciona caixa de informações ao mapa
        """
        info_html = f"""
        <div style="position: fixed; 
                    top: 10px; left: 50px; width: 200px; height: auto; 
                    background-color: white; border:2px solid grey; z-index:9999; 
                    font-size:12px; padding: 10px; border-radius: 5px;
                    box-shadow: 0 0 15px rgba(0,0,0,0.2);">
            <h4 style="margin-top:0; color: #2c3e50;">📊 Dados ANATEL</h4>
            <p><strong>Estações:</strong> {marker_count}</p>
            <p><strong>Fonte:</strong> WFS ANATEL</p>
            <p><strong>Camada:</strong> vw_fm</p>
        </div>
        """
        map_obj.get_root().html.add_child(folium.Element(info_html))
    
    def save_map(self, filename="mapa_anatel_wfs.html"):
        """
        Salva o mapa em arquivo HTML
        """
        map_obj = self.create_map()
        if map_obj:
            map_obj.save(filename)
            print(f"💾 Mapa salvo como: {filename}")
            return filename
        return None
    
    def get_data_summary(self):
        """
        Retorna resumo dos dados carregados
        """
        if self.df is None or self.df.empty:
            return "Nenhum dado disponível"
        
        summary = {
            'total_registros': len(self.df),
            'colunas': list(self.df.columns),
            'coordenadas_validas': self.df[['latitude', 'longitude']].notna().all(axis=1).sum()
        }
        
        # Estatísticas por coluna importante
        for col in ['uf', 'servico', 'situacao']:
            if col in self.df.columns:
                summary[f'{col}_unicos'] = self.df[col].value_counts().to_dict()
        
        return summary

def main():
    """
    Função principal para executar o visualizador
    """
    print("🚀 VISUALIZADOR WFS ANATEL - ESTAÇÕES FM")
    print("=" * 50)
    
    # Criar instância do visualizador
    viewer = AnatelWFSViewer()
    
    # Buscar dados do WFS
    success = viewer.fetch_wfs_data()
    
    if success:
        # Mostrar resumo dos dados
        print("\n📋 RESUMO DOS DADOS:")
        summary = viewer.get_data_summary()
        for key, value in summary.items():
            print(f"   • {key}: {value}")
        
        # Criar e salvar mapa
        print("\n🗺️ CRIANDO MAPA...")
        filename = viewer.save_map()
        
        if filename:
            print(f"\n✅ SUCESSO!")
            print(f"🌐 Abra o arquivo '{filename}' no navegador para visualizar o mapa")
            return viewer
    else:
        print("\n❌ FALHA!")
        print("Não foi possível carregar os dados do WFS da ANATEL")
        return None

# Executar se for chamado diretamente
if __name__ == "__main__":
    viewer_instance = main()
