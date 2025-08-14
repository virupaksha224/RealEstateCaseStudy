from pydantic_settings import BaseSettings
##from pydantic import Field,SecretStr

import mysql.connector
from datetime import datetime, date

from pydantic import BaseModel, EmailStr, constr, ValidationError,Field,SecretStr
from enum import Enum
from typing import Optional,List
import hashlib
import uuid

class DBSettings(BaseSettings):
    db_host:str = Field(..., env = "DB_HOST")
    db_port:int = Field(..., env = "DB_PORT")
    db_user:str = Field(..., env = "DB_USER")
    db_password:SecretStr = Field(..., env = "DB_PASSWORD")
    db_name:str = Field(..., env = "DB_NAME")

    class Config:
        env_file = "MyEnv.env"

settings = DBSettings()

def create_connection():
    
    try:
        connection = mysql.connector.connect(
            host = settings.db_host,
            port = settings.db_port,
            user = settings.db_user,
            password = settings.db_password.get_secret_value(),
            database = settings.db_name
            )
        if connection.is_connected():
            return connection
        
    except mysql.connector.Error as e:
        print("Error occursed :", e)

def close_connection():
    try:
        if 'connection' in locals() and connection.is_connected():
            connection.close()
        print("Connection is closed")
    except Exception as e:
        print(f"Error closing connection: {e}")
        

class Role(str, Enum):
    Seller = "Seller"
    Buyer = "Buyer"
    Admin = "Admin"

class User(BaseModel):
    id: str
    name: str
    email: EmailStr
    password_hash: str
    contact_number: str
    role: Role

class Site(BaseModel):
    id: Optional[int] =None
    owner_id: str
    location: str
    property_type:str
    amount: float
    availability: bool
    status: str  # active, sold, rented
    created_at: Optional[datetime] = None

class Booking(BaseModel):
    id: Optional[int] = None
    site_id: str
    buyer_id: str
    visit_date: date
    payment_status: str  # paid or unpaid
    created_at: Optional[datetime] = None

def hash_password(password: str) -> str:
    try:
        return hashlib.sha256(password.encode()).hexdigest()
    except Exception as e:
        print(f"Error hashing password: {e}")
        raise

def fetch_all_available_sites() -> List[Site]:
    try:
        conn = create_connection()
        if not conn:
            print("Failed to connect to database.")
            return []
        cursor = conn.cursor(dictionary=True)
        sql = """
            SELECT * FROM site
            WHERE availability = TRUE AND status = 'active'
        """
        cursor.execute(sql)
        rows = cursor.fetchall()
        return [Site(**row) for row in rows]
    except Exception as e:
        print(f"Error fetching available sites: {e}")
        return []
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals() and conn.is_connected():
            conn.close()

def book_site_visit(site_id: int, buyer_id: str, visit_date: date):
    try:
        conn = create_connection()
        if not conn:
            print("Failed to connect to database.")
            return None
        cursor = conn.cursor()
        sql = """INSERT INTO booking (site_id, buyer_id, visit_date, payment_status, created_at)
                 VALUES (%s, %s, %s, %s, %s)"""
        cursor.execute(sql, (site_id, buyer_id, visit_date, "pending", datetime.now()))
        conn.commit()
        booking_id = cursor.lastrowid
        return Booking(id=booking_id, site_id=str(site_id), buyer_id=buyer_id, visit_date=visit_date, payment_status="unpaid")
    except Exception as e:
        print(f"Error booking site visit: {e}")
        return None
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals() and conn.is_connected():
            conn.close()

def make_payment_for_booking(booking_id: str):
    try:
        conn = create_connection()
        if not conn:
            print("Failed to connect to database.")
            return
        cursor = conn.cursor()
        sql = """UPDATE booking SET payment_status = 'completed' WHERE id = %s"""
        cursor.execute(sql, (booking_id,))
        conn.commit()
    except Exception as e:
        print(f"Error making payment for booking: {e}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals() and conn.is_connected():
            conn.close()
    
def insert_user(user: User):
    try:
        conn = create_connection()
        if not conn:
            print("Failed to connect to database.")
            return
        cursor = conn.cursor()
        sql = """INSERT INTO user (id, name, email, password_hash, contact_number, role)
                 VALUES (%s, %s, %s, %s, %s, %s)"""
        values = (user.id, user.name, user.email, user.password_hash, user.contact_number, user.role.value)
        cursor.execute(sql, values)
        conn.commit()
    except Exception as e:
        print(f"Error inserting user: {e}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals() and conn.is_connected():
            conn.close()

def fetch_user_by_email_or_contact(identifier: str) -> Optional[User]:
    try:
        conn = create_connection()
        if not conn:
            print("Failed to connect to database.")
            return None
        cursor = conn.cursor(dictionary=True)
        sql = "SELECT * FROM user WHERE email=%s OR contact_number=%s LIMIT 1"
        cursor.execute(sql, (identifier, identifier))
        row = cursor.fetchone()
        if row:
            return User(**row)
        return None
    except Exception as e:
        print(f"Error fetching user by email or contact: {e}")
        return None
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals() and conn.is_connected():
            conn.close()


def insert_site(site: Site):
    try:
        conn = create_connection()
        if not conn:
            print("Failed to connect to database.")
            return
        cursor = conn.cursor()
        sql = """INSERT INTO site (owner_id, location, property_type, amount, availability, status, created_at)
                 VALUES (%s, %s, %s, %s, %s, %s, %s)"""
        values = (
            site.owner_id,
            site.location,
            site.property_type,
            site.amount,
            site.availability,
            site.status,
            site.created_at or datetime.now()
        )
        cursor.execute(sql, values)
        conn.commit()
    except Exception as e:
        print(f"Error inserting site: {e}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals() and conn.is_connected():
            conn.close()


def update_site_status(site_id: str, availability: bool, status: str):
    try:
        conn = create_connection()
        if not conn:
            print("Failed to connect to database.")
            return
        cursor = conn.cursor()
        sql = """UPDATE site SET availability=%s, status=%s WHERE id=%s"""
        cursor.execute(sql, (availability, status, site_id))
        conn.commit()
    except Exception as e:
        print(f"Error updating site status: {e}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals() and conn.is_connected():
            conn.close()

def finalize_deal(site_id: str, buyer_id: str, deal_status: str):  # deal_status: "sold" or "rented"
    try:
        # 1. Update site availability and status
        update_site_status(site_id, availability=False, status=deal_status)

        # 2. Create booking record for finalized deal
        conn = create_connection()
        cursor = conn.cursor()
        sql = """INSERT INTO booking (site_id, buyer_id, visit_date, payment_status, created_at)
                 VALUES (%s, %s, %s, %s, %s)"""
        cursor.execute(sql, (site_id, buyer_id, datetime.today().date(), "completed", datetime.now()))
        conn.commit()
        booking_id = cursor.lastrowid
    except Exception as e:
        print(f"Error finalizing deal: {e}")
        booking_id = None
    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass
    return booking_id

def register_user(data: dict) -> User:
    from pydantic import EmailStr, constr, ValidationError

    class UserRegistration(BaseModel):
        name: constr(min_length=1)
        email: EmailStr
        password: constr(min_length=6)
        contact_number: constr(min_length=7, max_length=15)
        role: Role

    try:
        validated = UserRegistration(**data)
    except ValidationError as ve:
        raise ValueError(f"Validation error: {ve}")

    try:
        existing = fetch_user_by_email_or_contact(validated.email)
        if existing:
            raise ValueError("Email already registered")
        existing = fetch_user_by_email_or_contact(validated.contact_number)
        if existing:
            raise ValueError("Contact number already registered")

        user_id = str(uuid.uuid4())
        password_hash = hash_password(validated.password)
        user = User(
            id=user_id,
            name=validated.name,
            email=validated.email,
            password_hash=password_hash,
            contact_number=validated.contact_number,
            role=validated.role,
        )
        insert_user(user)
        return user
    except Exception as e:
        raise ValueError(f"Registration failed: {e}")


def login_user(identifier: str, password: str) -> User:
    try:
        user = fetch_user_by_email_or_contact(identifier)
        if not user:
            raise ValueError("User not found with given email/contact number")

        if user.password_hash != hash_password(password):
            raise ValueError("Incorrect password")

        return user
    except Exception as e:
        raise ValueError(f"Login error: {e}")


def login():
    print("\n--- Login ---")
    identifier = input("Enter email or contact number: ").strip()
    password = input("Enter password: ").strip()
    try:
        user = login_user(identifier, password)
        print(f"Welcome back, {user.name}!")
        return user
    except ValueError as e:
        print(f"Login failed: {e}")
        return None
    except Exception as e:
        print(f"Unexpected error during login: {e}")
        return None


def register():
    print("\n--- Register ---")
    try:
        name = input("Name: ").strip()
        email = input("Email: ").strip()
        password = input("Password (min 6 chars): ").strip()
        contact = input("Contact number: ").strip()
        role_input = input("Role (Seller/Buyer): ").strip().capitalize()

        if role_input not in ("Seller", "Buyer"):
            print("Invalid role. Must be Seller or Buyer.")
            return None

        data = {
            "name": name,
            "email": email,
            "password": password,
            "contact_number": contact,
            "role": Role(role_input)
        }

        user = register_user(data)
        print(f"User {user.name} registered successfully! Please login now.")
        return user
    except ValueError as e:
        print(f"Registration error: {e}")
        return None
    except Exception as e:
        print(f"Unexpected error during registration: {e}")
        return None


def admin_menu(user: User):
    print("\nWelcome Admin! You can validate users, manage sites, and close deals.")

    while True:
        try:
            print("\nAdmin Menu:")
            print("1. List and validate Sellers and Buyers")
            print("2. Manage sites and bookings")
            print("3. Close a deal and remove site")
            print("4. Logout")

            option = input("Choose option (1-4): ").strip()

            if option == "1":
                conn = create_connection()
                cursor = conn.cursor(dictionary=True)
                cursor.execute("SELECT * FROM user WHERE role IN ('Seller', 'Buyer')")
                users = cursor.fetchall()
                cursor.close()
                conn.close()

                if not users:
                    print("No Sellers or Buyers found.")
                    continue

                for idx, u in enumerate(users, start=1):
                    print(f"{idx}. ID: {u['id']}, Name: {u['name']}, Email: {u['email']}, Role: {u['role']}")

            elif option == "2":
                conn = create_connection()
                cursor = conn.cursor(dictionary=True)

                print("\nActive Sites:")
                cursor.execute("SELECT * FROM site WHERE status='active'")
                sites = cursor.fetchall()
                if not sites:
                    print("No active sites found.")
                else:
                    for idx, s in enumerate(sites, start=1):
                        print(f"{idx}. ID: {s['id']}, Location: {s['location']}, Owner ID: {s['owner_id']}, Status: {s['status']}")

                print("\nBookings:")
                cursor.execute("""
                    SELECT b.id AS booking_id, b.site_id, s.location, b.buyer_id, u.name AS buyer_name,
                           b.visit_date, b.payment_status
                    FROM booking b
                    JOIN site s ON b.site_id = s.id
                    JOIN user u ON b.buyer_id = u.id
                    ORDER BY b.created_at DESC
                """)
                bookings = cursor.fetchall()
                if not bookings:
                    print("No bookings found.")
                else:
                    for idx, b in enumerate(bookings, start=1):
                        print(f"{idx}. Booking ID: {b['booking_id']}, Site: {b['location']} (ID: {b['site_id']}), Buyer: {b['buyer_name']} (ID: {b['buyer_id']}), Visit Date: {b['visit_date']}, Payment Status: {b['payment_status']}")

                cursor.close()
                conn.close()

            elif option == "3":
                conn = create_connection()
                cursor = conn.cursor(dictionary=True)

                cursor.execute("""
                    SELECT site.id, site.location, site.amount, booking.buyer_id
                    FROM site
                    JOIN booking ON site.id = booking.site_id
                    WHERE site.status IN ('sold', 'rented')
                    AND booking.created_at = (
                    SELECT MAX(created_at) FROM booking WHERE site_id = site.id)
                """)

                sites = cursor.fetchall()
                cursor.close()
                conn.close()

                if not sites:
                    print("No sites with closed deals found.")
                    continue

                print("Sites with Closed Deals:")
                for idx, s in enumerate(sites, start=1):
                    print(f"{idx}. ID: {s['id']}, Location: {s['location']}, Amount: {s['amount']}, Buyer ID: {s['buyer_id']}")

                try:
                    site_choice = int(input("Select site number to remove from system: ").strip())
                    if not (1 <= site_choice <= len(sites)):
                        print("Invalid selection.")
                        continue
                except ValueError:
                    print("Invalid input.")
                    continue

                selected_site = sites[site_choice - 1]

                confirm = input(f"Are you sure you want to remove site {selected_site['id']}? (yes/no): ").strip().lower()
                if confirm != "yes":
                    print("Site removal cancelled.")
                    continue

                conn = create_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM site WHERE id = %s", (selected_site['id'],))
                conn.commit()
                cursor.close()
                conn.close()

                print(f"Site {selected_site['id']} removed successfully.")

            elif option == "4":
                print("Logging out.")
                break
            else:
                print("Invalid option. Try again.")

        except Exception as e:
            print(f"An error occurred: {e}")


def seller_menu(user: User):
    print("\nWelcome Seller! You can post new sites, update availability, and finalize deals.")

    while True:
        try:
            print("\nOptions:\n1. Post new site\n2. Update site availability/status\n3. Finalize deal\n4. Logout")
            option = input("Choose option (1-4): ").strip()

            if option == "1":
                location = input("Location: ").strip()
                property_type = input("Property type (Plot,Home,Apartment): ").strip().capitalize()
                if property_type not in ("Plot", "Home", "Apartment"):
                    print("Invalid property type.")
                    continue

                try:
                    amount = float(input("Amount: ").strip())
                except ValueError:
                    print("Invalid amount.")
                    continue

                availability = input("Is it available? (yes/no): ").strip().lower() == "yes"
                status = input("Status (active, sold, rented): ").strip().lower()
                if status not in ("active", "sold", "rented"):
                    print("Invalid status.")
                    continue

                new_site = Site(
                    owner_id=user.id,
                    location=location,
                    property_type=property_type,
                    amount=amount,
                    availability=availability,
                    status=status,
                    created_at=datetime.now()
                )
                insert_site(new_site)
                print("Site posted successfully!")

            elif option == "2":
                conn = create_connection()
                cursor = conn.cursor(dictionary=True)
                cursor.execute("SELECT * FROM site WHERE owner_id=%s", (user.id,))
                sites = cursor.fetchall()
                cursor.close()
                conn.close()

                if not sites:
                    print("No sites found to update.")
                    continue

                print("Your Sites:")
                for idx, s in enumerate(sites, start=1):
                    print(f"{idx}. ID: {s['id']}, Location: {s['location']}, Status: {s['status']}, Availability: {s['availability']}")

                try:
                    site_choice = int(input("Select site number to update: ").strip())
                    if not (1 <= site_choice <= len(sites)):
                        print("Invalid selection.")
                        continue
                except ValueError:
                    print("Invalid input.")
                    continue

                selected_site = sites[site_choice - 1]

                new_availability = input("New availability (yes/no): ").strip().lower() == "yes"
                new_status = input("New status (active, sold, rented): ").strip().lower()
                if new_status not in ("active", "sold", "rented"):
                    print("Invalid status.")
                    continue

                update_site_status(selected_site['id'], new_availability, new_status)
                print("Site updated successfully!")

            elif option == "3":
                conn = create_connection()
                cursor = conn.cursor(dictionary=True)
                cursor.execute("""
                    SELECT DISTINCT site.id, site.location, site.amount
                    FROM site
                    JOIN booking ON site.id = booking.site_id
                    WHERE site.owner_id = %s AND site.status = 'active'
                """, (user.id,))
                booked_sites = cursor.fetchall()
                cursor.close()
                conn.close()

                if not booked_sites:
                    print("No booked active sites found to finalize deal.")
                    continue

                print("Booked Active Sites:")
                for idx, s in enumerate(booked_sites, start=1):
                    print(f"{idx}. ID: {s['id']}, Location: {s['location']}, Amount: {s['amount']}")

                try:
                    site_choice = int(input("Select site number to finalize deal: ").strip())
                    if not (1 <= site_choice <= len(booked_sites)):
                        print("Invalid selection.")
                        continue
                except ValueError:
                    print("Invalid input.")
                    continue

                selected_site = booked_sites[site_choice - 1]

                buyer_identifier = input("Enter buyer's email or contact number: ").strip()
                buyer = fetch_user_by_email_or_contact(buyer_identifier)

                if not buyer or buyer.role != Role.Buyer:
                    print("Buyer not found or not a valid buyer.")
                    continue

                deal_type = input("Deal type (sold/rented): ").strip().lower()
                if deal_type not in ("sold", "rented"):
                    print("Invalid deal type.")
                    continue

                finalize_deal(selected_site['id'], buyer.id, deal_type)
                print(f"Deal finalized. Site marked as {deal_type}.")

            elif option == "4":
                print("Logging out.")
                break

            else:
                print("Invalid option. Try again.")

        except Exception as e:
            print(f"An error occurred: {e}")


def buyer_menu(user: User):
    while True:
        try:
            print("\nWelcome Buyer! Here are all available sites:")
            print("1. View available sites and book a visit")
            print("2. Logout")

            choice = input("Choose an option (1-2): ").strip()

            if choice == '1':
                sites = fetch_all_available_sites()
                if not sites:
                    print("No sites currently available.")
                    continue

                for idx, site in enumerate(sites, start=1):
                    print(f"{idx}. Location: {site.location}, Type: {site.property_type}, Amount: {site.amount}")

                try:
                    choice_site = int(input("Select a site number to book a visit: ").strip())
                    if not (1 <= choice_site <= len(sites)):
                        print("Invalid site number selected.")
                        continue
                except ValueError:
                    print("Please enter a valid number.")
                    continue

                selected_site = sites[choice_site - 1]

                visit_date_str = input("Enter visit date (YYYY-MM-DD): ").strip()
                try:
                    visit_date = datetime.strptime(visit_date_str, "%Y-%m-%d").date()
                except ValueError:
                    print("Invalid date format. Please enter date as YYYY-MM-DD.")
                    continue

                booking = book_site_visit(selected_site.id, user.id, visit_date)
                print(f"Site visit booked with booking ID: {booking.id}. Payment pending.")

                pay_now = input("Do you want to make payment now? (yes/no): ").strip().lower()
                if pay_now == "yes":
                    make_payment_for_booking(booking.id)
                    print("Payment successful! Booking confirmed.")
                else:
                    print("You can make payment later. Booking is pending payment.")

            elif choice == '2':
                print("Logging out buyer.")
                break  # exit buyer menu loop -> back to main login/register prompt

            else:
                print("Invalid option, please try again.")

        except Exception as e:
            print(f"An error occurred: {e}. Please try again.")

def main():
    while True:
        try:
            print("\n=== Welcome to Property Management CLI ===")
            print("1. Register")
            print("2. Login")
            print("3. Exit")

            choice = input("Choose an option: ").strip()

            if choice == "1":
                try:
                    register()
                except Exception as e:
                    print(f"Error during registration: {e}")

            elif choice == "2":
                try:
                    user = login()
                    if user:
                        if user.role == Role.Admin:
                            admin_menu(user)
                        elif user.role == Role.Seller:
                            seller_menu(user)
                        elif user.role == Role.Buyer:
                            buyer_menu(user)
                        else:
                            print("Unknown user role.")
                    else:
                        print("Login failed. Try again.")
                except Exception as e:
                    print(f"Error during login or menu execution: {e}")

            elif choice == "3":
                print("Goodbye!")
                break

            else:
                print("Invalid option, try again.")

        except KeyboardInterrupt:
            print("\nExiting due to keyboard interrupt. Goodbye!")
            break
        except Exception as e:
            print(f"Unexpected error: {e}")

if __name__ == "__main__":
    while True:
        try:

            choice = input("Do you want to (1) Register or (2) Login? Enter 1 or 2: ").strip()

            if choice == '1':
                print("Please enter your registration details:")
                name = input("Name: ").strip()
                email = input("Email: ").strip()
                password = input("Password (min 6 chars): ").strip()
                contact_number = input("Contact Number: ").strip()
                role_input = input("Role (Seller, Buyer,Admin): ").strip()

                # Validate role input
                if role_input not in Role.__members__:
                    raise ValueError(f"Role must be one of {list(Role.__members__.keys())}")

                user_data = {
                    "name": name,
                    "email": email,
                    "password": password,
                    "contact_number": contact_number,
                    "role": Role[role_input],  # convert string to Role enum
                }

                new_user = register_user(user_data)
                print("User registered successfully:", new_user)

            elif choice == '2':
                print("Please enter your login details:")
                identifier = input("Email or Contact Number: ").strip()
                password = input("Password: ").strip()

                user = login_user(identifier, password)
                print(f"Login successful! Welcome {user.name}, Role: {user.role.value}")


                if user.role == Role.Buyer:
                    buyer_menu(user)
                    
                                
                elif user.role == Role.Seller:
                    seller_menu(user)
                    
              
                elif user.role == Role.Admin:
                    admin_menu(user)
                    
                    

            else:
                print("Invalid choice. Exiting.")

        except Exception as e:
            print("Error:", e)
            print("Please try again.\n")
