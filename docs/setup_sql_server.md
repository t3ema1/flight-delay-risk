# SQL Server setup (Windows)

Installing these needs administrator rights, so you run the installers yourself.

## 1. SQL Server 2025 Express (free)
1. Go to https://www.microsoft.com/en-us/sql-server/sql-server-downloads → **Express** → *Download now*.
2. Run the installer and choose **Custom** (not Basic, so you can keep data off C:).
   - *Media location:* `D:\SQLServerMedia`
3. In the setup wizard choose **New SQL Server standalone installation**, accept the license, and keep the defaults until you reach:
   - **Instance Configuration:** Named instance = `SQLEXPRESS`
   - **Database Engine Configuration → Server Configuration:** *Windows authentication mode*. Your user should be listed as administrator (click *Add Current User* if not).
   - **Database Engine Configuration → Data Directories:** *Data root directory* = `D:\SQLData`
4. Finish the install (about 10 minutes).

## 2. Microsoft ODBC Driver 18 for SQL Server
Python connects through this driver. Download the x64 installer from
https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server and install it with the defaults.

## 3. VS Code extension (to browse the database inside VS Code)
```powershell
code --install-extension ms-mssql.mssql
```
Connect with server `localhost\SQLEXPRESS`, Windows authentication, *Trust server certificate* = yes.

## 4. Check the connection
```powershell
.venv\Scripts\python scripts\check_db_connection.py
```
The first time it succeeds, it creates the `FlightRisk` database (`sql/00_create_database.sql`).
