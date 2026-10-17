from flask import Flask, render_template, jsonify, request, redirect
import firebase_admin
from firebase_admin import credentials, db
import random
import threading
import time
from datetime import datetime
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")
import mysql.connector as mysql

# =========================================================
# INITIALISATION FLASK
# =========================================================
app = Flask(__name__)

# =========================================================
# CONFIGURATION MYSQL (XAMPP)
# =========================================================
db_config = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "3307")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "enetcom_db")
}

# =========================================================
# CONFIGURATION FIREBASE
# =========================================================
BASE_DIR = Path(__file__).resolve().parent

JSON_KEY = os.getenv("FIREBASE_CREDENTIALS", "firebase-key.json")
FIREBASE_DATABASE_URL = os.getenv("FIREBASE_DATABASE_URL", "")

CRED_PATH = BASE_DIR / JSON_KEY

firebase_available = False

try:

    if CRED_PATH.is_file() and FIREBASE_DATABASE_URL:

        cred = credentials.Certificate(str(CRED_PATH))

        firebase_admin.initialize_app(
            cred,
            {
                "databaseURL": FIREBASE_DATABASE_URL
            }
        )

        firebase_available = True

        print("Firebase connecté avec succès")

    else:

        print("Firebase disabled: configure FIREBASE_CREDENTIALS and FIREBASE_DATABASE_URL in .env")

except Exception as e:

    print(f"Erreur Firebase : {e}")

# =========================================================
# DONNÉES ACTUELLES
# =========================================================
current_state = {

    "temp_ext": 24,

    "temp_int": 30,

    "aqi": 45,

    "wind": 2.4,

    "pressure": 1011,

    "humidity": 33,

    "time_full": "",

    "sun_time": "07:21:39"
}

# =========================================================
# HISTORIQUE ANALYTICS
# =========================================================
analytics_history = {

    "labels": [
        "08h",
        "10h",
        "12h",
        "14h",
        "16h",
        "18h",
        "20h"
    ],

    "temp_ext_log": [
        22,
        23,
        25,
        24,
        26,
        25,
        24
    ],

    "temp_int_log": [
        28,
        29,
        31,
        30,
        31,
        30,
        29
    ],

    "humidity_log": [
        40,
        38,
        35,
        33,
        34,
        36,
        37
    ],

    "pressure_log": [
        1010,
        1011,
        1012,
        1011,
        1009,
        1010,
        1011
    ],

    "wind_log": [
        3.1,
        4.2,
        5.0,
        3.8,
        2.4,
        3.1,
        3.6
    ],

    "radar_aqi": [
        45,
        32,
        55,
        20,
        15
    ]
}

# =========================================================
# HARDWARE NODES
# =========================================================
hardware_nodes = [

    {
        "id": "NODE-01",
        "room": "Salle Serveur Principal",
        "battery": "100%",
        "status": "En ligne",
        "color": "#34d399"
    },

    {
        "id": "NODE-02",
        "room": "Zone de Monitoring Extérieure",
        "battery": "85%",
        "status": "En ligne",
        "color": "#34d399"
    },

    {
        "id": "NODE-03",
        "room": "Centre de Contrôle",
        "battery": "92%",
        "status": "En ligne",
        "color": "#34d399"
    },

    {
        "id": "NODE-04",
        "room": "Salle de Stockage Données",
        "battery": "12%",
        "status": "Batterie Faible",
        "color": "#fbbf24"
    },

    {
        "id": "NODE-05",
        "room": "Réseau Périphérique",
        "battery": "78%",
        "status": "En ligne",
        "color": "#34d399"
    },

    {
        "id": "NODE-06",
        "room": "Station d'Acquisition Capteurs",
        "battery": "Alimenté",
        "status": "En ligne",
        "color": "#34d399"
    }
]

# =========================================================
# LOGS SYSTEME
# =========================================================
system_logs = [

    {
        "time": "10:14:22",
        "type": "Alerte",
        "msg": "Seuil critique humidité (>35%)",
        "badge": "#ef4444"
    },

    {
        "time": "09:45:10",
        "type": "Info",
        "msg": "Synchronisation Firebase réussie",
        "badge": "#3b82f6"
    },

    {
        "time": "06:00",
        "type": "Cycle",
        "msg": "Réinitialisation des buffers horaires",
        "badge": "#10b981"
    }
]

# =========================================================
# MYSQL AUTO INSERT
# =========================================================
mysql_available = False

def insert_mysql_data():

    global mysql_available
    connection = None
    cursor = None

    try:

        connection = mysql.connect(**db_config)

        cursor = connection.cursor()

        query = """
        INSERT INTO sensor_data
        (
            temperature,
            humidity,
            timestamp
        )
        VALUES (%s,%s,%s)
        """

        values = (

            current_state["temp_ext"],

            current_state["humidity"],

            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

        cursor.execute(query, values)

        connection.commit()

        mysql_available = True

        print("✓ Données insérées dans MySQL")

    except mysql.Error as e:

        if mysql_available:
            print(f"✗ Erreur MySQL : {e}")
            mysql_available = False

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

# =========================================================
# SIMULATEUR IOT
# =========================================================
def data_simulator():
    global firebase_available
    error_count = 0
    iteration = 0

    while True:
        iteration += 1
        print(f"[LOOP {iteration}] Starting data simulator cycle...")

        now = datetime.now()

        current_state["time_full"] = now.strftime(
            "%d %B %Y - %H:%M:%S"
        )

        # ======================================
        # RANDOM VALUES
        # ======================================
        current_state["temp_ext"] = random.randint(22, 26)

        current_state["temp_int"] = random.randint(28, 32)

        current_state["humidity"] = random.randint(30, 45)

        current_state["pressure"] = random.randint(1008, 1015)

        current_state["wind"] = round(
            random.uniform(1.5, 5.5),
            1
        )

        current_state["aqi"] = random.randint(20, 80)

        # ======================================
        # FIREBASE UPDATE - WITH RETRY
        # ======================================
        firebase_updated = False
        if firebase_available:
            try:
                print(f"[LOOP {iteration}] Updating Firebase...")
                # Update all values in one batch
                capteurs_ref = db.reference("capteurs")
                capteurs_ref.update({
                    "exterieur": float(current_state["temp_ext"]),
                    "interieur": float(current_state["temp_int"]),
                    "humidite": float(current_state["humidity"]),
                    "pression": float(current_state["pressure"]),
                    "vent": float(current_state["wind"]),
                    "aqi": float(current_state["aqi"]),
                    "timestamp": datetime.now().isoformat()
                })
                print(f"✓ Firebase mis à jour - T.Ext: {current_state['temp_ext']}°C, AQI: {current_state['aqi']}")
                firebase_updated = True
                error_count = 0  # Reset error counter on success
            except Exception as e:
                error_count += 1
                print(f"✗ Erreur Firebase (Attempt {error_count}): {type(e).__name__}: {str(e)[:100]}")
                # Don't disable Firebase on error, just log it
                if error_count > 5:
                    firebase_available = False
                    print("⚠ Firebase disabled after 5 consecutive errors")
        else:
            print(f"[LOOP {iteration}] Firebase not available, skipping update")

        # ======================================
        # ANALYTICS HISTORY
        # ======================================
        analytics_history["temp_ext_log"].append(
            current_state["temp_ext"]
        )

        analytics_history["temp_ext_log"].pop(0)

        analytics_history["temp_int_log"].append(
            current_state["temp_int"]
        )

        analytics_history["temp_int_log"].pop(0)

        analytics_history["humidity_log"].append(
            current_state["humidity"]
        )

        analytics_history["humidity_log"].pop(0)

        analytics_history["pressure_log"].append(
            current_state["pressure"]
        )

        analytics_history["pressure_log"].pop(0)

        analytics_history["wind_log"].append(
            current_state["wind"]
        )

        analytics_history["wind_log"].pop(0)

        analytics_history["radar_aqi"] = [

            random.randint(30, 60),

            random.randint(20, 50),

            random.randint(40, 70),

            random.randint(10, 30),

            random.randint(5, 25)
        ]

        analytics_history["labels"].append(
            now.strftime("%H:%M")
        )

        analytics_history["labels"].pop(0)

        time.sleep(10)

# =========================================================
# THREAD BACKGROUND
# =========================================================
threading.Thread(
    target=data_simulator,
    daemon=True
).start()

# =========================================================
# HOME PAGE
# =========================================================
@app.route('/')
def index():

    return render_template(

        'index.html',

        nodes=hardware_nodes,

        logs=system_logs,

        **current_state
    )

# =========================================================
# HEALTH CHECK API
# =========================================================
@app.route('/api/health')
def health_check():
    return jsonify({
        "firebase": firebase_available,
        "mysql": mysql_available,
        "timestamp": datetime.now().isoformat()
    })

# =========================================================
# ANALYTICS API
# =========================================================
@app.route('/api/analytics')
def get_analytics():

    return jsonify(analytics_history)

# =========================================================
# CONTROL PAGE
# =========================================================
@app.route('/control')
def control():

    rows = []
    error = None
    
    if not mysql_available:
        error = "MySQL is not available. Make sure XAMPP is running with the database 'enetcom_db'."
        return render_template(
            'control.html',
            rows=rows,
            error=error
        )

    connection = None
    cursor = None

    try:

        connection = mysql.connect(**db_config)

        cursor = connection.cursor(dictionary=True)

        query = """
        SELECT *
        FROM sensor_data
        ORDER BY id DESC
        """

        cursor.execute(query)

        rows = cursor.fetchall()

    except mysql.Error as e:

        error = f"Database error: {str(e)}"

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return render_template(
        'control.html',
        rows=rows,
        error=error
    )

# =========================================================
# INSERT DATA MANUALLY
# =========================================================
@app.route('/insert', methods=['POST'])
def insert():

    connection = None
    cursor = None

    try:

        temperature = request.form.get('temperature')
        humidity = request.form.get('humidity')
        timestamp = request.form.get('timestamp')

        # Validate required fields
        if not temperature or not humidity or not timestamp:
            print(f"✗ Missing fields - Temperature: {temperature}, Humidity: {humidity}, Timestamp: {timestamp}")
            return redirect('/control')

        # Insert into MySQL
        connection = mysql.connect(**db_config)
        cursor = connection.cursor()

        query = """
        INSERT INTO sensor_data
        (
            temperature,
            humidity,
            timestamp
        )
        VALUES (%s,%s,%s)
        """

        values = (
            float(temperature),
            float(humidity),
            timestamp
        )

        cursor.execute(query, values)
        connection.commit()
        print(f"✓ Data inserted into MySQL - Temp: {temperature}°C, Humidity: {humidity}%, Time: {timestamp}")

        # Update Firebase if available
        if firebase_available:
            try:
                ref = db.reference('capteurs')
                ref.update({
                    'temperature_manual': float(temperature),
                    'humidity_manual': float(humidity),
                    'timestamp_manual': timestamp
                })
                print(f"✓ Data updated to Firebase - Manual entry")
            except Exception as e:
                print(f"⚠ Firebase update error: {e}")

    except mysql.Error as e:
        print(f"✗ MySQL Error: {e}")
    except ValueError as e:
        print(f"✗ Value Error (invalid temperature/humidity): {e}")
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect('/control')

# =========================================================
# LIVE API
# =========================================================
@app.route('/api/live')
def live_data():

    return jsonify(current_state)

# =========================================================
# DELETE API
# =========================================================
@app.route('/api/delete/<int:record_id>', methods=['DELETE'])
def delete_data(record_id):

    try:
        connection = mysql.connect(**db_config)
        cursor = connection.cursor()
        
        cursor.execute("DELETE FROM sensor_data WHERE id = %s", (record_id,))
        connection.commit()
        
        if cursor.rowcount > 0:
            cursor.close()
            connection.close()
            return jsonify({"success": True, "message": "Record deleted successfully"})
        else:
            cursor.close()
            connection.close()
            return jsonify({"success": False, "error": "Record not found"})
            
    except mysql.Error as e:
        return jsonify({"success": False, "error": f"MySQL Error: {str(e)}"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

# =========================================================
# EDIT API
# =========================================================
@app.route('/api/edit/<int:record_id>', methods=['POST'])
def edit_data(record_id):

    try:
        data = request.get_json()
        temperature = data.get('temperature')
        humidity = data.get('humidity')
        timestamp = data.get('timestamp')
        
        connection = mysql.connect(**db_config)
        cursor = connection.cursor()
        
        cursor.execute(
            "UPDATE sensor_data SET temperature = %s, humidity = %s, timestamp = %s WHERE id = %s",
            (temperature, humidity, timestamp, record_id)
        )
        connection.commit()
        
        if cursor.rowcount > 0:
            cursor.close()
            connection.close()
            return jsonify({"success": True, "message": "Record updated successfully"})
        else:
            cursor.close()
            connection.close()
            return jsonify({"success": False, "error": "Record not found"})
            
    except mysql.Error as e:
        return jsonify({"success": False, "error": f"MySQL Error: {str(e)}"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

# =========================================================
# FORECAST API (7-Day Prediction)
# =========================================================
@app.route('/api/forecast')
def get_forecast():
    
    def calculate_forecast(historical_data, days=7):
        """Calculate forecast using trend analysis"""
        if len(historical_data) < 2:
            return [historical_data[-1] if historical_data else 0] * days
        
        # Calculate average trend
        trend = (historical_data[-1] - historical_data[0]) / len(historical_data)
        
        # Generate forecast
        last_value = historical_data[-1]
        forecast = []
        for i in range(days):
            predicted_value = last_value + (trend * (i + 1))
            forecast.append(round(predicted_value, 1))
        
        return forecast
    
    # Get current historical data
    temp_ext_forecast = calculate_forecast(analytics_history.get('temp_ext_log', []))
    temp_int_forecast = calculate_forecast(analytics_history.get('temp_int_log', []))
    humidity_forecast = calculate_forecast(analytics_history.get('humidity_log', []))
    pressure_forecast = calculate_forecast(analytics_history.get('pressure_log', []))
    wind_forecast = calculate_forecast(analytics_history.get('wind_log', []))
    aqi_forecast = calculate_forecast(analytics_history.get('aqi_log', []))
    
    # Generate next 7 days labels
    from datetime import datetime, timedelta
    today = datetime.now()
    forecast_labels = [(today + timedelta(days=i+1)).strftime('%d/%m') for i in range(7)]
    
    return jsonify({
        'labels': forecast_labels,
        'temp_ext': temp_ext_forecast,
        'temp_int': temp_int_forecast,
        'humidity': humidity_forecast,
        'pressure': pressure_forecast,
        'wind': wind_forecast,
        'aqi': aqi_forecast
    })

# =========================================================
# MAIN
# =========================================================
if __name__ == '__main__':

    app.run(
        debug=os.getenv('FLASK_DEBUG', '0') == '1',
        host='127.0.0.1',
        port=5000
    )