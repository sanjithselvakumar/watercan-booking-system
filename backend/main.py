from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
import mysql.connector
from typing import Optional
import random

# -------------------- APP SETUP --------------------
# Global OTP Store (in-memory)
otp_store = {}
app = FastAPI(title="Water Can Booking API")

# ✅ CORS (FIXED PROPERLY)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------- DATABASE --------------------
def get_db():
    try:
        return mysql.connector.connect(
            host="127.0.0.1",
            user="root",
            password="",
            database="watercan_booking"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB Error: {e}")

# -------------------- MODELS --------------------
class UserSignup(BaseModel):
    name: str
    email: EmailStr
    password: str
    phone: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class SendOTPRequest(BaseModel):
    email: EmailStr

class VerifyOTPRequest(BaseModel):
    email: EmailStr
    otp: str

class ResetPasswordRequest(BaseModel):
    email: EmailStr
    new_password: str

class AdminLogin(BaseModel):
    username: str
    password: str

class UpdateProfile(BaseModel):
    name: str
    email: EmailStr
    phone: str


class CreateOrder(BaseModel):
    user_id: int
    address: str
    total_amount: float

class StockUpdate(BaseModel):
    stock: int

class CreateWaterCan(BaseModel):
    name: str
    price: float
    stock: int
    description: Optional[str] = None

class StatusUpdate(BaseModel):
    status: str

# -------------------- USER AUTH --------------------
@app.post("/signup")
def signup(user: UserSignup):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (name, email, password, phone) VALUES (%s, %s, %s, %s)",
            (user.name, user.email, user.password, user.phone)
        )
        db.commit()
        return {"success": True, "message": "User registered successfully"}
    except mysql.connector.Error as err:
        return {"success": False, "message": str(err)}
    finally:
        cursor.close()
        db.close()

@app.post("/login")
def login(user: UserLogin):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM users WHERE email=%s", (user.email,))
        result = cursor.fetchone()

        if not result:
            return {"success": False, "message": "User not found"}

        if user.password != result["password"]:
            return {"success": False, "message": "Wrong password"}

        return {
            "success": True,
            "message": "Login successful",
            "user_id": result["id"],
            "name": result["name"]
        }
    finally:
        cursor.close()
        db.close()

@app.post("/send-otp")
def send_otp(request: SendOTPRequest):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        # Verify if email exists
        cursor.execute("SELECT id FROM users WHERE email=%s", (request.email,))
        user_record = cursor.fetchone()
        if not user_record:
            return {"success": False, "message": "No user registered with this email address."}
        
        # Generate 6-digit OTP
        otp = str(random.randint(100000, 999999))
        otp_store[request.email] = otp
        
        # In a real app, this is emailed. Locally, we print and return it.
        print(f"\n======================================")
        print(f"🔑 [OTP GENERATED] for {request.email}: {otp}")
        print(f"======================================\n")
        
        return {"success": True, "message": "OTP sent successfully.", "otp": otp}
    finally:
        cursor.close()
        db.close()

@app.post("/verify-otp")
def verify_otp(request: VerifyOTPRequest):
    stored_otp = otp_store.get(request.email)
    if not stored_otp or stored_otp != request.otp:
        return {"success": False, "message": "Invalid or expired OTP."}
    
    return {"success": True, "message": "OTP verified successfully."}

@app.post("/reset-password")
def reset_password(request: ResetPasswordRequest):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        # Verify user exists
        cursor.execute("SELECT id FROM users WHERE email=%s", (request.email,))
        user_record = cursor.fetchone()
        if not user_record:
            return {"success": False, "message": "User not found."}
        
        # Update password
        cursor.execute("UPDATE users SET password=%s WHERE id=%s", (request.new_password, user_record["id"]))
        db.commit()
        
        # Remove used OTP
        if request.email in otp_store:
            del otp_store[request.email]
            
        return {"success": True, "message": "Password reset successfully."}
    except mysql.connector.Error as err:
        return {"success": False, "message": str(err)}
    finally:
        cursor.close()
        db.close()

@app.get("/user-profile/{user_id}")
def get_user_profile(user_id: int):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, name, email, phone, status, created_at FROM users WHERE id=%s", (user_id,))
        user_record = cursor.fetchone()
        if not user_record:
            raise HTTPException(status_code=404, detail="User not found")
        if user_record["created_at"]:
            user_record["created_at"] = user_record["created_at"].isoformat()
        return {"success": True, "user": user_record}
    finally:
        cursor.close()
        db.close()

@app.put("/user-profile/{user_id}")
def update_user_profile(user_id: int, data: UpdateProfile):
    db = get_db()
    cursor = db.cursor()
    try:
        # Check if email is already taken by another user
        cursor.execute("SELECT id FROM users WHERE email=%s AND id!=%s", (data.email, user_id))
        existing_user = cursor.fetchone()
        if existing_user:
            return {"success": False, "message": "Email is already taken by another user"}

        cursor.execute(
            "UPDATE users SET name=%s, email=%s, phone=%s WHERE id=%s",
            (data.name, data.email, data.phone, user_id)
        )
        db.commit()
        return {"success": True, "message": "Profile updated successfully"}
    except mysql.connector.Error as err:
        return {"success": False, "message": str(err)}
    finally:
        cursor.close()
        db.close()

# -------------------- ADMIN LOGIN --------------------
@app.post("/admin/login")
def admin_login(admin: AdminLogin):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM admins WHERE username=%s", (admin.username,))
        result = cursor.fetchone()

        if not result or admin.password != result["password"]:
            return {"success": False, "message": "Invalid admin credentials"}

        return {
            "success": True,
            "admin_id": result["id"],
            "username": result["username"]
        }
    finally:
        cursor.close()
        db.close()

# -------------------- WATER CANS --------------------
@app.get("/watercans")
def get_water_cans():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM water_cans")
        return {"success": True, "data": cursor.fetchall()}
    finally:
        cursor.close()
        db.close()

@app.get("/watercans/{can_id}")
def get_water_can(can_id: int):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM water_cans WHERE id=%s", (can_id,))
        can = cursor.fetchone()
        if not can:
            raise HTTPException(status_code=404, detail="Not found")
        return {"success": True, "data": can}
    finally:
        cursor.close()
        db.close()

# -------------------- ORDERS --------------------
@app.post("/create-order")
def create_order(order: CreateOrder):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(
            "INSERT INTO orders (user_id, address, total_amount, status) VALUES (%s, %s, %s, %s)",
            (order.user_id, order.address, order.total_amount, "Pending")
        )
        db.commit()
        return {"success": True, "message": "Order placed"}
    finally:
        cursor.close()
        db.close()

@app.get("/user-orders/{user_id}")
def get_user_orders(user_id: int):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM orders WHERE user_id=%s ORDER BY created_at DESC",
            (user_id,)
        )
        return {"success": True, "orders": cursor.fetchall()}
    finally:
        cursor.close()
        db.close()

@app.delete("/cancel-order/{order_id}")
def cancel_order(order_id: int):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("DELETE FROM orders WHERE id=%s", (order_id,))
        db.commit()
        return {"success": True, "message": "Order cancelled"}
    finally:
        cursor.close()
        db.close()

# -------------------- ADMIN --------------------
@app.get("/admin/dashboard")
def admin_dashboard():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COUNT(*) AS users FROM users")
        users = cursor.fetchone()["users"]

        cursor.execute("SELECT COUNT(*) AS orders FROM orders")
        orders = cursor.fetchone()["orders"]

        cursor.execute("SELECT COUNT(*) AS pending FROM orders WHERE status='Pending'")
        pending = cursor.fetchone()["pending"]

        return {"success": True, "stats": {
            "users": users,
            "orders": orders,
            "pending": pending
        }}
    finally:
        cursor.close()
        db.close()

@app.put("/admin/update-stock/{can_id}")
def update_stock(can_id: int, data: StockUpdate):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(
            "UPDATE water_cans SET stock=%s WHERE id=%s",
            (data.stock, can_id)
        )
        db.commit()
        return {"success": True, "message": "Stock updated"}
    finally:
        cursor.close()
        db.close()

@app.get("/admin/orders")
def get_admin_orders():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT o.id, u.name AS customer_name, o.total_amount, o.status 
            FROM orders o
            JOIN users u ON o.user_id = u.id
            ORDER BY o.created_at DESC
        """)
        orders = cursor.fetchall()
        return {"success": True, "orders": orders}
    except mysql.connector.Error as err:
        raise HTTPException(status_code=500, detail=str(err))
    finally:
        cursor.close()
        db.close()

@app.put("/admin/update-status/{id}")
def update_order_status(id: int, data: StatusUpdate):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(
            "UPDATE orders SET status=%s WHERE id=%s",
            (data.status, id)
        )
        db.commit()
        return {"success": True, "message": "Order status updated"}
    except mysql.connector.Error as err:
        return {"success": False, "message": str(err)}
    finally:
        cursor.close()
        db.close()

@app.get("/admin/users")
def get_admin_users():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, name, email, status FROM users ORDER BY id DESC")
        users = cursor.fetchall()
        return {"success": True, "users": users}
    except mysql.connector.Error as err:
        raise HTTPException(status_code=500, detail=str(err))
    finally:
        cursor.close()
        db.close()

@app.post("/admin/add-watercan")
def add_water_can(can: CreateWaterCan):
    db = get_db()
    cursor = db.cursor()
    try:
        # Check if product with same name already exists
        cursor.execute("SELECT id FROM water_cans WHERE name=%s", (can.name,))
        existing_can = cursor.fetchone()
        if existing_can:
            return {"success": False, "message": "A product with this name already exists"}

        cursor.execute(
            "INSERT INTO water_cans (name, price, stock, description) VALUES (%s, %s, %s, %s)",
            (can.name, can.price, can.stock, can.description)
        )
        db.commit()
        return {"success": True, "message": "Product added successfully"}
    except mysql.connector.Error as err:
        return {"success": False, "message": str(err)}
    finally:
        cursor.close()
        db.close()

@app.put("/admin/users/toggle-status/{user_id}")
def toggle_user_status(user_id: int):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    try:
        # Get current status
        cursor.execute("SELECT status FROM users WHERE id=%s", (user_id,))
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="User not found")
        
        current_status = result.get("status", "Active")
        new_status = "Blocked" if current_status == "Active" else "Active"
        
        cursor.execute("UPDATE users SET status=%s WHERE id=%s", (new_status, user_id))
        db.commit()
        return {"success": True, "message": f"User status changed to {new_status}", "new_status": new_status}
    except mysql.connector.Error as err:
        return {"success": False, "message": str(err)}
    finally:
        cursor.close()
        db.close()

# -------------------- RUN --------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="localhost", port=8000, reload=True)