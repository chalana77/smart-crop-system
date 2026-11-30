import hashlib
import os
import re
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import joblib
import pandas as pd
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import AdminUser, CustomCrop, ForecastLog, SessionLocal, get_db, init_db

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def ensure_default_admin(db: Session):
    existing_admin = db.query(AdminUser).filter(AdminUser.username == "admin").first()
    if not existing_admin:
        db.add(
            AdminUser(
                username="admin",
                password_hash=hash_password("admin123"),
            )
        )
        db.commit()


# 1. සර්වර් එක Start වන විට Model එක Load කර ගැනීම
try:
    crop_model = joblib.load("crop_model.pkl")
    print("✅ Machine Learning Model එක සාර්ථකව Load විය!")
except Exception as e:
    print(f"⚠️ Model එක Load වීම අසාර්ථකයි: {e}")
    crop_model = None


# 2. Dataset එක කියවා ගන්නා Function එක
def load_dataset():
    possible_paths = [
        "frontend/dataset",
        "./frontend/dataset",
        "../frontend/dataset",
        "dataset",
        "../dataset",
        ".",
    ]
    for p in possible_paths:
        if os.path.exists(p):
            files = os.listdir(p)
            csv_files = [f for f in files if f.endswith(".csv")]
            if csv_files:
                return pd.read_csv(os.path.join(p, csv_files[0]))
    return None


# Request Models for Admin
class AdminLoginRequest(BaseModel):
    username: str
    password: str


class NewAdminRequest(BaseModel):
    username: str
    password: str


class NewCropRequest(BaseModel):
    crop_name: str
    variety: str
    variety_names: str
    base_yield: float
    base_price: float
    maturity_days: str
    harvest_window: str


# 3. Startup එකේදී Database Tables සහ Default Admin සූදානම් කිරීම
@app.on_event("startup")
def on_startup():
    init_db()
    db = SessionLocal()
    try:
        ensure_default_admin(db)
    finally:
        db.close()
    print("✅ SQLite Database (cropcast.db) සූදානම්!")


@app.get("/")
def read_root():
    return {"message": "API is running with Machine Learning Model and Database!"}


# Admin Login Endpoint (Database AdminUser භාවිතයෙන්)
@app.post("/api/admin/login")
def admin_login(data: AdminLoginRequest, db: Session = Depends(get_db)):
    ensure_default_admin(db)
    clean_user = (data.username or "").strip()
    user_record = db.query(AdminUser).filter(AdminUser.username == clean_user).first()

    if not user_record or user_record.password_hash != hash_password(data.password or ""):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return {
        "status": "success",
        "token": "admin-session-ok",
        "username": user_record.username,
    }


# Admin ලැයිස්තුව ලබා ගැනීම
@app.get("/api/admin/users")
def get_admin_users(db: Session = Depends(get_db)):
    ensure_default_admin(db)
    users = db.query(AdminUser).order_by(AdminUser.id.asc()).all()
    return {
        "admins": [
            {
                "id": u.id,
                "username": u.username,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u in users
        ]
    }


# නව Admin කෙනෙක් එක් කිරීම
@app.post("/api/admin/users")
def add_admin_user(data: NewAdminRequest, db: Session = Depends(get_db)):
    clean_user = (data.username or "").strip()
    clean_pass = data.password or ""

    if not re.match(r"^[A-Za-z][A-Za-z0-9._-]{2,}$", clean_user):
        raise HTTPException(
            status_code=400,
            detail="Username must start with a letter and be at least 3 characters (digits-only usernames are not allowed)",
        )
    if len(clean_pass) < 6:
        raise HTTPException(
            status_code=400, detail="Password must be at least 6 characters"
        )

    duplicate = db.query(AdminUser).filter(AdminUser.username == clean_user).first()
    if duplicate:
        raise HTTPException(status_code=409, detail="Username already exists")

    new_admin = AdminUser(
        username=clean_user,
        password_hash=hash_password(clean_pass),
    )
    db.add(new_admin)
    db.commit()
    db.refresh(new_admin)

    return {
        "status": "success",
        "message": "New admin added to database",
        "id": new_admin.id,
        "username": new_admin.username,
    }


# Admin කෙනෙක් Database එකෙන් ඉවත් කිරීම
@app.delete("/api/admin/users/{user_id}")
def delete_admin_user(user_id: int, db: Session = Depends(get_db)):
    total_admins = db.query(AdminUser).count()
    if total_admins <= 1:
        raise HTTPException(
            status_code=400, detail="At least one admin account must remain"
        )

    target = db.query(AdminUser).filter(AdminUser.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Admin user not found")

    db.delete(target)
    db.commit()
    return {"status": "success", "message": "Admin deleted from database"}


# Database එකේ ඇති Custom Crops ලැයිස්තුව ලබා ගැනීම
@app.get("/api/admin/crops")
def get_admin_crops(db: Session = Depends(get_db)):
    crops = db.query(CustomCrop).order_by(CustomCrop.id.desc()).all()
    return {
        "crops": [
            {
                "id": c.id,
                "crop": c.crop_name,
                "variety": c.variety,
                "variety_names": c.variety_names,
                "yield": c.base_yield,
                "price": c.base_price,
                "maturity_days": c.maturity_days,
                "harvest_window": c.harvest_window,
            }
            for c in crops
        ]
    }


# Admin හරහා නව බෝගයක් Database එකට එක් කිරීම
@app.post("/api/admin/crops")
def add_admin_crop(data: NewCropRequest, db: Session = Depends(get_db)):
    clean_crop_name = (data.crop_name or "").strip()
    clean_variety = (data.variety or "").strip()
    clean_variety_names = (data.variety_names or "").strip()
    clean_maturity = (data.maturity_days or "").strip()
    clean_window = (data.harvest_window or "").strip()

    if (
        not clean_crop_name
        or not clean_variety
        or not clean_variety_names
        or not clean_maturity
        or not clean_window
    ):
        raise HTTPException(
            status_code=400,
            detail="All crop fields including Days to Harvest and Harvest Window are required",
        )

    if float(data.base_yield) <= 0:
        raise HTTPException(
            status_code=400, detail="Base yield must be greater than 0"
        )

    if float(data.base_price) <= 0:
        raise HTTPException(
            status_code=400, detail="Base price must be greater than 0"
        )

    maturity_nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", clean_maturity)]
    if not maturity_nums or any(n <= 0 for n in maturity_nums):
        raise HTTPException(
            status_code=400,
            detail="Days to Harvest must contain positive numbers greater than 0",
        )

    window_nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", clean_window)]
    if not window_nums or any(n <= 0 for n in window_nums):
        raise HTTPException(
            status_code=400,
            detail="Harvest Window must contain positive numbers greater than 0",
        )

    new_crop = CustomCrop(
        crop_name=clean_crop_name,
        variety=clean_variety,
        variety_names=clean_variety_names,
        base_yield=float(data.base_yield),
        base_price=float(data.base_price),
        maturity_days=clean_maturity,
        harvest_window=clean_window,
    )
    db.add(new_crop)
    db.commit()
    db.refresh(new_crop)
    return {
        "status": "success",
        "message": "New crop added to database",
        "id": new_crop.id,
    }


# Admin හරහා Custom Crop එකක් Database එකෙන් ඉවත් කිරීම
@app.delete("/api/admin/crops/{crop_id}")
def delete_admin_crop(crop_id: int, db: Session = Depends(get_db)):
    crop = db.query(CustomCrop).filter(CustomCrop.id == crop_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found")
    db.delete(crop)
    db.commit()
    return {"status": "success", "message": "Crop deleted from database"}


# 4. Forecast Endpoint එක (Model + Custom Crops භාවිතයෙන් පුරෝකථනය කර Database එකේ Save කිරීම)
@app.post("/api/forecast")
def get_forecast(district: str, perches: float, db: Session = Depends(get_db)):
    try:
        safe_perches = float(perches) if perches is not None else 0.0
        if safe_perches <= 0:
            log_entry = ForecastLog(
                district=district,
                perches=0.0,
                total_estimated_revenue=0.0,
            )
            db.add(log_entry)
            db.commit()
            db.refresh(log_entry)

            return {
                "district": district,
                "perches": 0.0,
                "log_id": log_entry.id,
                "top_crop": "N/A",
                "forecasts": [],
            }

        df = load_dataset()

        dist_clean = (district or "").strip().lower()
        district_multiplier = (
            1.18
            if dist_clean == "colombo"
            else (1.04 if dist_clean == "gampaha" else 0.96)
        )
        forecasts = []

        price_mapping = {
            "Tomato": 195,
            "Capsicum": 330,
            "Brinjal": 280,
            "Okra (Ladies Fingers)": 220,
            "Vigna unguiculata (Cowpea)": 400,
            "Chilli (Green)": 650,
            "Chilli (Dried)": 1200,
        }

        if df is not None and not df.empty:
            for _, row in df.iterrows():
                crop_name = str(row.get("Crop_English") or "Crop").strip()
                crop_sinhala = str(row.get("Crop_Sinhala") or "").strip()
                variety_type = str(row.get("Variety_Type") or "").strip()
                variety_names = str(row.get("Variety_Names") or "Standard").strip()

                base_yield_raw = row.get("Yield_Max_kg_per_2Perch", 100.0)
                try:
                    base_yield_per_2p = float(base_yield_raw)
                    if pd.isna(base_yield_per_2p):
                        base_yield_per_2p = 100.0
                except Exception:
                    base_yield_per_2p = 100.0

                fallback_rev = (
                    base_yield_per_2p
                    * (safe_perches / 2.0)
                    * float(price_mapping.get(crop_name, 250.0))
                    * district_multiplier
                )

                predicted_revenue = 0.0
                if crop_model is not None:
                    try:
                        input_features = pd.DataFrame({
                            "District": [district],
                            "Land_Perches": [safe_perches],
                            "Crop_English": [crop_name],
                            "Variety_Type": [variety_type],
                        })
                        pred_val = float(crop_model.predict(input_features)[0])
                        predicted_revenue = (
                            0.0 if pd.isna(pred_val) else max(0.0, pred_val)
                        )
                    except Exception:
                        predicted_revenue = fallback_rev
                else:
                    predicted_revenue = fallback_rev

                yield_kg = round(base_yield_per_2p * (safe_perches / 2.0), 1)
                price_per_kg = int(round(float(price_mapping.get(crop_name, 250.0))))
                revenue = int(round(predicted_revenue))

                forecasts.append({
                    "crop": f"{crop_name} ({variety_type})" if variety_type else crop_name,
                    "sinhala": (
                        f"{crop_sinhala} ({variety_type})"
                        if variety_type
                        else crop_sinhala
                    ),
                    "variety_names": variety_names,
                    "yield_kg": yield_kg,
                    "price_per_kg": price_per_kg,
                    "revenue_lkr": revenue,
                })

        # Admin විසින් එකතු කළ Custom Crops ද Forecast ලැයිස්තුවට එක් කිරීම
        custom_crops = db.query(CustomCrop).all()
        for c in custom_crops:
            yield_kg = round(float(c.base_yield) * (safe_perches / 2.0), 1)
            price_per_kg = int(round(float(c.base_price) * district_multiplier))
            revenue = int(round(yield_kg * price_per_kg))
            forecasts.append({
                "crop": f"{c.crop_name} ({c.variety})" if c.variety else c.crop_name,
                "sinhala": f"{c.crop_name} ({c.variety})" if c.variety else c.crop_name,
                "variety_names": c.variety_names,
                "yield_kg": yield_kg,
                "price_per_kg": price_per_kg,
                "revenue_lkr": revenue,
                "maturity_days": c.maturity_days,
                "harvest_window": c.harvest_window,
                "is_custom": True,
            })

        forecasts = sorted(
            forecasts, key=lambda x: x["revenue_lkr"], reverse=True
        )

        total_revenue = float(sum(item.get("revenue_lkr", 0) for item in forecasts))
        top_crop_name = forecasts[0]["crop"] if forecasts else "N/A"

        log_entry = ForecastLog(
            district=district,
            perches=safe_perches,
            total_estimated_revenue=total_revenue,
        )
        db.add(log_entry)
        db.commit()
        db.refresh(log_entry)

        return {
            "district": district,
            "perches": safe_perches,
            "log_id": log_entry.id,
            "top_crop": top_crop_name,
            "forecasts": forecasts,
        }
    except Exception as e:
        db.rollback()
        print(f"❌ /api/forecast error: {e}")
        return {
            "district": district,
            "perches": perches,
            "error": str(e),
            "forecasts": [],
        }


# 5. Database එකේ Save වූ Forecast History බැලීමේ Endpoint එක
@app.get("/api/forecast-history")
def get_forecast_history(db: Session = Depends(get_db)):
    logs = db.query(ForecastLog).order_by(ForecastLog.id.desc()).limit(20).all()
    return {
        "history": [
            {
                "id": log.id,
                "district": log.district,
                "perches": log.perches,
                "total_estimated_revenue": log.total_estimated_revenue,
                "created_at": (
                    log.created_at.isoformat() if getattr(log, "created_at", None) else None
                ),
            }
            for log in logs
        ]
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)