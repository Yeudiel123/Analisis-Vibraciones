import pandas as pd
from flask import Flask, render_template, jsonify

# Inicializamos la aplicación Flask
app = Flask(__name__)

# --- Carga y Procesamiento de Datos Reales ---

def load_real_data():
    """
    Carga los datos desde los archivos CSV y los procesa
    para enviarlos al frontend.
    """
    
    # Nombres de las columnas que identificamos
    column_names = [
        "time[us]", "acc_x[mg]", "acc_y[mg]", "acc_z[mg]",
        "gyro_x[mdps]", "gyro_y[mdps]", "gyro_z[mdps]"
    ]
    
    # Lista de archivos y sus estados
    files_to_load = {
        "Reposo": "Reposo.csv",
        "Normal": "Normal.csv",
        "Falla": "Falla.csv"
    }
    
    DATOS_FINALES = {}
    
    for estado, filename in files_to_load.items():
        try:
            # 1. Cargar el CSV usando la configuración correcta (header=2, names=...)
            df = pd.read_csv(filename, header=2, names=column_names)

            # --- Optimización: Submuestreo (Downsampling) ---
            # Los archivos tienen ~22k puntos. Tomamos 1 de cada 20.
            # Esto reduce los puntos a ~1100, haciendo la gráfica mucho más rápida.
            df = df.iloc[::20].copy()

            # 2. Procesar el eje de Tiempo
            # Convierte de microsegundos a segundos
            df['tiempo_s'] = df['time[us]'] / 1_000_000.0
            
            # Para Reposo y Normal, queremos que el tiempo empiece en 0
            if estado in ["Reposo", "Normal"]:
                 df['tiempo_s'] = df['tiempo_s'] - df['tiempo_s'].iloc[0]

            # Redondeamos a 2 decimales para que se vea limpio en la gráfica
            tiempo_labels = df['tiempo_s'].round(2).tolist()

            # 3. Formatear los datos para Chart.js
            acelerometro_data = {
                'labels': tiempo_labels,
                'x': df['acc_x[mg]'].tolist(),
                'y': df['acc_y[mg]'].tolist(),
                'z': df['acc_z[mg]'].tolist(),
            }
            
            giroscopio_data = {
                'labels': tiempo_labels,
                'x': df['gyro_x[mdps]'].tolist(),
                'y': df['gyro_y[mdps]'].tolist(),
                'z': df['gyro_z[mdps]'].tolist(),
            }
            
            # 4. Guardar en el diccionario final
            DATOS_FINALES[estado] = {
                "acelerometro": acelerometro_data,
                "giroscopio": giroscopio_data
            }

        except FileNotFoundError:
            print(f"ADVERTENCIA: No se encontró el archivo {filename}. Ese estado no funcionará.")
            # Si falta un archivo, podemos crear datos vacíos para evitar que la app falle
            DATOS_FINALES[estado] = {
                "acelerometro": {'labels': [], 'x': [], 'y': [], 'z': []},
                "giroscopio": {'labels': [], 'x': [], 'y': [], 'z': []}
            }
        except Exception as e:
            print(f"Error procesando {filename}: {e}")
            DATOS_FINALES[estado] = {
                "acelerometro": {'labels': [], 'x': [], 'y': [], 'z': []},
                "giroscopio": {'labels': [], 'x': [], 'y': [], 'z': []}
            }

    return DATOS_FINALES

# Cargamos los datos reales al iniciar la app
print("Cargando y procesando archivos CSV...")
DATOS_GENERADOS = load_real_data()
print("¡Datos cargados! Iniciando servidor...")


# --- Rutas de la Aplicación ---

@app.route('/')
def index():
    """Sirve la página principal 'index.html'."""
    return render_template('index.html')


@app.route('/get_data/<estado>')
def get_data(estado):
    """
    Ruta de API para obtener los datos de un estado específico.
    """
    data = DATOS_GENERADOS.get(estado)
    
    if data:
        return jsonify(data) # Devuelve los datos en formato JSON
    else:
        return jsonify({"error": "Estado no encontrado"}), 404

# Esto permite ejecutar la app con `python app.py`
if __name__ == '__main__':
    app.run(debug=True)