import sqlite3
import os

DATABASE = 'trip_database.db'

def init_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # Enables access by column name
    cursor = conn.cursor()

    # 1. USERS TABLE
    # Stores authentication, profile, and roles
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            state TEXT NOT NULL,
            district TEXT NOT NULL,
            security_question TEXT NOT NULL,
            security_answer TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS daily_itinerary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id INTEGER,
            day_number INTEGER,
            hotel_name TEXT,
            breakfast_item TEXT,
            breakfast_res TEXT,
            lunch_item TEXT,
            lunch_res TEXT,
            dinner_item TEXT,
            dinner_res TEXT,
            FOREIGN KEY (booking_id) REFERENCES bookings (id)
        )
    ''')

    # 2. BOOKINGS TABLE
    # Re-structured to match the 3-page wizard and remove old columns like 'duration' or 'food_type'
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            
            -- Page 1: Trip Basics
            category TEXT,
            trip_type TEXT,
            state TEXT,
            locations TEXT,
            dates TEXT,
            duration_type TEXT,        -- Replaces old 'duration' column
            num_days INTEGER DEFAULT 1,
            stay_needed TEXT DEFAULT 'No',
            
            -- Page 2: Vehicle Selection
            vehicle_pref TEXT,
            total_seats INTEGER,
            
            -- Page 3: Travelers & Dietary Needs
            food_needed TEXT DEFAULT 'No',
            veg_count INTEGER DEFAULT 0,
            nonveg_count INTEGER DEFAULT 0,
            
            -- Admin Assignment Fields
            status TEXT DEFAULT 'Pending',
            transport TEXT,         
            assigned_hotel TEXT,
            total_cost REAL,           -- Essential for earnings calculation
            
            -- Detailed Itinerary (3 Meals & 3 Restaurants)
            food_breakfast TEXT, food_lunch TEXT, food_dinner TEXT,
            res_breakfast TEXT, res_lunch TEXT, res_dinner TEXT,
            
            cancel_reason TEXT,
            feedback TEXT,
            rating INTEGER,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Add these to your database.py script
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS packages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pack_type TEXT, -- 'Food', 'Trip', or 'Stay'
            name TEXT,
            description TEXT,
            price_per_pax REAL
        )
    ''')

    # Dream Project Table for EMI tracking
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS dream_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            destination TEXT,
            total_estimate REAL,
            emi_months INTEGER,
            monthly_installment REAL,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # 3. FLEET TABLE
    # Stores vehicle inventory and driver contacts for Admin Management
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fleet (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_type TEXT NOT NULL,      -- Bus, Mini-bus, Plane, etc.
            vehicle_name TEXT NOT NULL,
            vehicle_place TEXT NOT NULL,
            seats INTEGER NOT NULL,
            driver_name TEXT NOT NULL,
            driver_phone TEXT NOT NULL,
            cost_per_km REAL NOT NULL,       -- Used for auto-cost calculation
            status TEXT DEFAULT 'Available'
        )
    ''')

    # --- UNIQUE ADMIN INITIALIZATION ---
    # username: admin | password: admin123
    try:
        cursor.execute("""
            INSERT INTO users (name, email, phone, username, password, state, district, security_question, security_answer, role) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", 
            ('System Administrator', 'admin@tripgo.com', '0000000000', 'admin', 'admin123', 'HQ', 'AdminZone', 'None', 'None', 'admin')
        )
        print("Success: Unique Admin account initialized.")
    except sqlite3.IntegrityError:
        print("Note: Admin account already exists.")

    conn.commit()
    conn.close()
    print("Database sync complete. All columns matched to code.")

if __name__ == "__main__":
    init_db()