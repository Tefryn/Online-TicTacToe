CREATE DATABASE IF NOT EXISTS tictactoeapp;

USE tictactoeapp;


DROP TABLE IF EXISTS users;


CREATE TABLE users
(
    userid          int not null AUTO_INCREMENT,
    connectionid    varchar(255) not null UNIQUE,
    status          varchar(255) not null,  -- searching, playing, finished, error...
    opponentid      int,
    PRIMARY KEY (userid)
);

ALTER TABLE users AUTO_INCREMENT = 80001;  -- starting value


--
-- creating user accounts for database access:
--
-- ref: https://dev.mysql.com/doc/refman/8.0/en/create-user.html
--


-- probably should have made new users, but I'm lazy...
DROP USER IF EXISTS 'benfordapp-read-only';
DROP USER IF EXISTS 'benfordapp-read-write';


CREATE USER 'benfordapp-read-only' IDENTIFIED BY 'abc123!!';
CREATE USER 'benfordapp-read-write' IDENTIFIED BY 'def456!!';


GRANT SELECT, SHOW VIEW ON tictactoeapp.* 
      TO 'benfordapp-read-only';
GRANT SELECT, SHOW VIEW, INSERT, UPDATE, DELETE, DROP, CREATE, ALTER ON tictactoeapp.* 
      TO 'benfordapp-read-write';
      
FLUSH PRIVILEGES;


--
-- done
--
