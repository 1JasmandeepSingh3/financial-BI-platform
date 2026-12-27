-- Run once as the MySQL root user. Safe to run again.
-- Do not type your real password in this file: it is committed to git.
-- Set it afterwards with ALTER USER, as shown at the bottom.

CREATE DATABASE IF NOT EXISTS finance_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

CREATE USER IF NOT EXISTS 'finance_user'@'localhost' IDENTIFIED BY 'CHANGE_ME';

GRANT ALL PRIVILEGES ON finance_db.* TO 'finance_user'@'localhost';

-- Next, type this in the mysql prompt with your own password:
--   ALTER USER 'finance_user'@'localhost' IDENTIFIED BY 'your_password';
