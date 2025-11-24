# Database Schema Documentation

This document describes the complete database schema for the AutoSherpa application.

## Database: PostgreSQL

The application uses PostgreSQL with asyncpg for async database operations.

---

## Tables

### 1. `cars` Table

Stores information about available used cars.

```sql
CREATE TABLE cars (
    id SERIAL PRIMARY KEY,
    brand VARCHAR(100),                    -- Car brand (e.g., "Hyundai", "Maruti")
    model VARCHAR(100),                     -- Car model (e.g., "Creta", "Alto")
    variant VARCHAR(100),                   -- Car variant (e.g., "SX", "VXi")
    type VARCHAR(50),                       -- Car type: SUV, Sedan, Hatchback, etc.
    year INTEGER,                           -- Manufacturing year
    fuel_type VARCHAR(50),                  -- Petrol, Diesel, Electric, CNG, Hybrid
    transmission VARCHAR(50),               -- Manual, Automatic, CVT, AMT
    mileage INTEGER,                        -- Odometer reading in kilometers
    price DECIMAL(12, 2),                   -- Price in Indian Rupees
    color VARCHAR(50),                       -- Car color
    engine_cc INTEGER,                      -- Engine displacement in CC
    power_bhp INTEGER,                      -- Engine power in BHP
    seats INTEGER,                          -- Number of seats
    description TEXT,                       -- Additional description
    registration_number VARCHAR(20),        -- Vehicle registration number
    status VARCHAR(20) DEFAULT 'available'  -- available, sold, reserved, etc.
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_cars_brand ON cars(brand);
CREATE INDEX IF NOT EXISTS idx_cars_type ON cars(type);
CREATE INDEX IF NOT EXISTS idx_cars_price ON cars(price);
CREATE INDEX IF NOT EXISTS idx_cars_status ON cars(status);
```

**Python Model**: `Car` dataclass in `database.py`

---

### 2. `test_drive_bookings` Table

Stores test drive booking information.

```sql
CREATE TABLE test_drive_bookings (
    id SERIAL PRIMARY KEY,
    confirmation_id VARCHAR(50) UNIQUE,    -- Format: TD{timestamp}{random}
    customer_name VARCHAR(200) NOT NULL,    -- Customer's name
    customer_phone VARCHAR(20) NOT NULL,    -- Customer's phone number
    vehicle_id VARCHAR(50),                 -- Car ID (stored as string)
    car_name VARCHAR(200),                  -- Full car name (brand + model + variant)
    booking_date DATE NOT NULL,             -- Date of test drive (YYYY-MM-DD)
    time_slot VARCHAR(50) NOT NULL,         -- Time slot (e.g., "10:00 AM - 12:00 PM")
    customer_email VARCHAR(200),            -- Customer's email (optional)
    location VARCHAR(50) NOT NULL,           -- "showroom" or "home"
    status VARCHAR(20) DEFAULT 'confirmed', -- confirmed, completed, cancelled, no_show
    notes TEXT,                             -- Additional notes (e.g., "Has DL: true")
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

**Fields Used in Code**:
- `confirmation_id`: Auto-generated as `TD{timestamp}{random_suffix}`
- `customer_name`: From `user_name` parameter
- `customer_phone`: From `phone_number` parameter
- `vehicle_id`: Car ID converted to string
- `car_name`: Constructed from brand + model + variant
- `booking_date`: Date object (defaults to tomorrow if not provided)
- `time_slot`: Time slot string (defaults to "10:00 AM - 12:00 PM")
- `location`: "showroom" or "home"
- `status`: Always set to 'confirmed' on creation
- `notes`: Contains DL information ("Has DL: true" or "No DL provided")

**Python Method**: `create_test_drive_booking()` in `CarDatabase` class

---

### 3. `service_bookings` Table

Stores vehicle service booking information.

```sql
CREATE TABLE service_bookings (
    id SERIAL PRIMARY KEY,
    customer_name VARCHAR(200) NOT NULL,
    customer_phone VARCHAR(20) NOT NULL,
    vehicle_make VARCHAR(100),              -- Car brand
    vehicle_model VARCHAR(100),            -- Car model
    vehicle_year INTEGER,                   -- Manufacturing year
    registration_number VARCHAR(20),        -- Vehicle registration number
    service_type VARCHAR(100),               -- Regular Service, Major Service, Accident Repair, etc.
    status VARCHAR(20) DEFAULT 'confirmed', -- confirmed, completed, cancelled
    notes TEXT,                             -- Additional vehicle/service information
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

**Note**: If `service_bookings` table doesn't exist, the system falls back to using `test_drive_bookings` table with:
- `confirmation_id`: Format `SB{timestamp}{random_suffix}`
- `car_name`: "{make} {model}" or "Service Booking"
- `location`: "service_booking"
- `notes`: Contains vehicle info and service type

**Python Method**: `create_service_booking()` in `CarDatabase` class

---

## Database Connection

**Connection String**: Stored in `DATABASE_URL` environment variable

**Format**: `postgresql://user:password@host:port/database`

**Connection Pool**: Uses asyncpg connection pool for async operations

---

## Database Operations

### CarDatabase Class Methods

#### Connection Management
- `connect()` - Create database connection pool
- `close()` - Close all connections
- `init_schema()` - Initialize/verify schema (creates indexes if needed)

#### Car Operations
- `get_available_brands()` - Get distinct brands from cars table
- `get_available_car_types()` - Get distinct car types from cars table
- `count_cars(brand, car_type, min_price, max_price)` - Count cars matching criteria
- `search_cars(brand, car_type, min_price, max_price, limit)` - Search cars with filters
- `get_car_by_id(car_id)` - Get single car by ID

#### Booking Operations
- `create_test_drive_booking(user_name, phone_number, car_id, has_dl, location_type, booking_date, time_slot, customer_email)` - Create test drive booking
- `create_service_booking(customer_name, phone_number, make, model, year, registration_number, service_type)` - Create service booking

---

## Data Flow

### Test Drive Booking Flow
1. User selects a car
2. Provides name, phone, DL status, location preference
3. `create_test_drive_booking()` is called
4. Booking is inserted into `test_drive_bookings` table
5. Returns booking ID

### Service Booking Flow
1. User provides vehicle details and service type
2. `create_service_booking()` is called
3. Booking is inserted into `service_bookings` table (or `test_drive_bookings` as fallback)
4. Returns booking ID

---

## Notes

1. **Table Names**: The code checks for both `cars` and `used_cars` tables (fallback)
2. **Status Values**: 
   - Cars: `available`, `sold`, `reserved`
   - Bookings: `confirmed`, `completed`, `cancelled`, `no_show`
3. **Indexes**: Created automatically on brand, type, price, and status columns
4. **Timestamps**: Uses PostgreSQL `NOW()` function for `created_at` and `updated_at`
5. **ID Generation**: Uses SERIAL (auto-increment) for primary keys

---

## Example Queries

### Get all available SUVs under 10 lakh
```sql
SELECT * FROM cars 
WHERE type = 'SUV' 
  AND price <= 1000000 
  AND status = 'available'
ORDER BY price ASC
LIMIT 10;
```

### Get recent test drive bookings
```sql
SELECT * FROM test_drive_bookings 
ORDER BY created_at DESC 
LIMIT 10;
```

### Count bookings by status
```sql
SELECT status, COUNT(*) 
FROM test_drive_bookings 
GROUP BY status;
```

---

## Environment Variables

Required environment variable:
- `DATABASE_URL` - PostgreSQL connection string

Example:
```
DATABASE_URL=postgresql://user:password@localhost:5432/autosherpa
```

