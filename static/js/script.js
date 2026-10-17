/**
 * Logique Analytique et Graphiques IoT - ENET'Com Sfax
 */

let tempChartInstance = null;
let humidityChartInstance = null;
let barLineChartInstance = null;
let radarChartInstance = null;

// Thème commun réutilisable
const commonChartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
        legend: { labels: { color: '#94a3b8', font: { family: 'Plus Jakarta Sans', size: 11 } } }
    },
    scales: {
        y: {
            grid: { color: 'rgba(255, 255, 255, 0.05)', drawBorder: false },
            ticks: { color: '#94a3b8', font: { family: 'Plus Jakarta Sans' } }
        },
        x: {
            grid: { display: false },
            ticks: { color: '#94a3b8', font: { family: 'Plus Jakarta Sans' } }
        }
    }
};

function updateClock() {
    const now = new Date();
    const hours = String(now.getHours()).padStart(2, '0');
    const minutes = String(now.getMinutes()).padStart(2, '0');
    const seconds = String(now.getSeconds()).padStart(2, '0');
    
    const clockElement = document.getElementById('real-clock');
    if (clockElement) clockElement.textContent = `${hours}:${minutes}:${seconds}`;
    
    const options = { day: 'numeric', month: 'long', year: 'numeric' };
    const dateElement = document.getElementById('real-date');
    if (dateElement) dateElement.textContent = now.toLocaleDateString('fr-FR', options);
}

async function refreshAnalyticsCharts() {
    try {
        const response = await fetch('/api/analytics');
        if (!response.ok) throw new Error("Erreur de récupération API");
        const data = await response.json();

        // 1. Graphique Températures
        const tempCtx = document.getElementById('tempChart');
        if (tempCtx) {
            if (!tempChartInstance) {
                tempChartInstance = new Chart(tempCtx, {
                    type: 'line',
                    data: {
                        labels: data.labels,
                        datasets: [
                            { label: 'Extérieur (°C)', data: data.temp_ext_log, borderColor: '#60a5fa', backgroundColor: 'transparent', borderWidth: 3, pointRadius: 1, tension: 0.4 },
                            { label: 'Intérieur Labo (°C)', data: data.temp_int_log, borderColor: '#fb923c', backgroundColor: 'transparent', borderWidth: 3, pointRadius: 1, tension: 0.4 }
                        ]
                    },
                    options: commonChartOptions
                });
            } else {
                tempChartInstance.data.labels = data.labels;
                tempChartInstance.data.datasets[0].data = data.temp_ext_log;
                tempChartInstance.data.datasets[1].data = data.temp_int_log;
                tempChartInstance.data.update();
            }
        }

        // 2. Graphique Humidité
        const humCtx = document.getElementById('humidityChart');
        if (humCtx) {
            if (!humidityChartInstance) {
                humidityChartInstance = new Chart(humCtx, {
                    type: 'bar',
                    data: {
                        labels: data.labels,
                        datasets: [{ label: 'Humidité (%)', data: data.humidity_log, backgroundColor: 'rgba(147, 197, 253, 0.4)', borderColor: '#93c5fd', borderWidth: 1, borderRadius: 5, barPercentage: 0.4 }]
                    },
                    options: commonChartOptions
                });
            } else {
                humidityChartInstance.data.labels = data.labels;
                humidityChartInstance.data.datasets[0].data = data.humidity_log;
                humidityChartInstance.data.update();
            }
        }

        // 3. NOUVEAU : Graphique Mixte Ligne (Pression) + Barre (Vent)
        const barLineCtx = document.getElementById('barLineChart');
        if (barLineCtx) {
            if (!barLineChartInstance) {
                barLineChartInstance = new Chart(barLineCtx, {
                    data: {
                        labels: data.labels,
                        datasets: [
                            { type: 'line', label: 'Pression (hPa)', data: data.pressure_log, borderColor: '#f43f5e', borderWidth: 2, yAxisID: 'y' },
                            { type: 'bar', label: 'Vitesse Vent (m/s)', data: data.wind_log, backgroundColor: 'rgba(52, 211, 153, 0.4)', borderRadius: 4, barPercentage: 0.4, yAxisID: 'y1' }
                        ]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { labels: { color: '#94a3b8', font: { family: 'Plus Jakarta Sans' } } } },
                        scales: {
                            x: { grid: { display: false }, ticks: { color: '#94a3b8' } },
                            y: { position: 'left', grid: { color: 'rgba(255,255,255,0.03)' }, ticks: { color: '#f43f5e' } },
                            y1: { position: 'right', grid: { display: false }, ticks: { color: '#34d399' } }
                        }
                    }
                });
            } else {
                barLineChartInstance.data.labels = data.labels;
                barLineChartInstance.data.datasets[0].data = data.pressure_log;
                barLineChartInstance.data.datasets[1].data = data.wind_log;
                barLineChartInstance.data.update();
            }
        }

        // 4. NOUVEAU : Graphique Radar (AQI Composants)
        const radarCtx = document.getElementById('radarChart');
        if (radarCtx) {
            if (!radarChartInstance) {
                radarChartInstance = new Chart(radarCtx, {
                    type: 'radar',
                    data: {
                        labels: ['PM2.5', 'PM10', 'CO2', 'NO2', 'O3'],
                        datasets: [{ label: 'Concentration (ppm)', data: data.radar_aqi, backgroundColor: 'rgba(167, 139, 250, 0.2)', borderColor: '#a78bfa', borderWidth: 2, pointBackgroundColor: '#a78bfa' }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { labels: { color: '#94a3b8' } } },
                        scales: {
                            r: {
                                angleLines: { color: 'rgba(255,255,255,0.1)' },
                                grid: { color: 'rgba(255,255,255,0.08)' },
                                pointLabels: { color: '#94a3b8', font: { family: 'Plus Jakarta Sans', size: 10 } },
                                ticks: { display: false }
                            }
                        }
                    }
                });
            } else {
                radarChartInstance.data.datasets[0].data = data.radar_aqi;
                radarChartInstance.data.update();
            }
        }

    } catch (error) {
        console.error("Erreur de rafraîchissement asynchrone :", error);
    }
}

async function refreshForecastCharts() {
    try {
        const response = await fetch('/api/forecast');
        if (!response.ok) throw new Error("Erreur de récupération forecast");
        const data = await response.json();

        const container = document.getElementById('forecastContainer');
        if (!container) return;

        // Weather condition mapping based on temperature
        const getWeatherIcon = (temp, index) => {
            if (temp < 10) return '<i class="fa-solid fa-cloud"></i>';
            if (temp < 20) return '<i class="fa-solid fa-cloud-sun"></i>';
            if (temp > 25) return '<i class="fa-solid fa-sun"></i>';
            return '<i class="fa-solid fa-cloud"></i>';
        };

        let html = '';
        
        data.labels.forEach((day, index) => {
            const minTemp = Math.min(data.temp_ext[index], data.temp_int[index]);
            const maxTemp = Math.max(data.temp_ext[index], data.temp_int[index]);
            const rangePercent = ((data.temp_ext[index] - minTemp) / (maxTemp - minTemp)) * 100 || 50;
            
            // Get day name
            const date = new Date();
            date.setDate(date.getDate() + index + 1);
            const dayName = date.toLocaleDateString('en-US', { weekday: 'short' });
            
            html += `
                <div class="forecast-card">
                    <div class="forecast-day">${dayName}</div>
                    <div class="forecast-icon">${getWeatherIcon(data.temp_ext[index], index)}</div>
                    <div class="forecast-temps">
                        <div class="forecast-temp-range">
                            <div class="forecast-temp-min">${Math.round(minTemp)}°</div>
                            <div class="forecast-temp-bar">
                                <div class="forecast-temp-bar-fill" style="width: ${rangePercent}%"></div>
                            </div>
                            <div class="forecast-temp-max">${Math.round(maxTemp)}°</div>
                        </div>
                    </div>
                    <div class="forecast-detail">
                        <i class="fa-solid fa-droplet"></i>
                        <span>${Math.round(data.humidity[index])}% Humidity</span>
                    </div>
                </div>
            `;
        });

        container.innerHTML = html;

    } catch (error) {
        console.error("Erreur forecast :", error);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    updateClock();
    setInterval(updateClock, 1000);
    refreshAnalyticsCharts();
    refreshForecastCharts();
    // Interrogation asynchrone sans rechargement de page
    setInterval(refreshAnalyticsCharts, 10000);
    setInterval(refreshForecastCharts, 10000);
});

document.addEventListener('DOMContentLoaded', () => {
});