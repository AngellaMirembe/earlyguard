-- ============================================================================
-- EarlyGuard MySQL / WAMP 8.x Complete Schema + Seed Data
-- Generated for phpMyAdmin / WAMP Server (MySQL 8.0 / 8.4 / MariaDB 10.6+)
-- Import directly in phpMyAdmin -> Import -> Choose this file -> Go
-- ============================================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE DATABASE IF NOT EXISTS `earlyguard`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE `earlyguard`;

DROP TABLE IF EXISTS `ai_models`;
CREATE TABLE ai_models (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	hazard_type VARCHAR(40) NOT NULL, 
	version VARCHAR(40) NOT NULL, 
	engine_type VARCHAR(40) NOT NULL, 
	framework VARCHAR(60) NOT NULL, 
	training_status VARCHAR(32) NOT NULL, 
	deployment_status VARCHAR(32) NOT NULL, 
	evaluation_metrics JSON NOT NULL, 
	provenance_notes TEXT NOT NULL, 
	is_scientifically_validated BOOL NOT NULL, 
	deployed_at DATETIME NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_ai_models_name ON ai_models (name);

DROP TABLE IF EXISTS `alert_templates`;
CREATE TABLE alert_templates (
	id VARCHAR(36) NOT NULL, 
	code VARCHAR(64) NOT NULL, 
	hazard_type VARCHAR(40) NOT NULL, 
	severity VARCHAR(20) NOT NULL, 
	titles_i18n JSON NOT NULL, 
	messages_i18n JSON NOT NULL, 
	instructions_i18n JSON NOT NULL, 
	is_human_approved BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE UNIQUE INDEX ix_alert_templates_code ON alert_templates (code);

DROP TABLE IF EXISTS `districts`;
CREATE TABLE districts (
	id VARCHAR(36) NOT NULL, 
	code VARCHAR(24) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	region VARCHAR(120) NOT NULL, 
	country_code VARCHAR(8) NOT NULL, 
	timezone_name VARCHAR(64) NOT NULL, 
	currency_code VARCHAR(8) NOT NULL, 
	center_lat FLOAT NOT NULL, 
	center_lng FLOAT NOT NULL, 
	population_estimate INTEGER, 
	risk_thresholds JSON NOT NULL, 
	is_active BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_districts_country_code ON districts (country_code);
CREATE UNIQUE INDEX ix_districts_code ON districts (code);

DROP TABLE IF EXISTS `permissions`;
CREATE TABLE permissions (
	id VARCHAR(36) NOT NULL, 
	code VARCHAR(80) NOT NULL, 
	description TEXT, 
	PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE UNIQUE INDEX ix_permissions_code ON permissions (code);

DROP TABLE IF EXISTS `roles`;
CREATE TABLE roles (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(50) NOT NULL, 
	display_name VARCHAR(100) NOT NULL, 
	description TEXT, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE UNIQUE INDEX ix_roles_name ON roles (name);

DROP TABLE IF EXISTS `sector_plugins`;
CREATE TABLE sector_plugins (
	id VARCHAR(36) NOT NULL, 
	slug VARCHAR(50) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	version VARCHAR(24) NOT NULL, 
	description TEXT NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	sensor_schema JSON NOT NULL, 
	model_adapter VARCHAR(120) NOT NULL, 
	alert_rules JSON NOT NULL, 
	is_demo_proof BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE UNIQUE INDEX ix_sector_plugins_slug ON sector_plugins (slug);

DROP TABLE IF EXISTS `evacuation_centres`;
CREATE TABLE evacuation_centres (
	id VARCHAR(36) NOT NULL, 
	district_id VARCHAR(36), 
	name VARCHAR(160) NOT NULL, 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	capacity INTEGER, 
	current_occupancy INTEGER NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	amenities JSON NOT NULL, 
	address VARCHAR(255), 
	is_simulated BOOL NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_evacuation_centres_lat ON evacuation_centres (lat);
CREATE INDEX ix_evacuation_centres_lng ON evacuation_centres (lng);
CREATE INDEX ix_evacuation_centres_district_id ON evacuation_centres (district_id);

DROP TABLE IF EXISTS `gateways`;
CREATE TABLE gateways (
	id VARCHAR(36) NOT NULL, 
	code VARCHAR(64) NOT NULL, 
	name VARCHAR(140) NOT NULL, 
	hardware_model VARCHAR(100) NOT NULL, 
	district_id VARCHAR(36), 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	connectivity_mode VARCHAR(32) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	siren_connected BOOL NOT NULL, 
	local_inference_active BOOL NOT NULL, 
	firmware_version VARCHAR(32) NOT NULL, 
	huawei_iotda_device_id VARCHAR(120), 
	is_simulated BOOL NOT NULL, 
	last_heartbeat_at DATETIME, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE UNIQUE INDEX ix_gateways_code ON gateways (code);

DROP TABLE IF EXISTS `hazard_events`;
CREATE TABLE hazard_events (
	id VARCHAR(36) NOT NULL, 
	hazard_type VARCHAR(40) NOT NULL, 
	district_id VARCHAR(36), 
	title VARCHAR(200) NOT NULL, 
	severity VARCHAR(20) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	radius_km FLOAT NOT NULL, 
	affected_population_estimate INTEGER, 
	is_simulated BOOL NOT NULL, 
	started_at DATETIME NOT NULL, 
	resolved_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_hazard_events_hazard_type ON hazard_events (hazard_type);
CREATE INDEX ix_hazard_events_district_id ON hazard_events (district_id);

DROP TABLE IF EXISTS `organizations`;
CREATE TABLE organizations (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(150) NOT NULL, 
	org_type VARCHAR(50) NOT NULL, 
	country_code VARCHAR(8) NOT NULL, 
	district_id VARCHAR(36), 
	contact_email VARCHAR(150), 
	contact_phone VARCHAR(40), 
	is_verified BOOL NOT NULL, 
	is_simulated BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `road_black_spots`;
CREATE TABLE road_black_spots (
	id VARCHAR(36) NOT NULL, 
	district_id VARCHAR(36), 
	name VARCHAR(160) NOT NULL, 
	corridor VARCHAR(160) NOT NULL, 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	risk_level VARCHAR(20) NOT NULL, 
	hazard_factors JSON NOT NULL, 
	road_status VARCHAR(32) NOT NULL, 
	recent_incidents_count INTEGER NOT NULL, 
	is_simulated BOOL NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_road_black_spots_lng ON road_black_spots (lng);
CREATE INDEX ix_road_black_spots_lat ON road_black_spots (lat);
CREATE INDEX ix_road_black_spots_district_id ON road_black_spots (district_id);

DROP TABLE IF EXISTS `role_permissions`;
CREATE TABLE role_permissions (
	id VARCHAR(36) NOT NULL, 
	role_id VARCHAR(36) NOT NULL, 
	permission_id VARCHAR(36) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_role_permission UNIQUE (role_id, permission_id), 
	FOREIGN KEY(role_id) REFERENCES roles (id) ON DELETE CASCADE, 
	FOREIGN KEY(permission_id) REFERENCES permissions (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_role_permissions_role_id ON role_permissions (role_id);
CREATE INDEX ix_role_permissions_permission_id ON role_permissions (permission_id);

DROP TABLE IF EXISTS `sub_counties`;
CREATE TABLE sub_counties (
	id VARCHAR(36) NOT NULL, 
	district_id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	center_lat FLOAT NOT NULL, 
	center_lng FLOAT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_sub_counties_district_id ON sub_counties (district_id);

DROP TABLE IF EXISTS `communities`;
CREATE TABLE communities (
	id VARCHAR(36) NOT NULL, 
	sub_county_id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	estimated_households INTEGER, 
	primary_language VARCHAR(10) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(sub_county_id) REFERENCES sub_counties (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_communities_sub_county_id ON communities (sub_county_id);

DROP TABLE IF EXISTS `healthcare_facilities`;
CREATE TABLE healthcare_facilities (
	id VARCHAR(36) NOT NULL, 
	district_id VARCHAR(36), 
	organization_id VARCHAR(36), 
	name VARCHAR(160) NOT NULL, 
	facility_type VARCHAR(40) NOT NULL, 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	address VARCHAR(255), 
	contact_phone VARCHAR(40), 
	contact_verified BOOL NOT NULL, 
	availability_status VARCHAR(32) NOT NULL, 
	emergency_beds_available INTEGER, 
	ambulance_available BOOL, 
	notes TEXT, 
	is_simulated BOOL NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL, 
	FOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_healthcare_facilities_lng ON healthcare_facilities (lng);
CREATE INDEX ix_healthcare_facilities_district_id ON healthcare_facilities (district_id);
CREATE INDEX ix_healthcare_facilities_lat ON healthcare_facilities (lat);

DROP TABLE IF EXISTS `sensor_stations`;
CREATE TABLE sensor_stations (
	id VARCHAR(36) NOT NULL, 
	code VARCHAR(64) NOT NULL, 
	name VARCHAR(150) NOT NULL, 
	station_type VARCHAR(32) NOT NULL, 
	sector VARCHAR(40) NOT NULL, 
	district_id VARCHAR(36), 
	gateway_id VARCHAR(36), 
	river_or_slope_name VARCHAR(140), 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	elevation_m FLOAT, 
	status VARCHAR(32) NOT NULL, 
	thresholds JSON NOT NULL, 
	is_simulated BOOL NOT NULL, 
	last_reading_at DATETIME, 
	created_at DATETIME NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL, 
	FOREIGN KEY(gateway_id) REFERENCES gateways (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_sensor_stations_district_id ON sensor_stations (district_id);
CREATE INDEX ix_sensor_stations_lng ON sensor_stations (lng);
CREATE UNIQUE INDEX ix_sensor_stations_code ON sensor_stations (code);
CREATE INDEX ix_sensor_stations_lat ON sensor_stations (lat);
CREATE INDEX ix_sensor_stations_station_type ON sensor_stations (station_type);

DROP TABLE IF EXISTS `users`;
CREATE TABLE users (
	id VARCHAR(36) NOT NULL, 
	username VARCHAR(120), 
	email VARCHAR(255) NOT NULL, 
	phone_number VARCHAR(32) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role_id VARCHAR(36) NOT NULL, 
	organization_id VARCHAR(36), 
	is_active BOOL NOT NULL, 
	is_phone_verified BOOL NOT NULL, 
	is_seeded_account BOOL NOT NULL, 
	last_login_at DATETIME, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	deleted_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(role_id) REFERENCES roles (id), 
	FOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_users_role_id ON users (role_id);
CREATE UNIQUE INDEX ix_users_phone_number ON users (phone_number);
CREATE UNIQUE INDEX ix_users_username ON users (username);
CREATE UNIQUE INDEX ix_users_email ON users (email);

DROP TABLE IF EXISTS `audit_logs`;
CREATE TABLE audit_logs (
	id VARCHAR(36) NOT NULL, 
	actor_user_id VARCHAR(36), 
	actor_role VARCHAR(50), 
	action VARCHAR(100) NOT NULL, 
	entity_type VARCHAR(60) NOT NULL, 
	entity_id VARCHAR(64), 
	ip_address VARCHAR(64), 
	details JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(actor_user_id) REFERENCES users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_audit_logs_created_action ON audit_logs (created_at, action);
CREATE INDEX ix_audit_logs_actor_user_id ON audit_logs (actor_user_id);
CREATE INDEX ix_audit_logs_action ON audit_logs (action);

DROP TABLE IF EXISTS `device_registrations`;
CREATE TABLE device_registrations (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	platform VARCHAR(20) NOT NULL, 
	push_token VARCHAR(512) NOT NULL, 
	device_model VARCHAR(120), 
	app_version VARCHAR(32), 
	is_active BOOL NOT NULL, 
	last_seen_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_device_registrations_user_id ON device_registrations (user_id);

DROP TABLE IF EXISTS `emergency_alerts`;
CREATE TABLE emergency_alerts (
	id VARCHAR(36) NOT NULL, 
	hazard_event_id VARCHAR(36), 
	district_id VARCHAR(36), 
	issued_by_user_id VARCHAR(36), 
	issuing_authority VARCHAR(160) NOT NULL, 
	category VARCHAR(40) NOT NULL, 
	risk_level VARCHAR(20) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	message TEXT NOT NULL, 
	instructions TEXT NOT NULL, 
	translations JSON NOT NULL, 
	affected_locations JSON NOT NULL, 
	channels JSON NOT NULL, 
	channel_delivery_report JSON NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	is_simulated BOOL NOT NULL, 
	issued_at DATETIME NOT NULL, 
	expires_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(hazard_event_id) REFERENCES hazard_events (id) ON DELETE SET NULL, 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL, 
	FOREIGN KEY(issued_by_user_id) REFERENCES users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_emergency_alerts_district_id ON emergency_alerts (district_id);
CREATE INDEX ix_emergency_alerts_status ON emergency_alerts (status);
CREATE INDEX ix_emergency_alerts_category ON emergency_alerts (category);

DROP TABLE IF EXISTS `emergency_contacts`;
CREATE TABLE emergency_contacts (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	relationship_label VARCHAR(60) NOT NULL, 
	phone_number VARCHAR(32) NOT NULL, 
	notify_on_sos BOOL NOT NULL, 
	notify_on_crash BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_emergency_contacts_user_id ON emergency_contacts (user_id);

DROP TABLE IF EXISTS `emergency_incidents`;
CREATE TABLE emergency_incidents (
	id VARCHAR(36) NOT NULL, 
	incident_code VARCHAR(32) NOT NULL, 
	requester_user_id VARCHAR(36), 
	district_id VARCHAR(36), 
	incident_type VARCHAR(48) NOT NULL, 
	source_type VARCHAR(40) NOT NULL, 
	severity VARCHAR(20) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	location_accuracy_m FLOAT, 
	location_label VARCHAR(200), 
	description TEXT, 
	casualties_estimate INTEGER NOT NULL, 
	emergency_contacts_notified BOOL NOT NULL, 
	receiving_facility_id VARCHAR(36), 
	status_timeline JSON NOT NULL, 
	client_mutation_id VARCHAR(64), 
	is_simulated BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	resolved_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(requester_user_id) REFERENCES users (id) ON DELETE SET NULL, 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL, 
	FOREIGN KEY(receiving_facility_id) REFERENCES healthcare_facilities (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_emergency_incidents_requester_user_id ON emergency_incidents (requester_user_id);
CREATE UNIQUE INDEX ix_emergency_incidents_client_mutation_id ON emergency_incidents (client_mutation_id);
CREATE INDEX ix_emergency_incidents_status_created ON emergency_incidents (status, created_at);
CREATE UNIQUE INDEX ix_emergency_incidents_incident_code ON emergency_incidents (incident_code);
CREATE INDEX ix_emergency_incidents_status ON emergency_incidents (status);
CREATE INDEX ix_emergency_incidents_lng ON emergency_incidents (lng);
CREATE INDEX ix_emergency_incidents_lat ON emergency_incidents (lat);
CREATE INDEX ix_emergency_incidents_district_id ON emergency_incidents (district_id);

DROP TABLE IF EXISTS `emergency_messages`;
CREATE TABLE emergency_messages (
	id VARCHAR(36) NOT NULL, 
	sender_user_id VARCHAR(36) NOT NULL, 
	sender_name VARCHAR(150) NOT NULL, 
	sender_role VARCHAR(50) NOT NULL, 
	recipient_group VARCHAR(40) NOT NULL, 
	hazard_type VARCHAR(32) NOT NULL, 
	urgency VARCHAR(20) NOT NULL, 
	message TEXT NOT NULL, 
	lat FLOAT, 
	lng FLOAT, 
	reply_text TEXT, 
	replied_by_name VARCHAR(150), 
	replied_at DATETIME, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(sender_user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_emergency_messages_sender_user_id ON emergency_messages (sender_user_id);

DROP TABLE IF EXISTS `hazard_predictions`;
CREATE TABLE hazard_predictions (
	id VARCHAR(36) NOT NULL, 
	hazard_type VARCHAR(40) NOT NULL, 
	district_id VARCHAR(36), 
	station_id VARCHAR(36), 
	ai_model_id VARCHAR(36), 
	location_name VARCHAR(160) NOT NULL, 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	risk_level VARCHAR(20) NOT NULL, 
	probability FLOAT, 
	confidence_low FLOAT, 
	confidence_high FLOAT, 
	forecast_horizon_hours FLOAT, 
	predicted_peak_value FLOAT, 
	predicted_peak_unit VARCHAR(24), 
	threshold_crossing_eta_minutes INTEGER, 
	contributing_factors JSON NOT NULL, 
	affected_communities JSON NOT NULL, 
	model_type VARCHAR(40) NOT NULL, 
	data_source VARCHAR(100) NOT NULL, 
	data_freshness_status VARCHAR(24) NOT NULL, 
	conflict_detected BOOL NOT NULL, 
	requires_human_verification BOOL NOT NULL, 
	is_simulated BOOL NOT NULL, 
	predicted_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL, 
	FOREIGN KEY(station_id) REFERENCES sensor_stations (id) ON DELETE SET NULL, 
	FOREIGN KEY(ai_model_id) REFERENCES ai_models (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_hazard_predictions_station_id ON hazard_predictions (station_id);
CREATE INDEX ix_hazard_predictions_hazard_type ON hazard_predictions (hazard_type);
CREATE INDEX ix_hazard_predictions_district_id ON hazard_predictions (district_id);
CREATE INDEX ix_hazard_predictions_type_time ON hazard_predictions (hazard_type, predicted_at);

DROP TABLE IF EXISTS `incident_reports`;
CREATE TABLE incident_reports (
	id VARCHAR(36) NOT NULL, 
	reporter_user_id VARCHAR(36), 
	district_id VARCHAR(36), 
	category VARCHAR(48) NOT NULL, 
	severity VARCHAR(20) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	description TEXT NOT NULL, 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	location_label VARCHAR(180), 
	photo_url VARCHAR(512), 
	moderation_status VARCHAR(32) NOT NULL, 
	duplicate_of_id VARCHAR(36), 
	moderated_by_user_id VARCHAR(36), 
	moderation_notes TEXT, 
	client_mutation_id VARCHAR(64), 
	is_simulated BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(reporter_user_id) REFERENCES users (id) ON DELETE SET NULL, 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL, 
	FOREIGN KEY(duplicate_of_id) REFERENCES incident_reports (id) ON DELETE SET NULL, 
	FOREIGN KEY(moderated_by_user_id) REFERENCES users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_incident_reports_district_id ON incident_reports (district_id);
CREATE INDEX ix_incident_reports_moderation_status ON incident_reports (moderation_status);
CREATE INDEX ix_incident_reports_reporter_user_id ON incident_reports (reporter_user_id);
CREATE INDEX ix_incident_reports_category ON incident_reports (category);
CREATE UNIQUE INDEX ix_incident_reports_client_mutation_id ON incident_reports (client_mutation_id);
CREATE INDEX ix_incident_reports_lat ON incident_reports (lat);
CREATE INDEX ix_incident_reports_lng ON incident_reports (lng);

DROP TABLE IF EXISTS `motorcycle_profiles`;
CREATE TABLE motorcycle_profiles (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	plate_number VARCHAR(32) NOT NULL, 
	make_model VARCHAR(100) NOT NULL, 
	color VARCHAR(40), 
	sacco_stage VARCHAR(120), 
	crash_device_id VARCHAR(80), 
	crash_device_status VARCHAR(32) NOT NULL, 
	crash_detection_enabled BOOL NOT NULL, 
	cancel_window_seconds INTEGER NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `notifications`;
CREATE TABLE notifications (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	body TEXT NOT NULL, 
	notification_type VARCHAR(40) NOT NULL, 
	channel VARCHAR(24) NOT NULL, 
	is_read BOOL NOT NULL, 
	payload JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_notifications_user_id ON notifications (user_id);

DROP TABLE IF EXISTS `offline_sync_mutations`;
CREATE TABLE offline_sync_mutations (
	id VARCHAR(36) NOT NULL, 
	client_mutation_id VARCHAR(64) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	mutation_type VARCHAR(48) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	server_entity_id VARCHAR(36), 
	processed_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_offline_sync_mutations_user_id ON offline_sync_mutations (user_id);
CREATE UNIQUE INDEX ix_offline_sync_mutations_client_mutation_id ON offline_sync_mutations (client_mutation_id);

DROP TABLE IF EXISTS `otp_verifications`;
CREATE TABLE otp_verifications (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36), 
	phone_number VARCHAR(32) NOT NULL, 
	purpose VARCHAR(32) NOT NULL, 
	code_hash VARCHAR(128) NOT NULL, 
	is_used BOOL NOT NULL, 
	expires_at DATETIME NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_otp_verifications_user_id ON otp_verifications (user_id);
CREATE INDEX ix_otp_verifications_phone_number ON otp_verifications (phone_number);

DROP TABLE IF EXISTS `refresh_tokens`;
CREATE TABLE refresh_tokens (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	token_hash VARCHAR(128) NOT NULL, 
	family_id VARCHAR(36) NOT NULL, 
	is_revoked BOOL NOT NULL, 
	replaced_by_hash VARCHAR(128), 
	expires_at DATETIME NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_refresh_tokens_family_id ON refresh_tokens (family_id);
CREATE INDEX ix_refresh_tokens_user_id ON refresh_tokens (user_id);
CREATE UNIQUE INDEX ix_refresh_tokens_token_hash ON refresh_tokens (token_hash);

DROP TABLE IF EXISTS `responders`;
CREATE TABLE responders (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	organization_id VARCHAR(36), 
	district_id VARCHAR(36), 
	responder_type VARCHAR(40) NOT NULL, 
	call_sign VARCHAR(40) NOT NULL, 
	availability_status VARCHAR(32) NOT NULL, 
	current_lat FLOAT, 
	current_lng FLOAT, 
	is_simulated BOOL NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE SET NULL, 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_responders_district_id ON responders (district_id);

DROP TABLE IF EXISTS `sensors`;
CREATE TABLE sensors (
	id VARCHAR(36) NOT NULL, 
	station_id VARCHAR(36) NOT NULL, 
	sensor_type VARCHAR(50) NOT NULL, 
	unit VARCHAR(24) NOT NULL, 
	calibration_offset FLOAT NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	is_simulated BOOL NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(station_id) REFERENCES sensor_stations (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_sensors_station_id ON sensors (station_id);

DROP TABLE IF EXISTS `user_profiles`;
CREATE TABLE user_profiles (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	full_name VARCHAR(150) NOT NULL, 
	preferred_language VARCHAR(10) NOT NULL, 
	country_code VARCHAR(8) NOT NULL, 
	timezone_name VARCHAR(64) NOT NULL, 
	measurement_units VARCHAR(16) NOT NULL, 
	district_id VARCHAR(36), 
	community_name VARCHAR(120), 
	home_lat FLOAT, 
	home_lng FLOAT, 
	location_consent_at DATETIME, 
	privacy_consent_at DATETIME, 
	high_contrast_mode BOOL NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(district_id) REFERENCES districts (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `alert_acknowledgements`;
CREATE TABLE alert_acknowledgements (
	id VARCHAR(36) NOT NULL, 
	alert_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	acknowledged_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(alert_id) REFERENCES emergency_alerts (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_alert_acknowledgements_user_id ON alert_acknowledgements (user_id);
CREATE INDEX ix_alert_acknowledgements_alert_id ON alert_acknowledgements (alert_id);

DROP TABLE IF EXISTS `alert_recipients`;
CREATE TABLE alert_recipients (
	id VARCHAR(36) NOT NULL, 
	alert_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	channel VARCHAR(24) NOT NULL, 
	delivery_status VARCHAR(32) NOT NULL, 
	attempts INTEGER NOT NULL, 
	last_error TEXT, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(alert_id) REFERENCES emergency_alerts (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_alert_recipients_alert_id ON alert_recipients (alert_id);
CREATE INDEX ix_alert_recipients_user_id ON alert_recipients (user_id);

DROP TABLE IF EXISTS `crash_events`;
CREATE TABLE crash_events (
	id VARCHAR(36) NOT NULL, 
	rider_user_id VARCHAR(36) NOT NULL, 
	device_id VARCHAR(80), 
	source_type VARCHAR(40) NOT NULL, 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	peak_g_force FLOAT NOT NULL, 
	tilt_angle_deg FLOAT NOT NULL, 
	speed_drop_kmh FLOAT, 
	stage1_anomaly_score FLOAT NOT NULL, 
	stage2_confidence FLOAT, 
	estimated_severity VARCHAR(20) NOT NULL, 
	cancel_window_seconds INTEGER NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	emergency_incident_id VARCHAR(36), 
	is_simulated BOOL NOT NULL, 
	detected_at DATETIME NOT NULL, 
	resolved_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(rider_user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(emergency_incident_id) REFERENCES emergency_incidents (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_crash_events_rider_user_id ON crash_events (rider_user_id);
CREATE INDEX ix_crash_events_status ON crash_events (status);

DROP TABLE IF EXISTS `responder_assignments`;
CREATE TABLE responder_assignments (
	id VARCHAR(36) NOT NULL, 
	incident_id VARCHAR(36) NOT NULL, 
	responder_id VARCHAR(36) NOT NULL, 
	assigned_by_user_id VARCHAR(36), 
	status VARCHAR(32) NOT NULL, 
	notes TEXT, 
	eta_minutes INTEGER, 
	assigned_at DATETIME NOT NULL, 
	acknowledged_at DATETIME, 
	arrived_at DATETIME, 
	resolved_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(incident_id) REFERENCES emergency_incidents (id) ON DELETE CASCADE, 
	FOREIGN KEY(responder_id) REFERENCES responders (id) ON DELETE CASCADE, 
	FOREIGN KEY(assigned_by_user_id) REFERENCES users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_responder_assignments_responder_id ON responder_assignments (responder_id);
CREATE INDEX ix_responder_assignments_incident_id ON responder_assignments (incident_id);

DROP TABLE IF EXISTS `sensor_readings`;
CREATE TABLE sensor_readings (
	id VARCHAR(36) NOT NULL, 
	station_id VARCHAR(36) NOT NULL, 
	sensor_id VARCHAR(36) NOT NULL, 
	metric VARCHAR(50) NOT NULL, 
	value FLOAT NOT NULL, 
	unit VARCHAR(24) NOT NULL, 
	quality_flag VARCHAR(24) NOT NULL, 
	is_simulated BOOL NOT NULL, 
	data_source VARCHAR(80) NOT NULL, 
	recorded_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(station_id) REFERENCES sensor_stations (id) ON DELETE CASCADE, 
	FOREIGN KEY(sensor_id) REFERENCES sensors (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_sensor_readings_sensor_time ON sensor_readings (sensor_id, recorded_at);
CREATE INDEX ix_sensor_readings_station_time ON sensor_readings (station_id, recorded_at);

-- Seed data for `ai_models` (4 rows)
INSERT INTO `ai_models` (`id`, `name`, `hazard_type`, `version`, `engine_type`, `framework`, `training_status`, `deployment_status`, `evaluation_metrics`, `provenance_notes`, `is_scientifically_validated`, `deployed_at`, `created_at`) VALUES ('804fc0ea-d7da-4907-b06c-1f914fda090a', 'EarlyGuard FloodForecaster-Hybrid', 'flood', '0.9.0', 'hybrid_physics_ml', 'MindSpore Lite Adapter + Kinematic Routing Baseline', 'calibrated', 'active', '{"lead_time_target_min": 60, "field_validated": false}', 'Hybrid kinematic water-level projection + residual adapter calibrated on synthetic Nyamwamba hydrographs. Pending field calibration with DWRM gauge records.', 0, '2026-12-10 19:20:22', '2026-12-10 19:20:22');
INSERT INTO `ai_models` (`id`, `name`, `hazard_type`, `version`, `engine_type`, `framework`, `training_status`, `deployment_status`, `evaluation_metrics`, `provenance_notes`, `is_scientifically_validated`, `deployed_at`, `created_at`) VALUES ('4524cb82-0f16-44f7-9115-56213d571865', 'EarlyGuard SlopeRisk-Classifier', 'landslide', '0.9.0', 'rule_based', 'MindSpore Adapter + Soil-Tilt Saturation Index', 'rule_calibrated', 'active', '{"field_validated": false}', 'Rule-based geotechnical threshold index combining soil moisture saturation, ground tilt rate, and antecedent rainfall. Not yet field-validated.', 0, '2026-12-10 19:20:22', '2026-12-10 19:20:22');
INSERT INTO `ai_models` (`id`, `name`, `hazard_type`, `version`, `engine_type`, `framework`, `training_status`, `deployment_status`, `evaluation_metrics`, `provenance_notes`, `is_scientifically_validated`, `deployed_at`, `created_at`) VALUES ('ae97a67e-efe4-475c-b14a-98a3e3044a51', 'EarlyGuard MotoCrash-2Stage', 'crash', '0.9.0', 'hybrid_physics_ml', 'Stage 1 TinyML IMU + Stage 2 Ascend Verification Adapter', 'calibrated', 'active', '{"cancel_window_sec": 30, "field_validated": false}', 'Two-stage motorcycle impact + tilt + speed-drop verification model with mandatory 30s rider cancellation protection.', 0, '2026-12-10 19:20:22', '2026-12-10 19:20:22');
INSERT INTO `ai_models` (`id`, `name`, `hazard_type`, `version`, `engine_type`, `framework`, `training_status`, `deployment_status`, `evaluation_metrics`, `provenance_notes`, `is_scientifically_validated`, `deployed_at`, `created_at`) VALUES ('d2aab182-5e71-4e05-a255-f10b0d1d9012', 'EarlyGuard AgriPlugIn-BlightRisk', 'agriculture', '0.5.0', 'rule_based', 'Shared Sensor Encoder + Agriculture Sector Adapter', 'pilot_ready', 'active', '{"field_validated": false}', 'Plug-in sector module for MMU coffee and cocoa micro-climate monitoring.', 0, '2026-12-10 19:20:22', '2026-12-10 19:20:22');

-- Seed data for `alert_templates` (3 rows)
INSERT INTO `alert_templates` (`id`, `code`, `hazard_type`, `severity`, `titles_i18n`, `messages_i18n`, `instructions_i18n`, `is_human_approved`, `created_at`) VALUES ('a0be5da6-421a-4698-8007-c6305779d997', 'FLOOD_HIGH_NYAMWAMBA', 'flood', 'high', '{"en": "FLOOD WARNING: River Nyamwamba Rising Rapidly", "ttj": "OKWEGENDEREZA AMAAZI: Omugera Nyamwamba Gukweyongera Bwangu", "lhx": "ERILHABUKYA LHY''AMAGHETSI: Olhusi Nyamwamba Lhukayongera Lhuba"}', '{"en": "Upstream gauges indicate rapid water rise on River Nyamwamba. Flooding of low-lying riverbanks is expected within 1-2 hours.", "ttj": "Ebyoma by''amaazi nibyoleka ngu omugera Nyamwamba gukweyongera bwangu. Amaazi nigasobora kusandara omu bika ebiri hansi omu saaha emu kuhika ibiri.", "lhx": "Ebyuma by''amaghetsi bikakanganaya ngoku olhusi Nyamwamba lhukayongera lhuba. Amaghetsi akendi holha oko mbande sy''olhusi omo saaha nguma erihika ibiri."}', '{"en": "Move immediately to higher ground or the nearest Evacuation Centre. Do not attempt to cross flooded bridges or fast-moving water.", "ttj": "Mugende bwangu omu biikaro ebiruguru rundi omu kiikaro ky''okwehungiraho ekiri haihi. Mutalengaho kuraba ha ntindo ezijwire amaazi.", "lhx": "Mughende lhuba omo mwanya owali endata kutse oko mwanya w''eribisama owali hakuhi. Simughende omo maghetsi awakalhaba lhuba."}', 1, '2026-12-10 19:20:22');
INSERT INTO `alert_templates` (`id`, `code`, `hazard_type`, `severity`, `titles_i18n`, `messages_i18n`, `instructions_i18n`, `is_human_approved`, `created_at`) VALUES ('2dd9ce3b-9e73-44e1-bfa8-16c531ec1556', 'LANDSLIDE_HIGH_SLOPE', 'landslide', 'high', '{"en": "LANDSLIDE ALERT: Saturated Hillside Detected", "ttj": "OKWEGENDEREZA OKUGWA KW''ENSOZI: Itaka Rinywire Amaazi Maingi", "lhx": "ERILHABUKYA LHY''ERITWIKA LY''EKITWA: Ekitaka Kyabiri Tsama Kutsibu"}', '{"en": "Slope sensors detect high soil saturation and ground movement following intense rainfall.", "ttj": "Ebyoma ha nsozi nibyoleka ngu itaka rinywire amaazi maingi kandi rikutandika kuseeta habw''enjura nyingi.", "lhx": "Ebyuma oko bitwa bikakanganaya ngoku ekitaka kyabiri tsama kutsibu kandi kikatsuka erisengera busana n''embulha nyingi."}', '{"en": "Evacuate homes located directly below steep slopes. Watch for cracks in the ground, tilting trees, or muddy spring water.", "ttj": "Muruge omu maka agali hansi y''ensozi ezicwamire. Murole obukufa omu itaka rundi emiti ekugwa.", "lhx": "Mulhwe omo manyumba awali ahikwa ly''ebitwa binene. Mulebaye emihando omo kitaka kutse emiti eyikawira."}', 1, '2026-12-10 19:20:22');
INSERT INTO `alert_templates` (`id`, `code`, `hazard_type`, `severity`, `titles_i18n`, `messages_i18n`, `instructions_i18n`, `is_human_approved`, `created_at`) VALUES ('c8b9d340-3f45-4104-95f2-c6a3ba469cd5', 'ROAD_HAZARD_CORRIDOR', 'road_safety', 'moderate', '{"en": "ROAD SAFETY ADVISORY: Hazardous Conditions Ahead", "ttj": "OKWEGENDEREZA HA MUHANDA: Omuhanda Guli Omu Kabi", "lhx": "ERILHABUKYA OKO NZIRA: Enzira Yiri Omo Bubi"}', '{"en": "Heavy rain and recent road incidents reported along the Fort Portal – Kasese corridor. Reduce speed and wear a helmet.", "ttj": "Enjura nyingi n''obutandwa ha muhanda gwa Fort Portal – Kasese nibiteekwa kumanyisibwa. Mukendeeze emisinde kandi mujwale enkoofiira y''oburinzi.", "lhx": "Embulha nyingi n''ebitsibu oko nzira ye Fort Portal – Kasese byabiri lhangirwa. Mukehaye emisinde kandi mubohere ekoofiira."}', '{"en": "Slow down near bends and bridges. Keep crash-detection enabled and avoid overtaking in low visibility.", "ttj": "Mugende mpora ha makoona n''entindo. Mutalengaho kuraba ha motoka omu kizima rundi omu njura.", "lhx": "Mughende bolho oko makona n''oko bithindo. Musighe obuyambi bw''erilhangira ebitsibu buliho."}', 1, '2026-12-10 19:20:22');

-- Seed data for `districts` (3 rows)
INSERT INTO `districts` (`id`, `code`, `name`, `region`, `country_code`, `timezone_name`, `currency_code`, `center_lat`, `center_lng`, `population_estimate`, `risk_thresholds`, `is_active`, `created_at`) VALUES ('69cdd07c-91c6-4661-aa9f-23788ca19697', 'UG-KSE', 'Kasese District', 'Rwenzori Sub-Region', 'UG', 'Africa/Kampala', 'UGX', 0.1833, 30.0833, 793000, '{"flood_warning_m": 2.6, "flood_critical_m": 3.4, "soil_moisture_high_pct": 72.0, "tilt_high_deg": 4.5}', 1, '2026-12-10 19:20:22');
INSERT INTO `districts` (`id`, `code`, `name`, `region`, `country_code`, `timezone_name`, `currency_code`, `center_lat`, `center_lng`, `population_estimate`, `risk_thresholds`, `is_active`, `created_at`) VALUES ('8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', 'UG-FPT', 'Fort Portal City', 'Rwenzori Sub-Region', 'UG', 'Africa/Kampala', 'UGX', 0.671, 30.275, 137000, '{"flood_warning_m": 2.4, "flood_critical_m": 3.2, "soil_moisture_high_pct": 70.0, "tilt_high_deg": 4.0}', 1, '2026-12-10 19:20:22');
INSERT INTO `districts` (`id`, `code`, `name`, `region`, `country_code`, `timezone_name`, `currency_code`, `center_lat`, `center_lng`, `population_estimate`, `risk_thresholds`, `is_active`, `created_at`) VALUES ('bba8a100-b429-41f2-a9a6-24f66759de7f', 'UG-BND', 'Bundibugyo District', 'Rwenzori Sub-Region', 'UG', 'Africa/Kampala', 'UGX', 0.7112, 30.0647, 263000, '{"flood_warning_m": 2.3, "flood_critical_m": 3.0, "soil_moisture_high_pct": 68.0, "tilt_high_deg": 3.8}', 1, '2026-12-10 19:20:22');

-- Seed data for `permissions` (23 rows)
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('cdd13ec9-bd67-43c3-946a-266e10aefa10', 'ai:manage', 'Permission for ai:manage');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('81669a42-6616-4b4b-af2a-dd8aa0907b52', 'alerts:ack', 'Permission for alerts:ack');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('004768d6-6f84-4f62-95f5-7115a413d371', 'alerts:publish', 'Permission for alerts:publish');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('62bea087-74fb-4a27-97a5-86ed2f154956', 'alerts:read', 'Permission for alerts:read');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('93add7a5-d2e4-4e57-b399-bbb542051eb2', 'analytics:read', 'Permission for analytics:read');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('3dab10ce-d5c6-4695-b644-1a17bd585d36', 'audit:read', 'Permission for audit:read');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('ca017685-7a03-4677-93bd-06a0a1218c4a', 'crash:manage', 'Permission for crash:manage');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('9d40a156-6c6a-4510-8263-1977962204d7', 'district:manage', 'Permission for district:manage');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('2a27c13e-7326-41e1-bf2e-95dbffef3afa', 'facilities:manage', 'Permission for facilities:manage');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('db918a58-8e2b-4efe-b4b7-e8565ad21170', 'facilities:read', 'Permission for facilities:read');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('2d18c527-04f7-4bc5-881d-c5ec120b5a80', 'hazards:read', 'Permission for hazards:read');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('1fb27676-0108-4d0f-a70b-fb649d701239', 'hospitals:pre_alerts', 'Permission for hospitals:pre_alerts');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('066adc37-dd5d-46ad-a3f5-8a7d68b470bd', 'incidents:moderate', 'Permission for incidents:moderate');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('2e5ae1a6-0598-4306-bc7b-4386057ad0b8', 'incidents:report', 'Permission for incidents:report');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('7b027d9a-8d4e-4650-8f21-14acd064a586', 'incidents:view_victim_details', 'Permission for incidents:view_victim_details');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('df943bb2-f65b-413c-9659-5801742a9b0e', 'motorcycle:manage', 'Permission for motorcycle:manage');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('d3b99b1d-b22c-48ac-9fc2-0c92185f2488', 'responder:assignments', 'Permission for responder:assignments');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('1dd05cfc-c7d1-4f9b-ac0e-bbc6252b9691', 'responders:assign', 'Permission for responders:assign');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('4037d76d-c6bb-4e98-8f57-a408d0860639', 'scenarios:simulate', 'Permission for scenarios:simulate');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('f690e6e1-036d-4681-90e4-e4acebf0bde0', 'sensors:manage', 'Permission for sensors:manage');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('21d9d1ac-0ae1-4ce6-bcbb-7b3c9b903d09', 'sos:create', 'Permission for sos:create');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('d3a6ff3f-fbda-4670-a556-21f67944564e', 'system:all', 'Permission for system:all');
INSERT INTO `permissions` (`id`, `code`, `description`) VALUES ('0821f890-d92d-4b1e-8c6c-1455726e5960', 'users:manage', 'Permission for users:manage');

-- Seed data for `roles` (7 rows)
INSERT INTO `roles` (`id`, `name`, `display_name`, `description`, `created_at`) VALUES ('ed7c5177-02db-4075-9e71-49565b7c3237', 'community_member', 'Community Member', 'Resident receiving warnings, evacuation guidance and reporting local hazards.', '2026-12-10 19:20:22');
INSERT INTO `roles` (`id`, `name`, `display_name`, `description`, `created_at`) VALUES ('713a92e0-90ac-4e43-acce-27032f48356b', 'boda_rider', 'Boda-Boda Rider', 'Motorcycle rider with crash detection, road black-spot alerts and emergency SOS.', '2026-12-10 19:20:22');
INSERT INTO `roles` (`id`, `name`, `display_name`, `description`, `created_at`) VALUES ('b128a9ae-6fbf-4d46-be09-c237f617dd34', 'emergency_responder', 'Emergency Responder', 'Ambulance, Red Cross or rescue personnel handling assigned emergencies.', '2026-12-10 19:20:22');
INSERT INTO `roles` (`id`, `name`, `display_name`, `description`, `created_at`) VALUES ('5514c026-6e83-487b-9103-c55b635ce2f0', 'healthcare_facility', 'Healthcare Facility', 'Hospital or health centre managing ER capacity and casualty pre-alerts.', '2026-12-10 19:20:22');
INSERT INTO `roles` (`id`, `name`, `display_name`, `description`, `created_at`) VALUES ('9e9e1766-aacd-4802-bfa1-a69e37d396aa', 'police_officer', 'Police / Disaster Officer', 'Traffic police and disaster management officer coordinating emergency response.', '2026-12-10 19:20:22');
INSERT INTO `roles` (`id`, `name`, `display_name`, `description`, `created_at`) VALUES ('f01830a3-16c4-4e90-be6c-1107b5b982e8', 'district_admin', 'District Administrator', 'District disaster leadership overseeing sensors, alerts and performance.', '2026-12-10 19:20:22');
INSERT INTO `roles` (`id`, `name`, `display_name`, `description`, `created_at`) VALUES ('712a4dc7-3a51-4304-90a4-1fa643e14d05', 'system_admin', 'System Administrator', 'Global administrator managing users, roles, gateways, AI models and audit logs.', '2026-12-10 19:20:22');

-- Seed data for `sector_plugins` (4 rows)
INSERT INTO `sector_plugins` (`id`, `slug`, `name`, `version`, `description`, `status`, `sensor_schema`, `model_adapter`, `alert_rules`, `is_demo_proof`, `created_at`) VALUES ('4233f474-126c-4b5c-8c22-30200da30ded', 'disaster_management', 'Multi-Hazard Disaster Warning (Core)', '1.0.0', 'Core flood, landslide, and road-crash early warning and emergency dispatch module.', 'active', '{"metrics": ["river_level", "rainfall", "soil_moisture", "ground_tilt", "imu_g_force"]}', 'earlyguard.ai.core.MultiHazardAdapter', '{"channels": ["push", "sms", "voice", "ussd", "siren"]}', 0, '2026-12-10 19:20:22');
INSERT INTO `sector_plugins` (`id`, `slug`, `name`, `version`, `description`, `status`, `sensor_schema`, `model_adapter`, `alert_rules`, `is_demo_proof`, `created_at`) VALUES ('0af2ebbe-d9ea-4e14-83f9-399e36d55843', 'agriculture', 'Agriculture Micro-Climate & Crop Protection (MMU)', '0.5.0', 'Plug-in sector module using shared edge encoder + coffee/cocoa soil moisture & blight humidity adapter.', 'active', '{"metrics": ["soil_moisture", "temperature", "humidity"], "crops": ["coffee", "cocoa"]}', 'earlyguard.ai.sector_plugins.agriculture.CoffeeCocoaBlightAdapter', '{"humidity_blight_pct": 85.0, "soil_moisture_dry_pct": 28.0}', 0, '2026-12-10 19:20:22');
INSERT INTO `sector_plugins` (`id`, `slug`, `name`, `version`, `description`, `status`, `sensor_schema`, `model_adapter`, `alert_rules`, `is_demo_proof`, `created_at`) VALUES ('fbea9025-cc9f-454f-b86b-edc26bc98661', 'healthcare_surveillance', 'Post-Flood Health & Cholera Risk Plug-In', '0.1.0', 'Extensible health sector manifest for casualty pre-alerts and waterborne disease risk alerts after floods.', 'ready_to_enable', '{"metrics": ["water_turbidity", "flood_duration_hours", "er_bed_occupancy"]}', 'earlyguard.ai.sector_plugins.health.PostFloodDiseaseAdapter', '{"trigger_after_flood_hours": 12}', 0, '2026-12-10 19:20:22');
INSERT INTO `sector_plugins` (`id`, `slug`, `name`, `version`, `description`, `status`, `sensor_schema`, `model_adapter`, `alert_rules`, `is_demo_proof`, `created_at`) VALUES ('9d64d1ca-e77f-463e-8702-06e828be7903', 'transport_safety', 'Transport & Bridge Safety Plug-In', '0.1.0', 'Road closure, bridge scour, and boda-boda corridor safety alerts.', 'active', '{"metrics": ["road_surface_wetness", "bridge_vibration", "crash_telemetry"]}', 'earlyguard.ai.crash_detection.MotoCrash2StageAdapter', '{"corridor_alert_on_closure": true}', 0, '2026-12-10 19:20:22');

-- Seed data for `evacuation_centres` (3 rows)
INSERT INTO `evacuation_centres` (`id`, `district_id`, `name`, `lat`, `lng`, `capacity`, `current_occupancy`, `status`, `amenities`, `address`, `is_simulated`, `updated_at`) VALUES ('b620b872-32a5-43ce-ba02-e9e982f1d086', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'Kasese Primary Higher-Ground Shelter', 0.1912, 30.094, 450, 0, 'open', '["clean_water", "first_aid", "solar_lighting", "accessible_ramp"]', 'Highland Ward, Kasese', 1, '2026-12-10 19:20:22');
INSERT INTO `evacuation_centres` (`id`, `district_id`, `name`, `lat`, `lng`, `capacity`, `current_occupancy`, `status`, `amenities`, `address`, `is_simulated`, `updated_at`) VALUES ('e0aea83c-d698-4c4e-b475-d3c80f714868', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'Kilembe Hill Community Hall', 0.2145, 30.0195, 250, 0, 'standby', '["clean_water", "radio_comms"]', 'Upper Kilembe Ridge', 1, '2026-12-10 19:20:22');
INSERT INTO `evacuation_centres` (`id`, `district_id`, `name`, `lat`, `lng`, `capacity`, `current_occupancy`, `status`, `amenities`, `address`, `is_simulated`, `updated_at`) VALUES ('78264ff6-145a-44d4-b4f6-f7eb7b634ff1', 'bba8a100-b429-41f2-a9a6-24f66759de7f', 'Bundibugyo Town Safe Assembly Ground', 0.714, 30.069, 320, 18, 'open', '["clean_water", "first_aid", "shelter_tents"]', 'Bundibugyo Town Council', 1, '2026-12-10 19:20:22');

-- Seed data for `gateways` (2 rows)
INSERT INTO `gateways` (`id`, `code`, `name`, `hardware_model`, `district_id`, `lat`, `lng`, `connectivity_mode`, `status`, `siren_connected`, `local_inference_active`, `firmware_version`, `huawei_iotda_device_id`, `is_simulated`, `last_heartbeat_at`, `created_at`) VALUES ('f455860f-ad8e-4066-b5e5-0bb4cc6f9715', 'GW-KSE-NYAMWAMBA-01', 'Nyamwamba Valley Ascend Edge Gateway', 'Orange Pi AIPro (Huawei Ascend 310B)', '69cdd07c-91c6-4661-aa9f-23788ca19697', 0.1975, 30.042, 'cellular_lora_hybrid', 'online', 1, 1, '1.0.0', 'iotda-gw-kse-01', 1, '2026-12-10 19:20:22', '2026-12-10 19:20:22');
INSERT INTO `gateways` (`id`, `code`, `name`, `hardware_model`, `district_id`, `lat`, `lng`, `connectivity_mode`, `status`, `siren_connected`, `local_inference_active`, `firmware_version`, `huawei_iotda_device_id`, `is_simulated`, `last_heartbeat_at`, `created_at`) VALUES ('ec7ac2a7-07e0-487f-9592-9b4b4233c43c', 'GW-FPT-HIGHWAY-02', 'Fort Portal – Kasese Corridor Edge Gateway', 'Orange Pi AIPro (Huawei Ascend 310B)', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', 0.582, 30.221, 'cellular_lora_hybrid', 'online', 1, 1, '1.0.0', 'iotda-gw-fpt-02', 1, '2026-12-10 19:20:22', '2026-12-10 19:20:22');

-- Seed data for `organizations` (4 rows)
INSERT INTO `organizations` (`id`, `name`, `org_type`, `country_code`, `district_id`, `contact_email`, `contact_phone`, `is_verified`, `is_simulated`, `created_at`, `deleted_at`) VALUES ('98d617d0-5ac0-4a22-b1e2-7d779a27c881', 'Rwenzori Emergency Response Unit', 'red_cross', 'UG', '69cdd07c-91c6-4661-aa9f-23788ca19697', NULL, NULL, 0, 1, '2026-12-10 19:20:22', NULL);
INSERT INTO `organizations` (`id`, `name`, `org_type`, `country_code`, `district_id`, `contact_email`, `contact_phone`, `is_verified`, `is_simulated`, `created_at`, `deleted_at`) VALUES ('bf8dbde1-cca7-481a-8e3f-71a38c9fb259', 'Kasese Referral Emergency Unit', 'hospital', 'UG', '69cdd07c-91c6-4661-aa9f-23788ca19697', NULL, NULL, 0, 1, '2026-12-10 19:20:22', NULL);
INSERT INTO `organizations` (`id`, `name`, `org_type`, `country_code`, `district_id`, `contact_email`, `contact_phone`, `is_verified`, `is_simulated`, `created_at`, `deleted_at`) VALUES ('073a5d68-a0e5-4590-aed4-5dbc9e466ed9', 'Rwenzori Traffic & Disaster Command', 'police', 'UG', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', NULL, NULL, 0, 1, '2026-12-10 19:20:22', NULL);
INSERT INTO `organizations` (`id`, `name`, `org_type`, `country_code`, `district_id`, `contact_email`, `contact_phone`, `is_verified`, `is_simulated`, `created_at`, `deleted_at`) VALUES ('18e33fb4-c58b-4060-8e9a-d25db7707eec', 'Kasese District Disaster Management', 'district_govt', 'UG', '69cdd07c-91c6-4661-aa9f-23788ca19697', NULL, NULL, 0, 1, '2026-12-10 19:20:22', NULL);

-- Seed data for `road_black_spots` (3 rows)
INSERT INTO `road_black_spots` (`id`, `district_id`, `name`, `corridor`, `lat`, `lng`, `risk_level`, `hazard_factors`, `road_status`, `recent_incidents_count`, `is_simulated`, `updated_at`) VALUES ('7ed8d315-675f-4267-8842-61b19d826cea', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', 'Rwimi Steep Curve & Bridge Approach', 'Fort Portal – Kasese Highway', 0.391, 30.205, 'high', '["Sharp bend", "Wet tarmac during heavy rain", "Low night visibility", "High boda-boda traffic"]', 'open_caution', 7, 1, '2026-12-10 19:20:22');
INSERT INTO `road_black_spots` (`id`, `district_id`, `name`, `corridor`, `lat`, `lng`, `risk_level`, `hazard_factors`, `road_status`, `recent_incidents_count`, `is_simulated`, `updated_at`) VALUES ('2cc44385-dbcf-4d8d-bce5-e77183c1cffb', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'Hima Cement Junction & Heavy Truck Lane', 'Fort Portal – Kasese Highway', 0.2895, 30.179, 'high', '["Heavy truck merging", "Dust & visibility drop", "Pedestrian crossing"]', 'open_caution', 5, 1, '2026-12-10 19:20:22');
INSERT INTO `road_black_spots` (`id`, `district_id`, `name`, `corridor`, `lat`, `lng`, `risk_level`, `hazard_factors`, `road_status`, `recent_incidents_count`, `is_simulated`, `updated_at`) VALUES ('3c0caf96-ec2d-4670-84d8-38aaa52095d9', 'bba8a100-b429-41f2-a9a6-24f66759de7f', 'Semuliki Escarpment Hairpin Section', 'Fort Portal – Bundibugyo Road', 0.728, 30.141, 'critical', '["Rockfall risk", "Steep escarpment drop", "Fog and slippery slope"]', 'open_caution', 4, 1, '2026-12-10 19:20:22');

-- Seed data for `role_permissions` (80 rows)
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('afa5b35e-ac8b-45c0-ba19-a9e1bc5d293c', 'ed7c5177-02db-4075-9e71-49565b7c3237', '2d18c527-04f7-4bc5-881d-c5ec120b5a80');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('00ea3f43-afd5-4e8c-bf32-fb4e767838d0', 'ed7c5177-02db-4075-9e71-49565b7c3237', '2e5ae1a6-0598-4306-bc7b-4386057ad0b8');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('d8c132c0-d71f-498e-bc5f-cae6bc95d2f4', 'ed7c5177-02db-4075-9e71-49565b7c3237', '21d9d1ac-0ae1-4ce6-bcbb-7b3c9b903d09');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('6bb593fa-befc-4550-a894-943624bb6eaa', 'ed7c5177-02db-4075-9e71-49565b7c3237', '62bea087-74fb-4a27-97a5-86ed2f154956');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('59b475fb-fb60-4149-b71e-2e986431ff5f', 'ed7c5177-02db-4075-9e71-49565b7c3237', '81669a42-6616-4b4b-af2a-dd8aa0907b52');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('9721c34c-84cf-4972-8887-31ee9d02aa40', 'ed7c5177-02db-4075-9e71-49565b7c3237', 'db918a58-8e2b-4efe-b4b7-e8565ad21170');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('808686d4-dd68-404d-8cda-bc523d1f95d3', '713a92e0-90ac-4e43-acce-27032f48356b', '2d18c527-04f7-4bc5-881d-c5ec120b5a80');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('4990f125-1a40-4c9d-8b1e-5e0695b83298', '713a92e0-90ac-4e43-acce-27032f48356b', '2e5ae1a6-0598-4306-bc7b-4386057ad0b8');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('b86796b3-b99f-45a6-ba8c-a5ae86776232', '713a92e0-90ac-4e43-acce-27032f48356b', '21d9d1ac-0ae1-4ce6-bcbb-7b3c9b903d09');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('66245ece-8fd6-4e56-9b75-456dc7af75e3', '713a92e0-90ac-4e43-acce-27032f48356b', '62bea087-74fb-4a27-97a5-86ed2f154956');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('2a258b27-46c6-4010-9d9d-5f70774abef0', '713a92e0-90ac-4e43-acce-27032f48356b', '81669a42-6616-4b4b-af2a-dd8aa0907b52');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('bbe69639-cfd7-4824-8381-53344c2bfa7a', '713a92e0-90ac-4e43-acce-27032f48356b', 'db918a58-8e2b-4efe-b4b7-e8565ad21170');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('37f353fe-452a-412b-ad5e-122b831159b1', '713a92e0-90ac-4e43-acce-27032f48356b', 'df943bb2-f65b-413c-9659-5801742a9b0e');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('d929c493-2e49-4a36-9318-a53e0267e35c', '713a92e0-90ac-4e43-acce-27032f48356b', 'ca017685-7a03-4677-93bd-06a0a1218c4a');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('40b1f33f-4285-4939-ad7c-357326e102c3', 'b128a9ae-6fbf-4d46-be09-c237f617dd34', '2d18c527-04f7-4bc5-881d-c5ec120b5a80');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('b496b13e-b534-4a88-9d1b-7523e15771f2', 'b128a9ae-6fbf-4d46-be09-c237f617dd34', '2e5ae1a6-0598-4306-bc7b-4386057ad0b8');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('1adc2a22-154b-4232-95b6-a3f76ad88ef1', 'b128a9ae-6fbf-4d46-be09-c237f617dd34', '21d9d1ac-0ae1-4ce6-bcbb-7b3c9b903d09');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('0b68bf87-d0dc-4f34-be27-a046cf44729c', 'b128a9ae-6fbf-4d46-be09-c237f617dd34', '62bea087-74fb-4a27-97a5-86ed2f154956');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('507165a8-66c6-4a66-b4dd-e7cadf7f6166', 'b128a9ae-6fbf-4d46-be09-c237f617dd34', '81669a42-6616-4b4b-af2a-dd8aa0907b52');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('fa5992b6-a946-4e2c-b27d-731c7aeeff14', 'b128a9ae-6fbf-4d46-be09-c237f617dd34', 'db918a58-8e2b-4efe-b4b7-e8565ad21170');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('4e7e61bf-e2cb-4fd1-8da1-9176fba2a22c', 'b128a9ae-6fbf-4d46-be09-c237f617dd34', 'd3b99b1d-b22c-48ac-9fc2-0c92185f2488');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('20eb0802-0563-4aa2-b8d4-f23a160eb669', 'b128a9ae-6fbf-4d46-be09-c237f617dd34', '7b027d9a-8d4e-4650-8f21-14acd064a586');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('be9b2dda-4ce2-452c-8b57-6f029d6b4456', '5514c026-6e83-487b-9103-c55b635ce2f0', '2d18c527-04f7-4bc5-881d-c5ec120b5a80');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('8d484b03-a8ba-4518-b783-1e8bcf5f24de', '5514c026-6e83-487b-9103-c55b635ce2f0', '2e5ae1a6-0598-4306-bc7b-4386057ad0b8');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('950fabac-4752-4034-9768-936a993276f8', '5514c026-6e83-487b-9103-c55b635ce2f0', '21d9d1ac-0ae1-4ce6-bcbb-7b3c9b903d09');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('bb1ed041-5be0-4ade-8633-89c19f7596eb', '5514c026-6e83-487b-9103-c55b635ce2f0', '62bea087-74fb-4a27-97a5-86ed2f154956');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('4d2eb623-e56f-4485-8154-fa200fe7f578', '5514c026-6e83-487b-9103-c55b635ce2f0', '81669a42-6616-4b4b-af2a-dd8aa0907b52');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('60615ec2-f8ef-4117-a962-b85d97763dc4', '5514c026-6e83-487b-9103-c55b635ce2f0', 'db918a58-8e2b-4efe-b4b7-e8565ad21170');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('636c40b2-2c3a-4a08-a6c6-14abbf4ac6f4', '5514c026-6e83-487b-9103-c55b635ce2f0', '2a27c13e-7326-41e1-bf2e-95dbffef3afa');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('c3e31eec-7226-426e-9422-902275bafbc3', '5514c026-6e83-487b-9103-c55b635ce2f0', '1fb27676-0108-4d0f-a70b-fb649d701239');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('08da31c2-8904-48e6-986f-2f8501a1a03d', '5514c026-6e83-487b-9103-c55b635ce2f0', '7b027d9a-8d4e-4650-8f21-14acd064a586');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('620bf817-ce2e-44fc-967f-1baf9d1c9f28', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '2d18c527-04f7-4bc5-881d-c5ec120b5a80');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('ff3e7f22-6d20-47d0-a135-a2e41c49a2ce', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '2e5ae1a6-0598-4306-bc7b-4386057ad0b8');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('74b20644-db96-41f1-94eb-aca02c38dc55', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '21d9d1ac-0ae1-4ce6-bcbb-7b3c9b903d09');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('a27dcecb-334a-4266-bb4d-1d19eb672e02', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '62bea087-74fb-4a27-97a5-86ed2f154956');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('dee6da44-ee05-4467-ac24-ef36af4ab029', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '81669a42-6616-4b4b-af2a-dd8aa0907b52');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('ba52b163-92a8-488a-87a1-c2c61d6508bb', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', 'db918a58-8e2b-4efe-b4b7-e8565ad21170');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('ecb495ab-e9ce-403b-af32-12ecf070c889', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '066adc37-dd5d-46ad-a3f5-8a7d68b470bd');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('cd9f2e8e-63ce-4b88-9d2c-08017839bdbd', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '7b027d9a-8d4e-4650-8f21-14acd064a586');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('eda7679b-30f7-4cf9-873f-b3b016ec9375', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '1dd05cfc-c7d1-4f9b-ac0e-bbc6252b9691');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('528c92b3-0890-41e6-ab9a-589fe07b651f', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '004768d6-6f84-4f62-95f5-7115a413d371');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('043b18af-ab2d-404c-8514-1d65b18b8fcb', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '93add7a5-d2e4-4e57-b399-bbb542051eb2');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('a6ffc8d4-9a3a-4076-bd5b-82ef324198f4', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '4037d76d-c6bb-4e98-8f57-a408d0860639');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('6915c970-5922-4f6b-a785-f17db402297d', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '2d18c527-04f7-4bc5-881d-c5ec120b5a80');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('e35a5a1d-8509-46b9-aa3b-67ebd27f7ac4', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '2e5ae1a6-0598-4306-bc7b-4386057ad0b8');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('5d5669ad-c15d-4ff5-a928-a77c8e5dbd8a', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '21d9d1ac-0ae1-4ce6-bcbb-7b3c9b903d09');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('f20d356a-ffea-4ae1-85ce-1ab3c9a4e5a6', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '62bea087-74fb-4a27-97a5-86ed2f154956');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('4b1c32f4-a78c-40db-89e4-b83ae2cb4427', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '81669a42-6616-4b4b-af2a-dd8aa0907b52');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('997535c9-86e6-4907-91a5-53efc322c5c1', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', 'db918a58-8e2b-4efe-b4b7-e8565ad21170');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('086891ea-5a69-4397-aa51-59b6ac5080df', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '066adc37-dd5d-46ad-a3f5-8a7d68b470bd');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('7c756151-8037-4ca9-bcfe-0248d0e37289', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '7b027d9a-8d4e-4650-8f21-14acd064a586');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('573bf616-4004-4d1e-967b-1139dab465e4', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '1dd05cfc-c7d1-4f9b-ac0e-bbc6252b9691');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('999864aa-c3b5-4505-972f-c6d6689c8d6a', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '004768d6-6f84-4f62-95f5-7115a413d371');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('fb243718-2045-48e2-a217-e0ddc6add00e', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', 'f690e6e1-036d-4681-90e4-e4acebf0bde0');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('82ba7a17-b07b-467e-8685-789bc5438d8f', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '2a27c13e-7326-41e1-bf2e-95dbffef3afa');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('3524575f-e54e-4485-b357-4fc71362b6fd', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '93add7a5-d2e4-4e57-b399-bbb542051eb2');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('a412a0ac-8ccf-4f60-b399-5ec8383416a6', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '9d40a156-6c6a-4510-8263-1977962204d7');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('88c405bf-49c2-4c31-ad62-74935e99daaa', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '4037d76d-c6bb-4e98-8f57-a408d0860639');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('219839ec-fa43-4915-a81e-1863b6e51809', '712a4dc7-3a51-4304-90a4-1fa643e14d05', 'd3a6ff3f-fbda-4670-a556-21f67944564e');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('7582986e-0456-4fdf-b27d-2bd69beef908', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '2d18c527-04f7-4bc5-881d-c5ec120b5a80');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('fa6a7a93-88a9-44d3-a8fc-1be9b8568324', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '2e5ae1a6-0598-4306-bc7b-4386057ad0b8');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('7684bfeb-16d0-467d-b54f-264ba2dd68de', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '21d9d1ac-0ae1-4ce6-bcbb-7b3c9b903d09');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('d42c47c1-ab15-4785-a57a-67c2c3bb9aa8', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '62bea087-74fb-4a27-97a5-86ed2f154956');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('54cd70d7-405f-4124-89af-d88bb9a4e383', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '81669a42-6616-4b4b-af2a-dd8aa0907b52');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('b74ab17b-299c-48a7-8da6-0644d5e39b26', '712a4dc7-3a51-4304-90a4-1fa643e14d05', 'db918a58-8e2b-4efe-b4b7-e8565ad21170');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('7e45ca45-cd1f-4c4f-af0c-b7dd768f3c91', '712a4dc7-3a51-4304-90a4-1fa643e14d05', 'df943bb2-f65b-413c-9659-5801742a9b0e');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('262390a2-d581-4620-9efb-ade1be40e1d8', '712a4dc7-3a51-4304-90a4-1fa643e14d05', 'ca017685-7a03-4677-93bd-06a0a1218c4a');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('6ac3b545-65e8-47d5-9a35-d6827e60f190', '712a4dc7-3a51-4304-90a4-1fa643e14d05', 'd3b99b1d-b22c-48ac-9fc2-0c92185f2488');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('d3e7d685-f17d-4da3-8d97-4dfd093f38b1', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '066adc37-dd5d-46ad-a3f5-8a7d68b470bd');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('bb2427ca-6bde-4f4e-857a-426fab6df4cd', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '7b027d9a-8d4e-4650-8f21-14acd064a586');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('bdf46046-8d80-4e5e-b9ff-15dea93f67af', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '1dd05cfc-c7d1-4f9b-ac0e-bbc6252b9691');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('c121351a-ef7b-4fc2-be60-81ea9411f4fa', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '004768d6-6f84-4f62-95f5-7115a413d371');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('272602f2-3e14-4a96-b84a-a273c90e98a1', '712a4dc7-3a51-4304-90a4-1fa643e14d05', 'f690e6e1-036d-4681-90e4-e4acebf0bde0');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('2581b0c7-7144-45c1-9b9c-0d22b0483a3d', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '2a27c13e-7326-41e1-bf2e-95dbffef3afa');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('36aef9d5-a006-450b-93b7-1d826b0ccd9a', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '93add7a5-d2e4-4e57-b399-bbb542051eb2');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('d59cb8b3-b04a-40f0-a791-3e4ca91f55c1', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '9d40a156-6c6a-4510-8263-1977962204d7');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('2e3411c8-ca66-4a47-89b6-dc4e2a4c3dd5', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '0821f890-d92d-4b1e-8c6c-1455726e5960');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('fc9522cb-5713-4c0d-b8d8-3bde90d5cd5f', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '3dab10ce-d5c6-4695-b644-1a17bd585d36');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('cb7d82ce-b9f6-42ff-b2a6-9d7b57e92b64', '712a4dc7-3a51-4304-90a4-1fa643e14d05', 'cdd13ec9-bd67-43c3-946a-266e10aefa10');
INSERT INTO `role_permissions` (`id`, `role_id`, `permission_id`) VALUES ('48b19893-26da-4890-989b-0d5831cf7284', '712a4dc7-3a51-4304-90a4-1fa643e14d05', '4037d76d-c6bb-4e98-8f57-a408d0860639');

-- Seed data for `sub_counties` (4 rows)
INSERT INTO `sub_counties` (`id`, `district_id`, `name`, `center_lat`, `center_lng`) VALUES ('9cf4c25c-eb6c-40b9-9fd2-60632f975e67', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'Bulembia Division (Kilembe)', 0.205, 30.015);
INSERT INTO `sub_counties` (`id`, `district_id`, `name`, `center_lat`, `center_lng`) VALUES ('c167ab93-e448-4cfe-9730-936c77f1099b', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'Kasese Central Division', 0.1833, 30.0833);
INSERT INTO `sub_counties` (`id`, `district_id`, `name`, `center_lat`, `center_lng`) VALUES ('24566e36-4b94-4b8b-92b2-dfa10068c617', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', 'Central Division (Fort Portal)', 0.671, 30.275);
INSERT INTO `sub_counties` (`id`, `district_id`, `name`, `center_lat`, `center_lng`) VALUES ('005bbb0e-2759-4451-af33-7aa600233267', 'bba8a100-b429-41f2-a9a6-24f66759de7f', 'Nyahuka & Bubukwanga', 0.708, 30.052);

-- Seed data for `communities` (6 rows)
INSERT INTO `communities` (`id`, `sub_county_id`, `name`, `lat`, `lng`, `estimated_households`, `primary_language`) VALUES ('351a8354-1b58-4d89-9c0d-1b0d1af870cc', '9cf4c25c-eb6c-40b9-9fd2-60632f975e67', 'Kilembe Valley Trading Centre', 0.2065, 30.012, 420, 'lhx');
INSERT INTO `communities` (`id`, `sub_county_id`, `name`, `lat`, `lng`, `estimated_households`, `primary_language`) VALUES ('141152b0-bf64-4e9d-8415-0b281e43c19c', '9cf4c25c-eb6c-40b9-9fd2-60632f975e67', 'Nyamwamba Bridge Crossing', 0.189, 30.072, 610, 'lhx');
INSERT INTO `communities` (`id`, `sub_county_id`, `name`, `lat`, `lng`, `estimated_households`, `primary_language`) VALUES ('ed15d3a9-1fcb-46eb-bf7f-afda9ebb917d', 'c167ab93-e448-4cfe-9730-936c77f1099b', 'Kasese Town Lower Ward', 0.1815, 30.0865, 950, 'lhx');
INSERT INTO `communities` (`id`, `sub_county_id`, `name`, `lat`, `lng`, `estimated_households`, `primary_language`) VALUES ('bf52729c-e671-46f4-87b5-cff56b446cad', '24566e36-4b94-4b8b-92b2-dfa10068c617', 'Mpanga Market Riverside', 0.6695, 30.2762, 540, 'ttj');
INSERT INTO `communities` (`id`, `sub_county_id`, `name`, `lat`, `lng`, `estimated_households`, `primary_language`) VALUES ('3fe01cad-45ab-4579-8855-6e36611cb94a', '24566e36-4b94-4b8b-92b2-dfa10068c617', 'Kisenyi Boda Corridor', 0.658, 30.268, 380, 'ttj');
INSERT INTO `communities` (`id`, `sub_county_id`, `name`, `lat`, `lng`, `estimated_households`, `primary_language`) VALUES ('6eaa757e-359a-475b-96cd-bd7fa52ced69', '005bbb0e-2759-4451-af33-7aa600233267', 'Bubukwanga Hillside', 0.704, 30.049, 310, 'lhx');

-- Seed data for `healthcare_facilities` (5 rows)
INSERT INTO `healthcare_facilities` (`id`, `district_id`, `organization_id`, `name`, `facility_type`, `lat`, `lng`, `address`, `contact_phone`, `contact_verified`, `availability_status`, `emergency_beds_available`, `ambulance_available`, `notes`, `is_simulated`, `updated_at`) VALUES ('8a53b5b7-304e-478b-b6f2-dabb20a5690e', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'bf8dbde1-cca7-481a-8e3f-71a38c9fb259', 'Kasese Referral Emergency Unit', 'hospital', 0.1838, 30.0885, 'Kasese Municipality, Rwenzori', NULL, 0, 'operational', 14, 1, 'Contact number pending official district verification.', 1, '2026-12-10 19:20:22');
INSERT INTO `healthcare_facilities` (`id`, `district_id`, `organization_id`, `name`, `facility_type`, `lat`, `lng`, `address`, `contact_phone`, `contact_verified`, `availability_status`, `emergency_beds_available`, `ambulance_available`, `notes`, `is_simulated`, `updated_at`) VALUES ('527af032-e50f-4aa8-945d-e260c86b1da8', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', NULL, 'Fort Portal Regional Referral Hospital', 'hospital', 0.6635, 30.2775, 'Buhinga, Fort Portal City', NULL, 0, 'operational', 22, 1, 'Contact number pending official verification.', 1, '2026-12-10 19:20:22');
INSERT INTO `healthcare_facilities` (`id`, `district_id`, `organization_id`, `name`, `facility_type`, `lat`, `lng`, `address`, `contact_phone`, `contact_verified`, `availability_status`, `emergency_beds_available`, `ambulance_available`, `notes`, `is_simulated`, `updated_at`) VALUES ('df43f1f6-0862-4153-aa3a-e3bd68fdb8fb', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', '073a5d68-a0e5-4590-aed4-5dbc9e466ed9', 'Fort Portal Central Traffic & Rescue Desk', 'police', 0.6722, 30.274, 'Fort Portal City Centre', NULL, 0, 'operational', NULL, 0, 'Traffic and rapid rescue coordination desk.', 1, '2026-12-10 19:20:22');
INSERT INTO `healthcare_facilities` (`id`, `district_id`, `organization_id`, `name`, `facility_type`, `lat`, `lng`, `address`, `contact_phone`, `contact_verified`, `availability_status`, `emergency_beds_available`, `ambulance_available`, `notes`, `is_simulated`, `updated_at`) VALUES ('ae1114a0-6da9-4cd4-b367-0bd85bcde33e', '69cdd07c-91c6-4661-aa9f-23788ca19697', '98d617d0-5ac0-4a22-b1e2-7d779a27c881', 'Kasese Red Cross Rapid Response Post', 'red_cross', 0.1865, 30.0812, 'Kasese Town Centre', NULL, 0, 'operational', NULL, 1, 'Rapid disaster response base.', 1, '2026-12-10 19:20:22');
INSERT INTO `healthcare_facilities` (`id`, `district_id`, `organization_id`, `name`, `facility_type`, `lat`, `lng`, `address`, `contact_phone`, `contact_verified`, `availability_status`, `emergency_beds_available`, `ambulance_available`, `notes`, `is_simulated`, `updated_at`) VALUES ('91eae6b3-48e5-460c-96ad-003f2aded891', 'bba8a100-b429-41f2-a9a6-24f66759de7f', NULL, 'Bundibugyo District Health Centre', 'health_centre', 0.7105, 30.0655, 'Bundibugyo Town', NULL, 0, 'limited', 6, 0, 'District emergency triage unit.', 1, '2026-12-10 19:20:22');

-- Seed data for `sensor_stations` (6 rows)
INSERT INTO `sensor_stations` (`id`, `code`, `name`, `station_type`, `sector`, `district_id`, `gateway_id`, `river_or_slope_name`, `lat`, `lng`, `elevation_m`, `status`, `thresholds`, `is_simulated`, `last_reading_at`, `created_at`, `deleted_at`) VALUES ('a7b268c9-7434-483c-829a-f8d4793bac4b', 'STN-NYAM-UP-01', 'Nyamwamba Upstream Gauge — Kilembe', 'flood', 'disaster_management', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'f455860f-ad8e-4066-b5e5-0bb4cc6f9715', 'River Nyamwamba', 0.212, 30.008, 1460.0, 'active', '{"moderate_m": 2.0, "high_m": 2.6, "critical_m": 3.4}', 1, '2026-12-10 19:17:22', '2026-12-10 19:20:22', NULL);
INSERT INTO `sensor_stations` (`id`, `code`, `name`, `station_type`, `sector`, `district_id`, `gateway_id`, `river_or_slope_name`, `lat`, `lng`, `elevation_m`, `status`, `thresholds`, `is_simulated`, `last_reading_at`, `created_at`, `deleted_at`) VALUES ('41de5118-9b99-422c-b0a7-bcf294e0ceb4', 'STN-NYAM-DN-02', 'Nyamwamba Downstream Bridge Gauge', 'flood', 'disaster_management', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'f455860f-ad8e-4066-b5e5-0bb4cc6f9715', 'River Nyamwamba', 0.1885, 30.0725, 1020.0, 'active', '{"moderate_m": 1.9, "high_m": 2.5, "critical_m": 3.2}', 1, '2026-12-10 19:17:22', '2026-12-10 19:20:22', NULL);
INSERT INTO `sensor_stations` (`id`, `code`, `name`, `station_type`, `sector`, `district_id`, `gateway_id`, `river_or_slope_name`, `lat`, `lng`, `elevation_m`, `status`, `thresholds`, `is_simulated`, `last_reading_at`, `created_at`, `deleted_at`) VALUES ('4ff81895-891d-4e6d-940e-296ca9cd1da1', 'STN-MPANGA-03', 'River Mpanga Bridge Station — Fort Portal', 'flood', 'disaster_management', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', 'ec7ac2a7-07e0-487f-9592-9b4b4233c43c', 'River Mpanga', 0.6688, 30.2758, 1510.0, 'active', '{"moderate_m": 1.8, "high_m": 2.4, "critical_m": 3.2}', 1, '2026-12-10 19:17:22', '2026-12-10 19:20:22', NULL);
INSERT INTO `sensor_stations` (`id`, `code`, `name`, `station_type`, `sector`, `district_id`, `gateway_id`, `river_or_slope_name`, `lat`, `lng`, `elevation_m`, `status`, `thresholds`, `is_simulated`, `last_reading_at`, `created_at`, `deleted_at`) VALUES ('01f81694-8a4d-432e-9c42-76b27bebe9f0', 'STN-SLOPE-BND-01', 'Bubukwanga Ridge Slope Station — Bundibugyo', 'landslide', 'disaster_management', 'bba8a100-b429-41f2-a9a6-24f66759de7f', 'ec7ac2a7-07e0-487f-9592-9b4b4233c43c', 'Bubukwanga Escarpment', 0.7042, 30.0495, 1380.0, 'active', '{"soil_moisture_high_pct": 68.0, "tilt_high_deg": 3.8}', 1, '2026-12-10 19:17:22', '2026-12-10 19:20:22', NULL);
INSERT INTO `sensor_stations` (`id`, `code`, `name`, `station_type`, `sector`, `district_id`, `gateway_id`, `river_or_slope_name`, `lat`, `lng`, `elevation_m`, `status`, `thresholds`, `is_simulated`, `last_reading_at`, `created_at`, `deleted_at`) VALUES ('cbaac36a-748f-4aec-8178-faaa19c4230c', 'STN-SLOPE-KSE-02', 'Kilembe Foothills Slope Monitor', 'landslide', 'disaster_management', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'f455860f-ad8e-4066-b5e5-0bb4cc6f9715', 'Rwenzori Eastern Slope', 0.219, 30.002, 1620.0, 'active', '{"soil_moisture_high_pct": 72.0, "tilt_high_deg": 4.5}', 1, '2026-12-10 19:17:22', '2026-12-10 19:20:22', NULL);
INSERT INTO `sensor_stations` (`id`, `code`, `name`, `station_type`, `sector`, `district_id`, `gateway_id`, `river_or_slope_name`, `lat`, `lng`, `elevation_m`, `status`, `thresholds`, `is_simulated`, `last_reading_at`, `created_at`, `deleted_at`) VALUES ('26b27aaa-eb92-40db-99c9-1186b10dabee', 'STN-AGRI-MMU-01', 'MMU Coffee & Cocoa Micro-Climate Node', 'agriculture', 'agriculture', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', 'ec7ac2a7-07e0-487f-9592-9b4b4233c43c', 'Fort Portal Experimental Plot', 0.654, 30.251, 1525.0, 'active', '{"soil_moisture_low_pct": 28.0, "humidity_blight_pct": 85.0}', 1, '2026-12-10 19:17:22', '2026-12-10 19:20:22', NULL);

-- Seed data for `users` (7 rows)
INSERT INTO `users` (`id`, `username`, `email`, `phone_number`, `password_hash`, `role_id`, `organization_id`, `is_active`, `is_phone_verified`, `is_seeded_account`, `last_login_at`, `created_at`, `updated_at`, `deleted_at`) VALUES ('052496e9-e6fd-42f8-b31c-dee225cf1ff9', 'community@earlyguard', 'community@earlyguard.org', '+256700100001', '$argon2id$v=19$m=65536,t=2,p=2$cvxrU6P4d5XHxiA5Axs8xg$z1UUctnzK/LO//HQqU1Rju69tUXC8hq35LJL98mFDaY', 'ed7c5177-02db-4075-9e71-49565b7c3237', NULL, 1, 1, 1, NULL, '2026-12-10 19:20:22', '2026-12-10 19:20:22', NULL);
INSERT INTO `users` (`id`, `username`, `email`, `phone_number`, `password_hash`, `role_id`, `organization_id`, `is_active`, `is_phone_verified`, `is_seeded_account`, `last_login_at`, `created_at`, `updated_at`, `deleted_at`) VALUES ('5b6c7b6d-a8e0-465f-a478-4c800690e33f', 'rider@earlyguard', 'rider@earlyguard.org', '+256700100002', '$argon2id$v=19$m=65536,t=2,p=2$jUPhFpn+B26dP7OX0QWHjw$SPsNDVrJbAEL5lSHlWPFtsTHLeM+oIvXC3R4kXtHpX0', '713a92e0-90ac-4e43-acce-27032f48356b', NULL, 1, 1, 1, NULL, '2026-12-10 19:20:22', '2026-12-10 19:20:22', NULL);
INSERT INTO `users` (`id`, `username`, `email`, `phone_number`, `password_hash`, `role_id`, `organization_id`, `is_active`, `is_phone_verified`, `is_seeded_account`, `last_login_at`, `created_at`, `updated_at`, `deleted_at`) VALUES ('78c82344-0f23-4812-8210-eea60ce69241', 'responder@earlyguard', 'responder@earlyguard.org', '+256700100003', '$argon2id$v=19$m=65536,t=2,p=2$Rq5VbANjmTKzIm583quS6w$EXqA3QZ5pAv0aKTQ2RgIw6ZUTjuJe8G5BvUvPlb6Z4A', 'b128a9ae-6fbf-4d46-be09-c237f617dd34', '98d617d0-5ac0-4a22-b1e2-7d779a27c881', 1, 1, 1, NULL, '2026-12-10 19:20:22', '2026-12-10 19:20:22', NULL);
INSERT INTO `users` (`id`, `username`, `email`, `phone_number`, `password_hash`, `role_id`, `organization_id`, `is_active`, `is_phone_verified`, `is_seeded_account`, `last_login_at`, `created_at`, `updated_at`, `deleted_at`) VALUES ('b205be38-0236-4d9b-999a-173e8711ff3a', 'hospital@earlyguard', 'hospital@earlyguard.org', '+256700100004', '$argon2id$v=19$m=65536,t=2,p=2$MetPeOgfTVJSGF9mZtB2/A$5SPa02B8uTXBKuahQBpqwcP9rdJi/6szMN69QGqnsnY', '5514c026-6e83-487b-9103-c55b635ce2f0', 'bf8dbde1-cca7-481a-8e3f-71a38c9fb259', 1, 1, 1, NULL, '2026-12-10 19:20:22', '2026-12-10 19:20:22', NULL);
INSERT INTO `users` (`id`, `username`, `email`, `phone_number`, `password_hash`, `role_id`, `organization_id`, `is_active`, `is_phone_verified`, `is_seeded_account`, `last_login_at`, `created_at`, `updated_at`, `deleted_at`) VALUES ('8bf7f7f5-0730-4ac4-ba9e-44cfbcba0d95', 'police@earlyguard', 'police@earlyguard.org', '+256700100005', '$argon2id$v=19$m=65536,t=2,p=2$cd2HmyNCNi7JszkRspeO3g$VNa0nwaqR9EcP3B/e+6jl69MEqCJyVdzwt5kicyDwpE', '9e9e1766-aacd-4802-bfa1-a69e37d396aa', '073a5d68-a0e5-4590-aed4-5dbc9e466ed9', 1, 1, 1, NULL, '2026-12-10 19:20:22', '2026-12-10 19:20:22', NULL);
INSERT INTO `users` (`id`, `username`, `email`, `phone_number`, `password_hash`, `role_id`, `organization_id`, `is_active`, `is_phone_verified`, `is_seeded_account`, `last_login_at`, `created_at`, `updated_at`, `deleted_at`) VALUES ('ff9bb9bf-c659-4ea5-8d0e-7aabf62277e2', 'district@earlyguard', 'district@earlyguard.org', '+256700100006', '$argon2id$v=19$m=65536,t=2,p=2$y3AyYlGFxMquSOfDSa9yyg$0WFo/xll/FxIf/aKkKReyivCfGllrR5bjz7nG1BC9fY', 'f01830a3-16c4-4e90-be6c-1107b5b982e8', '18e33fb4-c58b-4060-8e9a-d25db7707eec', 1, 1, 1, NULL, '2026-12-10 19:20:22', '2026-12-10 19:20:22', NULL);
INSERT INTO `users` (`id`, `username`, `email`, `phone_number`, `password_hash`, `role_id`, `organization_id`, `is_active`, `is_phone_verified`, `is_seeded_account`, `last_login_at`, `created_at`, `updated_at`, `deleted_at`) VALUES ('5e953895-c79c-4539-bd27-ba60e45dcc16', 'admin@earlyguard', 'admin@earlyguard.org', '+256700100007', '$argon2id$v=19$m=65536,t=2,p=2$zK0xJm2qOfBgsNd7spsWzQ$Fi9dEYFXvvqRW3MdXtplRuLWoFovYL6N/6jOEY4e2hs', '712a4dc7-3a51-4304-90a4-1fa643e14d05', NULL, 1, 1, 1, NULL, '2026-12-10 19:20:22', '2026-12-10 19:20:22', NULL);

-- Seed data for `emergency_alerts` (2 rows)
INSERT INTO `emergency_alerts` (`id`, `hazard_event_id`, `district_id`, `issued_by_user_id`, `issuing_authority`, `category`, `risk_level`, `title`, `message`, `instructions`, `translations`, `affected_locations`, `channels`, `channel_delivery_report`, `status`, `is_simulated`, `issued_at`, `expires_at`) VALUES ('db2c8036-45d3-4342-b735-2f3583068901', NULL, '69cdd07c-91c6-4661-aa9f-23788ca19697', 'ff9bb9bf-c659-4ea5-8d0e-7aabf62277e2', 'Kasese District Disaster Management', 'flood', 'moderate', 'River Nyamwamba Water Level Watch', 'Upstream river station reports rising water levels (2.18 m) with sustained rainfall. Residents near riverbanks should stay alert.', 'Keep emergency kit ready, monitor EarlyGuard updates, and review your route to the nearest evacuation centre.', '{"en": {"title": "River Nyamwamba Water Level Watch", "message": "Upstream river station reports rising water levels (2.18 m). Stay alert.", "instructions": "Keep emergency items ready and follow local evacuation routes."}, "ttj": {"title": "Okwetegereza Omugera Nyamwamba", "message": "Ekyoma nikyooleka amaazi gukweyongera (2.18 m). Mube begendereza.", "instructions": "Mutekanize ebintu by''okwehungiraho kandi muhulirize amakuru."}, "lhx": {"title": "Erilhangira Olhusi Nyamwamba", "message": "Ekyuma kikakanganaya amaghetsi akayongera (2.18 m). Mubye imunalhangire.", "instructions": "Mutegekanaye ebindu by''eribisama kandi mukwamaye enzira y''erihona."}}', '["Kilembe Valley Trading Centre", "Nyamwamba Bridge Crossing"]', '["push", "in_app"]', '{"push": "active", "in_app": "delivered"}', 'active', 1, '2026-12-10 18:55:22', '2026-12-11 01:20:22');
INSERT INTO `emergency_alerts` (`id`, `hazard_event_id`, `district_id`, `issued_by_user_id`, `issuing_authority`, `category`, `risk_level`, `title`, `message`, `instructions`, `translations`, `affected_locations`, `channels`, `channel_delivery_report`, `status`, `is_simulated`, `issued_at`, `expires_at`) VALUES ('90b0b165-a3a6-4701-908c-59f6b5ac6b51', NULL, 'bba8a100-b429-41f2-a9a6-24f66759de7f', 'ff9bb9bf-c659-4ea5-8d0e-7aabf62277e2', 'EarlyGuard Automated Early-Warning Engine', 'landslide', 'high', 'High Landslide Risk — Bubukwanga Hillside', 'Slope sensors report 73.4% soil saturation and 3.9° ground tilt. Residents below steep ridges are advised to prepare for evacuation.', 'Avoid steep escarpment trails and relocate vulnerable household members to Bundibugyo Safe Assembly Ground.', '{"en": {"title": "High Landslide Risk — Bubukwanga Hillside", "message": "Slope sensors report 73.4% soil moisture and 3.9 deg ground tilt.", "instructions": "Move away from steep slopes toward Bundibugyo Safe Assembly Ground."}, "ttj": {"title": "Akabi K''okugwa Kw''ensozi — Bubukwanga", "message": "Ebyoma nibyoleka itaka rinywire amaazi maingi (73.4%).", "instructions": "Muruge haihi n''ensozi ezicwamire mugende omu kiikaro eky''oburinzi."}, "lhx": {"title": "Obubi Bw''eritwika Ly''ekitwa — Bubukwanga", "message": "Ebyuma bikakanganaya ekitaka kyabiri tsama kutsibu (73.4%).", "instructions": "Mulhwe hakuhi n''ebitwa binene mughende oko mwanya w''eribisama."}}', '["Bubukwanga Hillside", "Nyahuka Access Road"]', '["push", "in_app", "siren"]', '{"push": "active", "in_app": "delivered", "siren": "edge_ready"}', 'active', 1, '2026-12-10 19:08:22', '2026-12-11 03:20:22');

-- Seed data for `emergency_contacts` (3 rows)
INSERT INTO `emergency_contacts` (`id`, `user_id`, `name`, `relationship_label`, `phone_number`, `notify_on_sos`, `notify_on_crash`, `created_at`) VALUES ('0e79ac37-b6a5-4fc3-9af7-86b89a9542d8', '5b6c7b6d-a8e0-465f-a478-4c800690e33f', 'Businge Mary', 'Spouse', '+256700199001', 1, 1, '2026-12-10 19:20:22');
INSERT INTO `emergency_contacts` (`id`, `user_id`, `name`, `relationship_label`, `phone_number`, `notify_on_sos`, `notify_on_crash`, `created_at`) VALUES ('5c35be5a-1213-45fa-a3d4-d07b553df3d0', '5b6c7b6d-a8e0-465f-a478-4c800690e33f', 'Fort Portal Stage Chairperson', 'SACCO Leader', '+256700199002', 1, 1, '2026-12-10 19:20:22');
INSERT INTO `emergency_contacts` (`id`, `user_id`, `name`, `relationship_label`, `phone_number`, `notify_on_sos`, `notify_on_crash`, `created_at`) VALUES ('64e61605-9eb3-429b-829a-84a8c1dab6a1', '052496e9-e6fd-42f8-b31c-dee225cf1ff9', 'Kato Joseph', 'Brother', '+256700199003', 1, 0, '2026-12-10 19:20:22');

-- Seed data for `hazard_predictions` (3 rows)
INSERT INTO `hazard_predictions` (`id`, `hazard_type`, `district_id`, `station_id`, `ai_model_id`, `location_name`, `lat`, `lng`, `risk_level`, `probability`, `confidence_low`, `confidence_high`, `forecast_horizon_hours`, `predicted_peak_value`, `predicted_peak_unit`, `threshold_crossing_eta_minutes`, `contributing_factors`, `affected_communities`, `model_type`, `data_source`, `data_freshness_status`, `conflict_detected`, `requires_human_verification`, `is_simulated`, `predicted_at`) VALUES ('efbd1998-1f2c-4d13-a16b-ce3ab818846a', 'flood', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'a7b268c9-7434-483c-829a-f8d4793bac4b', '804fc0ea-d7da-4907-b06c-1f914fda090a', 'River Nyamwamba — Kilembe to Kasese Town', 0.201, 30.042, 'moderate', 0.58, 0.45, 0.71, 3.0, 2.48, 'm', 135, '["Upstream river level rising (2.18 m)", "Sustained rain at 26.4 mm/h", "Steep Rwenzori catchment runoff"]', '["Kilembe Valley Trading Centre", "Nyamwamba Bridge Crossing", "Kasese Town Lower Ward"]', 'hybrid_physics_ml', 'simulated_nyamwamba_station', 'fresh', 0, 0, 1, '2026-12-10 19:20:22');
INSERT INTO `hazard_predictions` (`id`, `hazard_type`, `district_id`, `station_id`, `ai_model_id`, `location_name`, `lat`, `lng`, `risk_level`, `probability`, `confidence_low`, `confidence_high`, `forecast_horizon_hours`, `predicted_peak_value`, `predicted_peak_unit`, `threshold_crossing_eta_minutes`, `contributing_factors`, `affected_communities`, `model_type`, `data_source`, `data_freshness_status`, `conflict_detected`, `requires_human_verification`, `is_simulated`, `predicted_at`) VALUES ('43e4cd10-d6c6-4025-b6b5-974656f8321b', 'landslide', 'bba8a100-b429-41f2-a9a6-24f66759de7f', '01f81694-8a4d-432e-9c42-76b27bebe9f0', '4524cb82-0f16-44f7-9115-56213d571865', 'Bubukwanga Ridge Escarpment — Bundibugyo', 0.7042, 30.0495, 'high', 0.76, 0.63, 0.87, 4.0, 3.9, 'deg', NULL, '["Soil moisture saturated at 73.4% (>68% threshold)", "Ground tilt reached 3.9 deg", "Antecedent rainfall 28.0 mm/h"]', '["Bubukwanga Hillside", "Nyahuka Access Road"]', 'rule_based', 'simulated_slope_station', 'fresh', 0, 0, 1, '2026-12-10 19:20:22');
INSERT INTO `hazard_predictions` (`id`, `hazard_type`, `district_id`, `station_id`, `ai_model_id`, `location_name`, `lat`, `lng`, `risk_level`, `probability`, `confidence_low`, `confidence_high`, `forecast_horizon_hours`, `predicted_peak_value`, `predicted_peak_unit`, `threshold_crossing_eta_minutes`, `contributing_factors`, `affected_communities`, `model_type`, `data_source`, `data_freshness_status`, `conflict_detected`, `requires_human_verification`, `is_simulated`, `predicted_at`) VALUES ('4905c983-3667-431a-ba58-ae20e19bcd82', 'flood', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', '4ff81895-891d-4e6d-940e-296ca9cd1da1', '804fc0ea-d7da-4907-b06c-1f914fda090a', 'River Mpanga — Fort Portal City', 0.6688, 30.2758, 'low', 0.16, 0.09, 0.25, 3.0, 1.32, 'm', NULL, '["Normal baseflow (1.24 m)", "Light rainfall (4.2 mm/h)"]', '["Mpanga Market Riverside"]', 'hybrid_physics_ml', 'simulated_mpanga_station', 'fresh', 0, 0, 1, '2026-12-10 19:20:22');

-- Seed data for `incident_reports` (2 rows)
INSERT INTO `incident_reports` (`id`, `reporter_user_id`, `district_id`, `category`, `severity`, `title`, `description`, `lat`, `lng`, `location_label`, `photo_url`, `moderation_status`, `duplicate_of_id`, `moderated_by_user_id`, `moderation_notes`, `client_mutation_id`, `is_simulated`, `created_at`, `updated_at`) VALUES ('79214e8f-1d06-4b57-90af-e70afb02ea3f', '052496e9-e6fd-42f8-b31c-dee225cf1ff9', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'flooding', 'high', 'River Nyamwamba approaching riverbank near Kilembe Bridge', 'Water level has risen close to bridge decking following upstream rainfall in the Rwenzori catchment.', 0.2055, 30.0135, 'Kilembe Bridge, Kasese', NULL, 'verified', NULL, NULL, NULL, NULL, 1, '2026-12-10 18:45:22', '2026-12-10 19:20:22');
INSERT INTO `incident_reports` (`id`, `reporter_user_id`, `district_id`, `category`, `severity`, `title`, `description`, `lat`, `lng`, `location_label`, `photo_url`, `moderation_status`, `duplicate_of_id`, `moderated_by_user_id`, `moderation_notes`, `client_mutation_id`, `is_simulated`, `created_at`, `updated_at`) VALUES ('11d5e4ab-f271-45dd-99f7-62d15b74fd01', '5b6c7b6d-a8e0-465f-a478-4c800690e33f', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', 'road_accident', 'high', 'Motorcycle skid & collision risk reported at Rwimi bend', 'Two boda-bodas skidded on the wet curve along Fort Portal–Kasese Highway; riders advised to slow down.', 0.3918, 30.2045, 'Rwimi Curve, Fort Portal–Kasese Road', NULL, 'pending', NULL, NULL, NULL, NULL, 1, '2026-12-10 19:02:22', '2026-12-10 19:20:22');

-- Seed data for `motorcycle_profiles` (1 rows)
INSERT INTO `motorcycle_profiles` (`id`, `user_id`, `plate_number`, `make_model`, `color`, `sacco_stage`, `crash_device_id`, `crash_device_status`, `crash_detection_enabled`, `cancel_window_seconds`, `updated_at`) VALUES ('f2591839-f9d0-4024-a811-84b5895410fc', '5b6c7b6d-a8e0-465f-a478-4c800690e33f', 'UFD 418K', 'Bajaj Boxer BM150', 'Red', 'Fort Portal – Kasese Road Stage', 'EG-IMU-01', 'simulated', 1, 30, '2026-12-10 19:20:22');

-- Seed data for `responders` (1 rows)
INSERT INTO `responders` (`id`, `user_id`, `organization_id`, `district_id`, `responder_type`, `call_sign`, `availability_status`, `current_lat`, `current_lng`, `is_simulated`, `updated_at`) VALUES ('6cd47ae7-b4cd-403e-a4a3-5daf2d4a6c9e', '78c82344-0f23-4812-8210-eea60ce69241', '98d617d0-5ac0-4a22-b1e2-7d779a27c881', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'red_cross', 'RWENZORI-RESCUE-01', 'available', 0.1865, 30.0812, 1, '2026-12-10 19:20:22');

-- Seed data for `sensors` (15 rows)
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('bb26cf72-038d-467b-9f9d-0c3dd5227c47', 'a7b268c9-7434-483c-829a-f8d4793bac4b', 'river_level', 'm', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('895c4b93-3e96-45c6-9262-309bcc8930b5', 'a7b268c9-7434-483c-829a-f8d4793bac4b', 'rainfall', 'mm/h', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('b9d870b5-18cc-42ba-aa75-39b40875a627', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', 'river_level', 'm', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('7f53187b-1534-4f27-8e4a-8c98fafe2b4a', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', 'rainfall', 'mm/h', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('024853f6-1a8b-4b02-9df1-b9fb0e6be793', '4ff81895-891d-4e6d-940e-296ca9cd1da1', 'river_level', 'm', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('cea3378c-d563-4c6f-bf0f-ddfd1f4535c2', '4ff81895-891d-4e6d-940e-296ca9cd1da1', 'rainfall', 'mm/h', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('bd571628-b8c6-47ac-9538-d8ca94d40db6', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'soil_moisture', '%', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('ec283a5a-7b15-4115-97de-ab33dd3e6770', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'ground_tilt', 'deg', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('53a6349e-d572-4819-9936-fc52f7891f3b', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'rainfall', 'mm/h', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('3ba6aa3b-eee1-4fd1-a993-404a3ccce5ff', 'cbaac36a-748f-4aec-8178-faaa19c4230c', 'soil_moisture', '%', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('41b54810-2f71-4c2f-9e86-014b9c65887a', 'cbaac36a-748f-4aec-8178-faaa19c4230c', 'ground_tilt', 'deg', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('58f5b1c3-8ca4-47bf-8413-2622e4d80fac', 'cbaac36a-748f-4aec-8178-faaa19c4230c', 'rainfall', 'mm/h', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('e02706d8-b024-43ae-adfb-afe305af7dec', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'soil_moisture', '%', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('d1243212-2a65-43b6-a5e6-d5b2e384f3cb', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'temperature', 'C', 0.0, 'active', 1);
INSERT INTO `sensors` (`id`, `station_id`, `sensor_type`, `unit`, `calibration_offset`, `status`, `is_simulated`) VALUES ('16ad5633-80e7-4906-91bb-7e7635e7ad38', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'humidity', '%', 0.0, 'active', 1);

-- Seed data for `user_profiles` (7 rows)
INSERT INTO `user_profiles` (`id`, `user_id`, `full_name`, `preferred_language`, `country_code`, `timezone_name`, `measurement_units`, `district_id`, `community_name`, `home_lat`, `home_lng`, `location_consent_at`, `privacy_consent_at`, `high_contrast_mode`, `updated_at`) VALUES ('5452f989-67fe-4a36-b761-bad8f438b988', '052496e9-e6fd-42f8-b31c-dee225cf1ff9', 'Kato Grace', 'lhx', 'UG', 'Africa/Kampala', 'metric', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'Kilembe Valley', 0.1833, 30.0833, '2026-12-10 19:20:22', '2026-12-10 19:20:22', 0, '2026-12-10 19:20:22');
INSERT INTO `user_profiles` (`id`, `user_id`, `full_name`, `preferred_language`, `country_code`, `timezone_name`, `measurement_units`, `district_id`, `community_name`, `home_lat`, `home_lng`, `location_consent_at`, `privacy_consent_at`, `high_contrast_mode`, `updated_at`) VALUES ('d32dd342-0191-4591-a396-fe0a49967e19', '5b6c7b6d-a8e0-465f-a478-4c800690e33f', 'Businge Robert', 'ttj', 'UG', 'Africa/Kampala', 'metric', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', 'Fort Portal Main Stage', 0.671, 30.275, '2026-12-10 19:20:22', '2026-12-10 19:20:22', 0, '2026-12-10 19:20:22');
INSERT INTO `user_profiles` (`id`, `user_id`, `full_name`, `preferred_language`, `country_code`, `timezone_name`, `measurement_units`, `district_id`, `community_name`, `home_lat`, `home_lng`, `location_consent_at`, `privacy_consent_at`, `high_contrast_mode`, `updated_at`) VALUES ('b038de5a-474d-4245-8095-8be9dec24e80', '78c82344-0f23-4812-8210-eea60ce69241', 'Ahebwa Samuel', 'en', 'UG', 'Africa/Kampala', 'metric', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'Kasese Response Base', 0.1833, 30.0833, '2026-12-10 19:20:22', '2026-12-10 19:20:22', 0, '2026-12-10 19:20:22');
INSERT INTO `user_profiles` (`id`, `user_id`, `full_name`, `preferred_language`, `country_code`, `timezone_name`, `measurement_units`, `district_id`, `community_name`, `home_lat`, `home_lng`, `location_consent_at`, `privacy_consent_at`, `high_contrast_mode`, `updated_at`) VALUES ('02aac958-655f-4679-9a53-537948f21c6f', 'b205be38-0236-4d9b-999a-173e8711ff3a', 'Dr. Biira Joan', 'en', 'UG', 'Africa/Kampala', 'metric', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'Kasese Emergency Unit', 0.1833, 30.0833, '2026-12-10 19:20:22', '2026-12-10 19:20:22', 0, '2026-12-10 19:20:22');
INSERT INTO `user_profiles` (`id`, `user_id`, `full_name`, `preferred_language`, `country_code`, `timezone_name`, `measurement_units`, `district_id`, `community_name`, `home_lat`, `home_lng`, `location_consent_at`, `privacy_consent_at`, `high_contrast_mode`, `updated_at`) VALUES ('651d97fd-2205-494d-97df-e83148477bbb', '8bf7f7f5-0730-4ac4-ba9e-44cfbcba0d95', 'Insp. Mugisa Patrick', 'en', 'UG', 'Africa/Kampala', 'metric', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', 'Fort Portal Traffic HQ', 0.671, 30.275, '2026-12-10 19:20:22', '2026-12-10 19:20:22', 0, '2026-12-10 19:20:22');
INSERT INTO `user_profiles` (`id`, `user_id`, `full_name`, `preferred_language`, `country_code`, `timezone_name`, `measurement_units`, `district_id`, `community_name`, `home_lat`, `home_lng`, `location_consent_at`, `privacy_consent_at`, `high_contrast_mode`, `updated_at`) VALUES ('ebfdcf7a-ef19-40a8-b0a1-15a87e512c38', 'ff9bb9bf-c659-4ea5-8d0e-7aabf62277e2', 'Nyakato Sarah', 'ttj', 'UG', 'Africa/Kampala', 'metric', '69cdd07c-91c6-4661-aa9f-23788ca19697', 'Kasese District HQ', 0.1833, 30.0833, '2026-12-10 19:20:22', '2026-12-10 19:20:22', 0, '2026-12-10 19:20:22');
INSERT INTO `user_profiles` (`id`, `user_id`, `full_name`, `preferred_language`, `country_code`, `timezone_name`, `measurement_units`, `district_id`, `community_name`, `home_lat`, `home_lng`, `location_consent_at`, `privacy_consent_at`, `high_contrast_mode`, `updated_at`) VALUES ('5d89377d-06be-4876-a4c7-21f129130c1c', '5e953895-c79c-4539-bd27-ba60e45dcc16', 'Tumwine Nathan', 'en', 'UG', 'Africa/Kampala', 'metric', '8024ddc2-6b9d-41cd-a5d4-4b1f4e7d9752', 'Rwenzori Operations Centre', 0.671, 30.275, '2026-12-10 19:20:22', '2026-12-10 19:20:22', 0, '2026-12-10 19:20:22');

-- Seed data for `sensor_readings` (90 rows)
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('4eed4fc9-f3c1-4664-8d9f-24a48ddfcb32', 'a7b268c9-7434-483c-829a-f8d4793bac4b', 'bb26cf72-038d-467b-9f9d-0c3dd5227c47', 'river_level', 1.55, 'm', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('190e46c5-7b97-4cad-964e-199d3e8671d4', 'a7b268c9-7434-483c-829a-f8d4793bac4b', 'bb26cf72-038d-467b-9f9d-0c3dd5227c47', 'river_level', 1.62, 'm', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('752578d3-fb23-42c3-8807-ddd8e453da56', 'a7b268c9-7434-483c-829a-f8d4793bac4b', 'bb26cf72-038d-467b-9f9d-0c3dd5227c47', 'river_level', 1.71, 'm', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('7aedc3a6-a31c-4c44-a89c-be97eb8d2553', 'a7b268c9-7434-483c-829a-f8d4793bac4b', 'bb26cf72-038d-467b-9f9d-0c3dd5227c47', 'river_level', 1.85, 'm', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('132bfd0c-a425-450d-8b37-2752ccd6ec2c', 'a7b268c9-7434-483c-829a-f8d4793bac4b', 'bb26cf72-038d-467b-9f9d-0c3dd5227c47', 'river_level', 1.98, 'm', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('8dd70fd5-6d82-4aeb-9ae2-10fce3f2d817', 'a7b268c9-7434-483c-829a-f8d4793bac4b', 'bb26cf72-038d-467b-9f9d-0c3dd5227c47', 'river_level', 2.18, 'm', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('264871ae-b583-4d0e-a577-2ca96e9435b7', 'a7b268c9-7434-483c-829a-f8d4793bac4b', '895c4b93-3e96-45c6-9262-309bcc8930b5', 'rainfall', 6.2, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('2eb7abde-8e8a-4ddf-93b5-157c6b365dad', 'a7b268c9-7434-483c-829a-f8d4793bac4b', '895c4b93-3e96-45c6-9262-309bcc8930b5', 'rainfall', 9.4, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('4abcbf11-b502-4b57-87c9-84ce996b7dc8', 'a7b268c9-7434-483c-829a-f8d4793bac4b', '895c4b93-3e96-45c6-9262-309bcc8930b5', 'rainfall', 14.0, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('07afe0e5-437b-4a57-85cc-265e7cfe5e74', 'a7b268c9-7434-483c-829a-f8d4793bac4b', '895c4b93-3e96-45c6-9262-309bcc8930b5', 'rainfall', 18.5, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('65bd735a-0240-4485-81f6-ba8cc9626d79', 'a7b268c9-7434-483c-829a-f8d4793bac4b', '895c4b93-3e96-45c6-9262-309bcc8930b5', 'rainfall', 22.0, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('07e9d055-1e4b-4769-ba00-b1001092ad0b', 'a7b268c9-7434-483c-829a-f8d4793bac4b', '895c4b93-3e96-45c6-9262-309bcc8930b5', 'rainfall', 26.4, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-up-01', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('1f1e7376-47d9-4f76-937a-bb40e9643035', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', 'b9d870b5-18cc-42ba-aa75-39b40875a627', 'river_level', 1.3, 'm', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('079d341e-a985-4489-b371-d52357684ebb', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', 'b9d870b5-18cc-42ba-aa75-39b40875a627', 'river_level', 1.35, 'm', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('bc20a2d1-b042-46e2-b6a3-72e65bcbaa13', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', 'b9d870b5-18cc-42ba-aa75-39b40875a627', 'river_level', 1.42, 'm', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('c1633867-846f-41d9-be18-7b3491215c2c', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', 'b9d870b5-18cc-42ba-aa75-39b40875a627', 'river_level', 1.5, 'm', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('926dfe79-94bb-48d4-8198-364f1bfd1489', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', 'b9d870b5-18cc-42ba-aa75-39b40875a627', 'river_level', 1.64, 'm', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('a112444b-66c0-4d1a-bd88-46adf4b158be', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', 'b9d870b5-18cc-42ba-aa75-39b40875a627', 'river_level', 1.78, 'm', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('08cd1689-0cc7-43f9-b0bb-fcbf13aa4e6e', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', '7f53187b-1534-4f27-8e4a-8c98fafe2b4a', 'rainfall', 4.1, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('9041cb24-ec59-4e2e-b38d-7115825621b5', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', '7f53187b-1534-4f27-8e4a-8c98fafe2b4a', 'rainfall', 6.8, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('2854f0f8-b3d8-486a-acd9-a22a74005cd2', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', '7f53187b-1534-4f27-8e4a-8c98fafe2b4a', 'rainfall', 10.2, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('d3b72b26-2683-409e-97d2-f019466d5686', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', '7f53187b-1534-4f27-8e4a-8c98fafe2b4a', 'rainfall', 12.5, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('d6e4fdee-3a16-4e35-a547-05cc41905ab8', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', '7f53187b-1534-4f27-8e4a-8c98fafe2b4a', 'rainfall', 15.8, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('a88a6caa-53fc-48d1-9932-25314bee3796', '41de5118-9b99-422c-b0a7-bcf294e0ceb4', '7f53187b-1534-4f27-8e4a-8c98fafe2b4a', 'rainfall', 19.0, 'mm/h', 'simulated', 1, 'simulated_stn-nyam-dn-02', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('d90ea8ce-cb77-45f7-82cb-7734354c847d', '4ff81895-891d-4e6d-940e-296ca9cd1da1', '024853f6-1a8b-4b02-9df1-b9fb0e6be793', 'river_level', 1.1, 'm', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('7728790f-5de6-42df-a528-e55427908c2c', '4ff81895-891d-4e6d-940e-296ca9cd1da1', '024853f6-1a8b-4b02-9df1-b9fb0e6be793', 'river_level', 1.12, 'm', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('e90f901b-349b-451b-89b6-bdfa63e95c8e', '4ff81895-891d-4e6d-940e-296ca9cd1da1', '024853f6-1a8b-4b02-9df1-b9fb0e6be793', 'river_level', 1.15, 'm', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('7dca39f4-59d5-433c-995d-c7c02d73a505', '4ff81895-891d-4e6d-940e-296ca9cd1da1', '024853f6-1a8b-4b02-9df1-b9fb0e6be793', 'river_level', 1.18, 'm', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('e023abbf-a5ab-440a-be5d-32b71ddce01c', '4ff81895-891d-4e6d-940e-296ca9cd1da1', '024853f6-1a8b-4b02-9df1-b9fb0e6be793', 'river_level', 1.21, 'm', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('dcfe5da4-b80b-4925-b1bf-76771efc1802', '4ff81895-891d-4e6d-940e-296ca9cd1da1', '024853f6-1a8b-4b02-9df1-b9fb0e6be793', 'river_level', 1.24, 'm', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('b21223f2-7484-46a4-af08-f24cf3b27088', '4ff81895-891d-4e6d-940e-296ca9cd1da1', 'cea3378c-d563-4c6f-bf0f-ddfd1f4535c2', 'rainfall', 2.0, 'mm/h', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('0f080df9-5073-4adf-9ba2-bd999d0e69cd', '4ff81895-891d-4e6d-940e-296ca9cd1da1', 'cea3378c-d563-4c6f-bf0f-ddfd1f4535c2', 'rainfall', 2.5, 'mm/h', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('1bc5dfc9-30f6-42c6-9603-bc479a4ab76b', '4ff81895-891d-4e6d-940e-296ca9cd1da1', 'cea3378c-d563-4c6f-bf0f-ddfd1f4535c2', 'rainfall', 3.1, 'mm/h', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('3145e38d-d118-4b58-9ee9-1c956b5d0910', '4ff81895-891d-4e6d-940e-296ca9cd1da1', 'cea3378c-d563-4c6f-bf0f-ddfd1f4535c2', 'rainfall', 4.0, 'mm/h', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('a66d97ec-83a8-4f4a-bf58-be0f41d67e70', '4ff81895-891d-4e6d-940e-296ca9cd1da1', 'cea3378c-d563-4c6f-bf0f-ddfd1f4535c2', 'rainfall', 3.8, 'mm/h', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('999d47dc-c365-49f0-a610-6fcdf8a07298', '4ff81895-891d-4e6d-940e-296ca9cd1da1', 'cea3378c-d563-4c6f-bf0f-ddfd1f4535c2', 'rainfall', 4.2, 'mm/h', 'simulated', 1, 'simulated_stn-mpanga-03', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('2bde448d-370c-4f2d-9967-957628a248dd', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'bd571628-b8c6-47ac-9538-d8ca94d40db6', 'soil_moisture', 58.0, '%', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('d1cf9e2f-dad5-4536-ba2a-3dabca03dd7d', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'bd571628-b8c6-47ac-9538-d8ca94d40db6', 'soil_moisture', 61.5, '%', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('666e9135-caca-443d-808b-64afe85871c0', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'bd571628-b8c6-47ac-9538-d8ca94d40db6', 'soil_moisture', 64.0, '%', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('570822a4-f9da-464f-ac6e-70de6e32ac8e', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'bd571628-b8c6-47ac-9538-d8ca94d40db6', 'soil_moisture', 67.2, '%', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('b798e913-36f3-480f-87d9-f42121441905', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'bd571628-b8c6-47ac-9538-d8ca94d40db6', 'soil_moisture', 70.5, '%', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('972f58c0-00c8-41da-ba77-41719ccd2f99', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'bd571628-b8c6-47ac-9538-d8ca94d40db6', 'soil_moisture', 73.4, '%', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('9d6dd551-d4c9-437a-89c3-1088fe8eeef4', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'ec283a5a-7b15-4115-97de-ab33dd3e6770', 'ground_tilt', 1.2, 'deg', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('692b3660-8c4c-455b-bf90-8be329faa478', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'ec283a5a-7b15-4115-97de-ab33dd3e6770', 'ground_tilt', 1.5, 'deg', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('ead8253d-2f72-49c4-baf7-dd2d2afd3eed', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'ec283a5a-7b15-4115-97de-ab33dd3e6770', 'ground_tilt', 1.9, 'deg', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('d646e492-2913-4495-b9ae-72ed93d84798', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'ec283a5a-7b15-4115-97de-ab33dd3e6770', 'ground_tilt', 2.4, 'deg', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('742e6230-3049-4666-a558-84ea36ae10bf', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'ec283a5a-7b15-4115-97de-ab33dd3e6770', 'ground_tilt', 3.1, 'deg', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('4bd5f3fd-f07a-4677-9503-2dbb7c1d16f7', '01f81694-8a4d-432e-9c42-76b27bebe9f0', 'ec283a5a-7b15-4115-97de-ab33dd3e6770', 'ground_tilt', 3.9, 'deg', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('dfb3a555-50e4-437e-b971-730d03cc9709', '01f81694-8a4d-432e-9c42-76b27bebe9f0', '53a6349e-d572-4819-9936-fc52f7891f3b', 'rainfall', 11.0, 'mm/h', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('da5f1140-e628-41e0-8db7-31dbd30ae1e2', '01f81694-8a4d-432e-9c42-76b27bebe9f0', '53a6349e-d572-4819-9936-fc52f7891f3b', 'rainfall', 14.5, 'mm/h', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('4f427025-69f2-4b4a-a9a0-4fd98f4f06d1', '01f81694-8a4d-432e-9c42-76b27bebe9f0', '53a6349e-d572-4819-9936-fc52f7891f3b', 'rainfall', 17.0, 'mm/h', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('9e1e92dd-9041-48d4-a240-c959526d57e9', '01f81694-8a4d-432e-9c42-76b27bebe9f0', '53a6349e-d572-4819-9936-fc52f7891f3b', 'rainfall', 21.0, 'mm/h', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('3d32cb5d-66a9-45d7-bbf4-fbf936e05c2f', '01f81694-8a4d-432e-9c42-76b27bebe9f0', '53a6349e-d572-4819-9936-fc52f7891f3b', 'rainfall', 24.5, 'mm/h', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('ac2ca53f-b394-47b7-bf31-5989a173f1ff', '01f81694-8a4d-432e-9c42-76b27bebe9f0', '53a6349e-d572-4819-9936-fc52f7891f3b', 'rainfall', 28.0, 'mm/h', 'simulated', 1, 'simulated_stn-slope-bnd-01', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('1f9e3efc-50bb-43b0-97c2-6e6b266c34b5', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '3ba6aa3b-eee1-4fd1-a993-404a3ccce5ff', 'soil_moisture', 49.0, '%', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('ea0a8223-5061-4ff4-ac38-b40791116d92', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '3ba6aa3b-eee1-4fd1-a993-404a3ccce5ff', 'soil_moisture', 51.0, '%', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('8829d6c0-c634-410c-a060-a24dbd41964d', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '3ba6aa3b-eee1-4fd1-a993-404a3ccce5ff', 'soil_moisture', 53.5, '%', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('be270f0a-aac4-4ab4-b83f-608d1a404a5d', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '3ba6aa3b-eee1-4fd1-a993-404a3ccce5ff', 'soil_moisture', 55.0, '%', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('d1e5e34c-8338-4513-932d-d6c5f5933d93', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '3ba6aa3b-eee1-4fd1-a993-404a3ccce5ff', 'soil_moisture', 57.2, '%', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('63db6ea4-6187-4772-8bc0-d546b609f81f', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '3ba6aa3b-eee1-4fd1-a993-404a3ccce5ff', 'soil_moisture', 59.8, '%', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('9a39f015-c0f9-4059-a57a-50b52314f35f', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '41b54810-2f71-4c2f-9e86-014b9c65887a', 'ground_tilt', 0.8, 'deg', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('b0840736-9d56-4151-8471-d9c67a73012a', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '41b54810-2f71-4c2f-9e86-014b9c65887a', 'ground_tilt', 0.9, 'deg', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('7eed78da-5905-4679-9759-be82a924899c', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '41b54810-2f71-4c2f-9e86-014b9c65887a', 'ground_tilt', 1.0, 'deg', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('5b8de8ad-55c2-403f-a7db-33261a11ed74', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '41b54810-2f71-4c2f-9e86-014b9c65887a', 'ground_tilt', 1.1, 'deg', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('86ed5237-3906-4a65-be4a-0ca23abe0ae1', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '41b54810-2f71-4c2f-9e86-014b9c65887a', 'ground_tilt', 1.3, 'deg', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('c1d9d998-d630-4c14-af2a-b96be2f2b781', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '41b54810-2f71-4c2f-9e86-014b9c65887a', 'ground_tilt', 1.5, 'deg', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('16b77b5d-ad12-4cc7-9172-e3a2baa76a3e', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '58f5b1c3-8ca4-47bf-8413-2622e4d80fac', 'rainfall', 5.0, 'mm/h', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('92619495-b270-4345-828a-77c2f5717769', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '58f5b1c3-8ca4-47bf-8413-2622e4d80fac', 'rainfall', 7.5, 'mm/h', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('645d6173-da8e-4670-8101-d2e4b03996bc', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '58f5b1c3-8ca4-47bf-8413-2622e4d80fac', 'rainfall', 10.0, 'mm/h', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('d3778fa0-eea6-4787-ab15-44faaa4d9089', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '58f5b1c3-8ca4-47bf-8413-2622e4d80fac', 'rainfall', 12.0, 'mm/h', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('a3774402-0bd4-4bce-a889-1232dea4e9c0', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '58f5b1c3-8ca4-47bf-8413-2622e4d80fac', 'rainfall', 14.0, 'mm/h', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('164443a4-ef3b-496c-89a7-f0c9a28d3861', 'cbaac36a-748f-4aec-8178-faaa19c4230c', '58f5b1c3-8ca4-47bf-8413-2622e4d80fac', 'rainfall', 16.5, 'mm/h', 'simulated', 1, 'simulated_stn-slope-kse-02', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('8c612035-ab90-451e-98e0-52de4b924e84', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'e02706d8-b024-43ae-adfb-afe305af7dec', 'soil_moisture', 44.0, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('cd26d2ac-9cae-48ba-93a8-b08afa70da9d', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'e02706d8-b024-43ae-adfb-afe305af7dec', 'soil_moisture', 45.2, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('f063ebd8-6fb7-496e-abf5-c48eaa0b2eca', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'e02706d8-b024-43ae-adfb-afe305af7dec', 'soil_moisture', 46.1, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('9624e6ca-fb6b-4c76-82d3-2084b2739f07', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'e02706d8-b024-43ae-adfb-afe305af7dec', 'soil_moisture', 45.8, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('85cee2d9-fd4a-48d4-ba14-144264d63d89', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'e02706d8-b024-43ae-adfb-afe305af7dec', 'soil_moisture', 47.0, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('c7c77814-34e5-48aa-9052-a8b26e283283', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'e02706d8-b024-43ae-adfb-afe305af7dec', 'soil_moisture', 48.2, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('9bbdd570-9d5e-4b95-94b6-bc07651f1d9d', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'd1243212-2a65-43b6-a5e6-d5b2e384f3cb', 'temperature', 21.5, 'C', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('8ff14a34-1051-4410-9bd5-4a8a9a7e9746', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'd1243212-2a65-43b6-a5e6-d5b2e384f3cb', 'temperature', 22.0, 'C', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('8191fe9f-603d-4695-89a0-3f467828ef5d', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'd1243212-2a65-43b6-a5e6-d5b2e384f3cb', 'temperature', 23.1, 'C', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('25a9ef25-5dc4-4137-91bf-7c849080d05c', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'd1243212-2a65-43b6-a5e6-d5b2e384f3cb', 'temperature', 22.8, 'C', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('405b85f6-f5cf-49e8-9676-05eb7bb7bdb7', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'd1243212-2a65-43b6-a5e6-d5b2e384f3cb', 'temperature', 21.9, 'C', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('14648b40-af92-4f6c-bd4e-dc2e652ecdb2', '26b27aaa-eb92-40db-99c9-1186b10dabee', 'd1243212-2a65-43b6-a5e6-d5b2e384f3cb', 'temperature', 21.2, 'C', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 19:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('f87a8f04-d2d7-4451-81d0-6ef8b7ba781a', '26b27aaa-eb92-40db-99c9-1186b10dabee', '16ad5633-80e7-4906-91bb-7e7635e7ad38', 'humidity', 74.0, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 17:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('0a3f2018-6bac-46f2-80b8-ffa4ecb68d9e', '26b27aaa-eb92-40db-99c9-1186b10dabee', '16ad5633-80e7-4906-91bb-7e7635e7ad38', 'humidity', 76.0, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:05:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('f0d6c07d-e45f-41a3-9743-4c211b62a716', '26b27aaa-eb92-40db-99c9-1186b10dabee', '16ad5633-80e7-4906-91bb-7e7635e7ad38', 'humidity', 78.5, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:20:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('be4b25e4-7a9d-46ad-99c4-bb8ca2e8103b', '26b27aaa-eb92-40db-99c9-1186b10dabee', '16ad5633-80e7-4906-91bb-7e7635e7ad38', 'humidity', 80.0, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:35:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('faef8aa3-c640-446f-9ee0-f19261c57567', '26b27aaa-eb92-40db-99c9-1186b10dabee', '16ad5633-80e7-4906-91bb-7e7635e7ad38', 'humidity', 81.2, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 18:50:22');
INSERT INTO `sensor_readings` (`id`, `station_id`, `sensor_id`, `metric`, `value`, `unit`, `quality_flag`, `is_simulated`, `data_source`, `recorded_at`) VALUES ('e4363f89-0edb-46ee-bd5b-54fbd23254fa', '26b27aaa-eb92-40db-99c9-1186b10dabee', '16ad5633-80e7-4906-91bb-7e7635e7ad38', 'humidity', 82.0, '%', 'simulated', 1, 'simulated_stn-agri-mmu-01', '2026-12-10 19:05:22');

SET FOREIGN_KEY_CHECKS = 1;
