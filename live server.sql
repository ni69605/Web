Use sacstrsx_24071141;
CREATE TABLE users(
    id INT PRIMARY KEY AUTO_INCREMENT,
    fullname VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    username VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role ENUM('admin','user') DEFAULT 'user',
    status TINYINT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
select * from users;
UPDATE users
SET role = 'admin'
WHERE id = 1;

create table hotel(
	hotelid int primary key auto_increment,
    hotelname varchar(100) not null,
    location varchar(200) not null
);

insert into hotel(hotelname,location)
values('Aberdeen World Hotel','Aberdeen'),
('Belfast World Hotel','Belfast'),
('Birmingham World Hotel','Birmingham'),
('Bournemouth World Hotel','Bournemouth'),
('Bristol World Hotel','Bristol'),
('Cardiff World Hotel','Cardiff'),
('Edinburgh World Hotel','Edinburgh'),
('Glasgow World Hotel','Glasgow'),
('Kent World Hotel','Kent'),
('London World Hotel','London'),
('Manchester World Hotel','Manchester'),
('Newcastle World Hotel','Newcastle'),
('Norwich World Hotel','Norwich'),
('Nottingham World Hotel','Nottingham'),
('Oxford World Hotel','Oxford'),
('Plymouth World Hotel','Plymouth'),
('Swansea World Hotel','Swansea');

create table hotel_rooms (
    roomid INT PRIMARY KEY AUTO_INCREMENT,
    location VARCHAR(100) NOT NULL,
    room_type VARCHAR(50) NOT NULL,
    room_image VARCHAR(500),
    description TEXT,
    occupancy VARCHAR(20),
    normal_price DECIMAL(10,2) NOT NULL,
    peak_price decimal(10,2) not null,
    no_of_rooms INT NOT NULL DEFAULT 0,
    status ENUM('Available', 'Unavailable') DEFAULT 'Available',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_location (location),
    INDEX idx_status (status)
);
select * from hotel_rooms;

-- Insert hotel_rooms data for all locations with corrected room counts

-- Aberdeen World Hotel (Aberdeen) - 90 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Aberdeen', 'Standard', 'standard_aberdeen.jpg', 'Comfortable and affordable single room with essential amenities for solo travelers.', '1 Guest', 70.00, 140.00, 27),
('Aberdeen', 'Double', 'double_aberdeen.jpg', 'Spacious room with queen-size bed, ideal for couples or business travelers.', '2 Guests', 84.00, 168.00, 45),
('Aberdeen', 'Family', 'family_aberdeen.jpg', 'Perfect for families with extra space, two double beds and additional seating area.', '4 Guests', 105.00, 210.00, 18);

-- Belfast World Hotel (Belfast) - 80 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Belfast', 'Standard', 'standard_belfast.jpg', 'Cozy single room with modern comforts and convenient access to hotel facilities.', '1 Guest', 70.00, 130.00, 24),
('Belfast', 'Double', 'double_belfast.jpg', 'Contemporary double room featuring comfortable bedding and work desk.', '2 Guests', 84.00, 156.00, 40),
('Belfast', 'Family', 'family_belfast.jpg', 'Family-friendly accommodation with ample space and child-friendly amenities.', '4 Guests', 105.00, 195.00, 16);

-- Birmingham World Hotel (Birmingham) - 110 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Birmingham', 'Standard', 'standard_birmingham.jpg', 'Efficiently designed single room with premium bedding and modern bathroom.', '1 Guest', 75.00, 150.00, 33),
('Birmingham', 'Double', 'double_birmingham.jpg', 'Luxurious double room with city views and premium entertainment system.', '2 Guests', 90.00, 180.00, 55),
('Birmingham', 'Family', 'family_birmingham.jpg', 'Spacious family suite with separate living area and kitchenette facilities.', '4 Guests', 112.50, 225.00, 22);

-- Bournemouth World Hotel (Bournemouth) - 90 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Bournemouth', 'Standard', 'standard_bournemouth.jpg', 'Charming single room with coastal-inspired decor and peaceful atmosphere.', '1 Guest', 70.00, 130.00, 27),
('Bournemouth', 'Double', 'double_bournemouth.jpg', 'Romantic double room with sea view and premium bathroom amenities.', '2 Guests', 84.00, 156.00, 45),
('Bournemouth', 'Family', 'family_bournemouth.jpg', 'Beach-themed family room with bunk beds and entertainment for children.', '4 Guests', 105.00, 195.00, 18);

-- Bristol World Hotel (Bristol) - 100 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Bristol', 'Standard', 'standard_bristol.jpg', 'Modern single room with smart TV and high-speed internet for tech-savvy travelers.', '1 Guest', 70.00, 140.00, 30),
('Bristol', 'Double', 'double_bristol.jpg', 'Elegant double room with premium bedding and city center views.', '2 Guests', 84.00, 168.00, 50),
('Bristol', 'Family', 'family_bristol.jpg', 'Multi-level family room with sleeping arrangements for both adults and children.', '4 Guests', 105.00, 210.00, 20);

-- Cardiff World Hotel (Cardiff) - 90 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Cardiff', 'Standard', 'standard_cardiff.jpg', 'Compact and comfortable single room with ergonomic workspace.', '1 Guest', 70.00, 130.00, 27),
('Cardiff', 'Double', 'double_cardiff.jpg', 'Stylish double room with signature bedding and marble bathroom.', '2 Guests', 84.00, 156.00, 45),
('Cardiff', 'Family', 'family_cardiff.jpg', 'Cardiff-themed family room with local artwork and comfortable family space.', '4 Guests', 105.00, 195.00, 18);

-- Edinburgh World Hotel (Edinburgh) - 120 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Edinburgh', 'Standard', 'standard_edinburgh.jpg', 'Historic-inspired single room with modern comforts and castle views.', '1 Guest', 80.00, 160.00, 36),
('Edinburgh', 'Double', 'double_edinburgh.jpg', 'Luxury double room with Scottish decor and premium amenities.', '2 Guests', 96.00, 192.00, 60),
('Edinburgh', 'Family', 'family_edinburgh.jpg', 'Castle-view family room with traditional decor and modern family amenities.', '4 Guests', 120.00, 240.00, 24);

-- Glasgow World Hotel (Glasgow) - 140 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Glasgow', 'Standard', 'standard_glasgow.jpg', 'Urban single room with industrial-chic design and premium amenities.', '1 Guest', 75.00, 150.00, 42),
('Glasgow', 'Double', 'double_glasgow.jpg', 'Contemporary double room with city skyline views and luxury bathroom.', '2 Guests', 90.00, 180.00, 70),
('Glasgow', 'Family', 'family_glasgow.jpg', 'Modern family suite with separate bedrooms and family entertainment center.', '4 Guests', 112.50, 225.00, 28);

-- London World Hotel (London) - 160 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('London', 'Standard', 'standard_london.jpg', 'Central London single room with premium amenities and excellent transport links.', '1 Guest', 100.00, 200.00, 48),
('London', 'Double', 'double_london.jpg', 'Luxury double room with Thames views and premium hotel services.', '2 Guests', 120.00, 240.00, 80),
('London', 'Family', 'family_london.jpg', 'London-themed family suite with iconic landmarks decor and spacious layout.', '4 Guests', 150.00, 300.00, 32);

-- Manchester World Hotel (Manchester) - 150 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Manchester', 'Standard', 'standard_manchester.jpg', 'Industrial-chic single room with premium bedding and city center location.', '1 Guest', 90.00, 180.00, 45),
('Manchester', 'Double', 'double_manchester.jpg', 'Modern double room with football-themed decor and premium entertainment.', '2 Guests', 108.00, 216.00, 75),
('Manchester', 'Family', 'family_manchester.jpg', 'Music-themed family room with soundproofing and family entertainment system.', '4 Guests', 135.00, 270.00, 30);

-- Newcastle World Hotel (Newcastle) - 90 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Newcastle', 'Standard', 'standard_newcastle.jpg', 'River-view single room with contemporary design and premium amenities.', '1 Guest', 70.00, 120.00, 27),
('Newcastle', 'Double', 'double_newcastle.jpg', 'Double room with Tyne Bridge views and premium bathroom facilities.', '2 Guests', 84.00, 144.00, 45),
('Newcastle', 'Family', 'family_newcastle.jpg', 'Geordie-themed family room with local culture decor and family amenities.', '4 Guests', 105.00, 180.00, 18);

-- Norwich World Hotel (Norwich) - 90 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Norwich', 'Standard', 'standard_norwich.jpg', 'Cathedral-view single room with historic charm and modern comforts.', '1 Guest', 70.00, 130.00, 27),
('Norwich', 'Double', 'double_norwich.jpg', 'Medieval-inspired double room with premium bedding and historic views.', '2 Guests', 84.00, 156.00, 45),
('Norwich', 'Family', 'family_norwich.jpg', 'Norwich-themed family room with castle-inspired decor and family space.', '4 Guests', 105.00, 195.00, 18);

-- Nottingham World Hotel (Nottingham) - 110 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Nottingham', 'Standard', 'standard_nottingham.jpg', 'Robin Hood-themed single room with forest views and modern amenities.', '1 Guest', 70.00, 130.00, 33),
('Nottingham', 'Double', 'double_nottingham.jpg', 'Sherwood Forest-inspired double room with luxury bedding and views.', '2 Guests', 84.00, 156.00, 55),
('Nottingham', 'Family', 'family_nottingham.jpg', 'Adventure-themed family room with Robin Hood decor and family activities.', '4 Guests', 105.00, 195.00, 22);

-- Oxford World Hotel (Oxford) - 90 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Oxford', 'Standard', 'standard_oxford.jpg', 'University-inspired single room with academic decor and study area.', '1 Guest', 90.00, 180.00, 27),
('Oxford', 'Double', 'double_oxford.jpg', 'Scholarly double room with library views and premium academic amenities.', '2 Guests', 108.00, 216.00, 45),
('Oxford', 'Family', 'family_oxford.jpg', 'Education-themed family room with interactive learning features.', '4 Guests', 135.00, 270.00, 18);

-- Plymouth World Hotel (Plymouth) - 80 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Plymouth', 'Standard', 'standard_plymouth.jpg', 'Harbor-view single room with nautical decor and modern amenities.', '1 Guest', 90.00, 180.00, 24),
('Plymouth', 'Double', 'double_plymouth.jpg', 'Maritime-themed double room with sea views and premium bedding.', '2 Guests', 108.00, 216.00, 40),
('Plymouth', 'Family', 'family_plymouth.jpg', 'Pirate-themed family room with adventure decor and family activities.', '4 Guests', 135.00, 270.00, 16);

-- Swansea World Hotel (Swansea) - 70 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Swansea', 'Standard', 'standard_swansea.jpg', 'Coastal single room with beach views and premium comfort amenities.', '1 Guest', 70.00, 130.00, 21),
('Swansea', 'Double', 'double_swansea.jpg', 'Beachfront double room with sunset views and luxury bathroom.', '2 Guests', 84.00, 156.00, 35),
('Swansea', 'Family', 'family_swansea.jpg', 'Beach-themed family room with sandcastle decor and family entertainment.', '4 Guests', 105.00, 195.00, 14);

-- Kent World Hotel (Kent) - 100 total rooms
INSERT INTO hotel_rooms (location, room_type, room_image, description, occupancy, normal_price, peak_price, no_of_rooms) VALUES
('Kent', 'Standard', 'standard_kent.jpg', 'Garden-view single room with countryside charm and modern conveniences.', '1 Guest', 80.00, 140.00, 30),
('Kent', 'Double', 'double_kent.jpg', 'Country-style double room with premium bedding and rural views.', '2 Guests', 96.00, 168.00, 50),
('Kent', 'Family', 'family_kent.jpg', 'Garden-themed family room with outdoor access and family-sized bathroom.', '4 Guests', 120.00, 210.00, 20);


-- Create bookings table to store all booking information
USE international_hotel;
select * from bookings;

CREATE TABLE bookings (
    booking_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    room_id INT NOT NULL,
    room_type VARCHAR(50) NOT NULL,
    location VARCHAR(100) NOT NULL,
    
    checkin_date DATE NOT NULL,
    checkout_date DATE NOT NULL,
    nights INT NOT NULL,
    
    adults INT NOT NULL DEFAULT 1,
    
    base_price DECIMAL(10,2) NOT NULL,
    extra_guest_fee DECIMAL(10,2) DEFAULT 0.00,
    service_fee DECIMAL(10,2) NOT NULL,
    discount_percent DECIMAL(5,2) DEFAULT 0.00,
    discount_amount DECIMAL(10,2) DEFAULT 0.00,
    vat DECIMAL(10,2) NOT NULL,
    total_price DECIMAL(10,2) NOT NULL,
    booking_status ENUM('Confirmed', 'Checked-In', 'Checked-Out', 'Cancelled', 'Pending') DEFAULT 'Confirmed',
    cancellation_charge_percent DECIMAL(5,2) DEFAULT 0.00,
    cancellation_charge DECIMAL(10,2) DEFAULT 0.00,
    refund_amount DECIMAL(10,2) DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (room_id) REFERENCES hotel_rooms(roomid) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_room_id (room_id),
    INDEX idx_booking_status (booking_status),
    INDEX idx_dates (checkin_date, checkout_date)
);


-- SQLite Version (if you're using SQLite instead of MySQL)
-- Drop table if exists (optional)
-- DROP TABLE IF EXISTS currencies;

-- Create currencies table (SQLite syntax)
CREATE TABLE IF NOT EXISTS currencies (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    currency_code VARCHAR(3) UNIQUE NOT NULL,
    currency_name VARCHAR(100) NOT NULL,
    currency_symbol VARCHAR(10) NOT NULL,
    flag_emoji VARCHAR(10),
    exchange_rate DECIMAL(10, 4) NOT NULL,
    is_base_currency INTEGER DEFAULT 0,
    is_active INTEGER DEFAULT 1,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_by VARCHAR(50)
);

-- Insert 7 currencies
INSERT INTO currencies (currency_code, currency_name, currency_symbol, flag_emoji, exchange_rate, is_base_currency, is_active) VALUES
('GBP', 'British Pound', '£', '🇬🇧', 1.0000, 1, 1),
('USD', 'US Dollar', '$', '🇺🇸', 1.2700, 0, 1),
('EUR', 'Euro', '€', '🇪🇺', 1.1700, 0, 1),
('AUD', 'Australian Dollar', 'A$', '🇦🇺', 2.0100, 0, 1),
('INR', 'Indian Rupee', '₹', '🇮🇳', 106.5000, 0, 1),
('CNY', 'Chinese Yuan', '¥', '🇨🇳', 9.2100, 0, 1),
('CAD', 'Canadian Dollar', 'C$', '🇨🇦', 1.7800, 0, 1);

select * from currencies;

CREATE TABLE booking_constraints (
    id INT PRIMARY KEY AUTO_INCREMENT,
    constraint_name VARCHAR(100) UNIQUE NOT NULL,
    constraint_value INT NOT NULL,
    description TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    updated_by VARCHAR(100)
);

-- Insert default values
INSERT INTO booking_constraints (constraint_name, constraint_value, description) VALUES
('max_booking_days', 30, 'Maximum number of days a booking can span'),
('max_advance_days', 365, 'Maximum days in advance a booking can be made');

SET FOREIGN_KEY_CHECKS = 0;
SET FOREIGN_KEY_CHECKS = 1;
truncate table users;
select * from users;
