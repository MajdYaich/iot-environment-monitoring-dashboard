-- Optional local database for the project's record-management routes.
CREATE DATABASE IF NOT EXISTS enetcom_db;
USE enetcom_db;

CREATE TABLE IF NOT EXISTS sensor_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    temperature DOUBLE NOT NULL,
    humidity DOUBLE NOT NULL,
    timestamp DATETIME NOT NULL
);
