CREATE DATABASE IF NOT EXISTS birt_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'birt_test'@'%' IDENTIFIED BY 'SyntheticTestOnly_742';
ALTER USER 'birt_test'@'%' IDENTIFIED BY 'SyntheticTestOnly_742';
GRANT SELECT ON birt_test.* TO 'birt_test'@'%';
USE birt_test;
DROP TABLE IF EXISTS sessions;
DROP TABLE IF EXISTS users_tenants;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS BIRT_CUSTOMERS;
CREATE TABLE users (
  id BIGINT PRIMARY KEY,
  user_tenant_id BIGINT NULL,
  uuid_hash VARCHAR(255) NOT NULL,
  inactive TINYINT NOT NULL DEFAULT 0,
  deleted_at TIMESTAMP NULL
);
CREATE TABLE users_tenants (
  user_id BIGINT NOT NULL,
  user_tenant_id BIGINT NOT NULL,
  deleted_at TIMESTAMP NULL,
  PRIMARY KEY(user_id,user_tenant_id)
);
CREATE TABLE sessions (
  id VARCHAR(255) PRIMARY KEY,
  user_id BIGINT NULL,
  last_activity INT NOT NULL
);
CREATE TABLE BIRT_CUSTOMERS (
  CUSTOMERNUMBER INT NOT NULL,
  CUSTOMERNAME VARCHAR(80),
  CONTACTLASTNAME VARCHAR(30),
  CONTACTFIRSTNAME VARCHAR(30),
  PHONE VARCHAR(20),
  ADDRESSLINE1 VARCHAR(60),
  ADDRESSLINE2 VARCHAR(60),
  CITY VARCHAR(40),
  STATE VARCHAR(10),
  POSTALCODE VARCHAR(12),
  COUNTRY VARCHAR(40),
  SALESREPEMPLOYEENUMBER INT,
  CREDITLIMIT DOUBLE,
  PRIMARY KEY (CUSTOMERNUMBER)
);
INSERT INTO users(id,user_tenant_id,uuid_hash) VALUES
  (10,10,'tenant-hash-synthetic'),
  (20,10,'user-hash-synthetic'),
  (21,10,'other-user-hash-synthetic'),
  (30,30,'other-tenant-hash-synthetic');
INSERT INTO users_tenants(user_id,user_tenant_id) VALUES (20,10),(21,10);
INSERT INTO sessions(id,user_id,last_activity) VALUES
  ('valid-session-synthetic',20,UNIX_TIMESTAMP()),
  ('expired-session-synthetic',20,UNIX_TIMESTAMP()-9000),
  ('other-session-synthetic',21,UNIX_TIMESTAMP());
INSERT INTO BIRT_CUSTOMERS VALUES (130,'SYNTHETIC JNDI REPORT','DOE','JANE','555-0100','1 TEST WAY','','TEST CITY','TS','00000','TESTLAND',1,1000.0);
