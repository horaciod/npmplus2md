-- NPMplus SQLite Database Schema
-- Exported from db_backup.sqlite (structure only, no data)

CREATE TABLE `access_list` (`id` integer not null primary key autoincrement, `created_on` datetime not null, `modified_on` datetime not null, `owner_user_id` integer not null, `is_deleted` integer not null default '0', `name` varchar(255) not null, `meta` json not null, "satisfy_any" integer not null default '0', `pass_auth` integer not null default '1');

CREATE TABLE `access_list_auth` (`id` integer not null primary key autoincrement, `created_on` datetime not null, `modified_on` datetime not null, `access_list_id` integer not null, `username` varchar(255) not null, `password` varchar(255) not null, `meta` json not null);

CREATE TABLE `access_list_client` (`id` integer not null primary key autoincrement, `created_on` datetime not null, `modified_on` datetime not null, `access_list_id` integer not null, `address` varchar(255) not null, `directive` varchar(255) not null, `meta` json not null);

CREATE TABLE `audit_log` (`id` integer not null primary key autoincrement, `created_on` datetime not null, `modified_on` datetime not null, `user_id` integer not null, `object_type` varchar(255) not null default '', `object_id` integer not null default '0', `action` varchar(255) not null, `meta` json not null);

CREATE TABLE `auth` (`id` integer not null primary key autoincrement, `created_on` datetime not null, `modified_on` datetime not null, `user_id` integer not null, `type` varchar(30) not null, `secret` varchar(255) not null, `meta` json not null, `is_deleted` integer not null default '0');

CREATE TABLE `certificate` (`id` integer not null primary key autoincrement, `created_on` datetime not null, `modified_on` datetime not null, `owner_user_id` integer not null, `is_deleted` integer not null default '0', `provider` varchar(255) not null, `nice_name` varchar(255) not null default '', `domain_names` json not null, `expires_on` datetime not null, `meta` json not null);

CREATE TABLE `dead_host` (`id` integer not null primary key autoincrement, `created_on` datetime not null, `modified_on` datetime not null, `owner_user_id` integer not null, `is_deleted` integer not null default '0', `domain_names` json not null, `certificate_id` integer not null default '0', `ssl_forced` integer not null default '0', `advanced_config` text not null default '', `meta` json not null, `http2_support` integer not null default '0', `enabled` integer not null default '1', `hsts_enabled` integer not null default '0', `hsts_subdomains` integer not null default '0', `npmplus_http3_support` integer not null default '0');

CREATE TABLE `knex_migrations` (`id` integer not null primary key autoincrement, `name` varchar(255), `batch` integer, `migration_time` datetime);

CREATE TABLE `knex_migrations_lock` (`index` integer not null primary key autoincrement, `is_locked` integer);

CREATE TABLE `migrations` (`id` integer not null primary key autoincrement, `name` varchar(255), `batch` integer, `migration_time` datetime);

CREATE TABLE `migrations_lock` (`index` integer not null primary key autoincrement, `is_locked` integer);

CREATE TABLE "npmplus_proxy_host_access_list" (`proxy_host_id` integer NOT NULL, `access_list_id` integer NOT NULL, PRIMARY KEY (`proxy_host_id`, `access_list_id`));

CREATE TABLE "proxy_host" (`id` integer PRIMARY KEY AUTOINCREMENT NOT NULL, `created_on` datetime NOT NULL, `modified_on` datetime NOT NULL, `owner_user_id` integer NOT NULL, `is_deleted` integer NOT NULL DEFAULT '0', `domain_names` json NOT NULL, `forward_host` varchar(255) NOT NULL, `forward_port` integer, `access_list_id` integer NOT NULL DEFAULT '0', `certificate_id` integer NOT NULL DEFAULT '0', `ssl_forced` integer NOT NULL DEFAULT '0', `caching_enabled` integer NOT NULL DEFAULT '0', `block_exploits` integer NOT NULL DEFAULT '0', `advanced_config` text NOT NULL DEFAULT '', `meta` json NOT NULL, `allow_websocket_upgrade` integer NOT NULL DEFAULT '0', `http2_support` integer NOT NULL DEFAULT '0', `forward_scheme` varchar(255) NOT NULL DEFAULT 'http', `enabled` integer NOT NULL DEFAULT '1', `locations` json, `hsts_enabled` integer NOT NULL DEFAULT '0', `hsts_subdomains` integer NOT NULL DEFAULT '0', `trust_forwarded_proto` tinyint NOT NULL DEFAULT '0', `npmplus_proxy_request_buffering` integer NOT NULL DEFAULT '0', `npmplus_proxy_response_buffering` integer NOT NULL DEFAULT '0', `npmplus_noindex` integer NOT NULL DEFAULT '0', `npmplus_x_frame_options` varchar(255) NOT NULL DEFAULT 'SAMEORIGIN', `npmplus_auth_request` varchar(255) NOT NULL DEFAULT 'none', `npmplus_http3_support` integer NOT NULL DEFAULT '0', `npmplus_crowdsec_appsec` integer NOT NULL DEFAULT '0', `npmplus_upstream_compression` integer NOT NULL DEFAULT '0', `npmplus_fancyindex` integer NOT NULL DEFAULT '0', `npmplus_location_config` text NOT NULL DEFAULT '', `npmplus_access_list_ids` json NULL, `npmplus_access_list_type` varchar(255) NOT NULL DEFAULT 'public', `npmplus_auth_request_upstream` varchar(255) NOT NULL DEFAULT '', `npmplus_disable_uri_sanitisation` integer NOT NULL DEFAULT '0', `npmplus_spoof_host_header` integer NOT NULL DEFAULT '0');

CREATE TABLE "redirection_host" (`id` integer PRIMARY KEY AUTOINCREMENT NOT NULL, `created_on` datetime NOT NULL, `modified_on` datetime NOT NULL, `owner_user_id` integer NOT NULL, `is_deleted` integer NOT NULL DEFAULT '0', `domain_names` json NOT NULL, `forward_domain_name` varchar(255) NOT NULL, `preserve_path` integer NOT NULL DEFAULT '0', `certificate_id` integer NOT NULL DEFAULT '0', `ssl_forced` integer NOT NULL DEFAULT '0', `block_exploits` integer NOT NULL DEFAULT '0', `advanced_config` text NOT NULL DEFAULT '', `meta` json NOT NULL, `http2_support` integer NOT NULL DEFAULT '0', `enabled` integer NOT NULL DEFAULT '1', `hsts_enabled` integer NOT NULL DEFAULT '0', `hsts_subdomains` integer NOT NULL DEFAULT '0', `forward_scheme` varchar(255) NOT NULL DEFAULT '$scheme', `forward_http_code` integer NOT NULL DEFAULT '302', `npmplus_http3_support` integer NOT NULL DEFAULT '0');

CREATE TABLE `setting` (`id` varchar(255) not null, `name` varchar(100) not null, `description` varchar(255) not null, `value` varchar(255) not null, `meta` json not null, primary key (`id`));

CREATE TABLE "stream" (`id` integer PRIMARY KEY AUTOINCREMENT NOT NULL, `created_on` datetime NOT NULL, `modified_on` datetime NOT NULL, `owner_user_id` integer NOT NULL, `is_deleted` integer NOT NULL DEFAULT '0', `incoming_port` varchar(11) NOT NULL, `forwarding_host` varchar(255) NOT NULL, `forwarding_port` varchar(12), `tcp_forwarding` integer NOT NULL DEFAULT '0', `udp_forwarding` integer NOT NULL DEFAULT '0', `meta` json NOT NULL, `enabled` integer NOT NULL DEFAULT '1', `certificate_id` integer NOT NULL DEFAULT '0', "npmplus_proxy_protocol_forwarding" integer not null default '0', "npmplus_proxy_tls" integer not null default '0', `npmplus_description` varchar(255) null, `npmplus_advanced_config` text not null default '');

CREATE TABLE `user` (`id` integer not null primary key autoincrement, `created_on` datetime not null, `modified_on` datetime not null, `is_deleted` integer not null default '0', `is_disabled` integer not null default '0', `email` varchar(255) not null, `name` varchar(255) not null, `nickname` varchar(255) not null, `avatar` varchar(255) not null, `roles` json not null);

CREATE TABLE `user_permission` (`id` integer not null primary key autoincrement, `created_on` datetime not null, `modified_on` datetime not null, `user_id` integer not null, `visibility` varchar(255) not null, `proxy_hosts` varchar(255) not null, `redirection_hosts` varchar(255) not null, `dead_hosts` varchar(255) not null, `streams` varchar(255) not null, `access_lists` varchar(255) not null, `certificates` varchar(255) not null);

CREATE UNIQUE INDEX `user_permission_user_id_unique` on `user_permission` (`user_id`);
