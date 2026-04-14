import sqlite3
from pathlib import Path
import json
from typing import List

DB_PATH = Path(__file__).parent / "vegan_bread.db"


def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS ingredients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        name_en TEXT,
        category TEXT,
        protein REAL DEFAULT 0,
        fat REAL DEFAULT 0,
        carbs REAL DEFAULT 0,
        fiber REAL DEFAULT 0,
        sugar REAL DEFAULT 0,
        sodium REAL DEFAULT 0,
        calories REAL DEFAULT 0,
        vegan_certified INTEGER DEFAULT 1,
        allergen TEXT,
        unit TEXT DEFAULT 'g',
        cost_per_100g REAL DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS recipes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        target_protein REAL DEFAULT 0,
        target_fat REAL DEFAULT 0,
        target_carbs REAL DEFAULT 0,
        target_fiber REAL DEFAULT 0,
        target_calories REAL DEFAULT 0,
        client_id INTEGER,
        status TEXT DEFAULT 'draft',
        total_weight REAL DEFAULT 1000,
        predicted_lead_time_days INTEGER DEFAULT 7,
        confidence_score REAL DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS recipe_ingredients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipe_id INTEGER NOT NULL,
        ingredient_id INTEGER NOT NULL,
        ratio_percent REAL NOT NULL,
        weight_g REAL NOT NULL,
        FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
        FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
    );

    CREATE TABLE IF NOT EXISTS process_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipe_id INTEGER,
        stage INTEGER NOT NULL,
        stage_name TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        temperature REAL,
        duration_min INTEGER,
        quality_score REAL DEFAULT 0,
        anomaly_flag INTEGER DEFAULT 0,
        recommendation TEXT,
        notes TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS client_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_name TEXT NOT NULL,
        requirements TEXT,
        target_protein REAL,
        target_fat REAL,
        target_carbs REAL,
        target_fiber REAL,
        target_calories REAL,
        constraints TEXT,
        status TEXT DEFAULT 'pending',
        result_recipe_id INTEGER,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS ml_experiment_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        model_type TEXT,
        params TEXT,
        metrics TEXT,
        result_recipe_id INTEGER,
        iteration_count INTEGER DEFAULT 0,
        trained_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS nutrition_predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipe_id INTEGER,
        predicted_protein REAL,
        predicted_fat REAL,
        predicted_carbs REAL,
        predicted_fiber REAL,
        predicted_calories REAL,
        confidence_score REAL DEFAULT 0,
        lead_time_days INTEGER DEFAULT 7,
        method TEXT DEFAULT 'rule_based',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("SELECT COUNT(*) FROM ingredients")
    if cursor.fetchone()[0] == 0:
        _seed_ingredients(cursor)
        _seed_sample_recipes(cursor, conn)

    conn.commit()
    conn.close()


def _seed_ingredients(cursor):
    """비건 브레드 주요 원재료 시드 데이터"""
    ingredients = [
        # (name, name_en, category, protein, fat, carbs, fiber, sugar, sodium, calories, vegan_certified, allergen, unit, cost_per_100g)
        ("통밀가루", "whole_wheat_flour", "곡물", 13.2, 2.5, 71.2, 10.7, 0.4, 5, 339, 1, None, "g", 180),
        ("쌀가루", "rice_flour", "곡물", 6.3, 1.4, 79.3, 2.4, 0.1, 5, 366, 1, None, "g", 200),
        ("귀리가루", "oat_flour", "곡물", 13.2, 6.5, 66.3, 10.1, 1.0, 5, 379, 1, None, "g", 250),
        ("아몬드가루", "almond_flour", "견과류", 21.1, 51.5, 19.7, 12.5, 4.3, 1, 593, 1, "견과류", "g", 800),
        ("코코넛가루", "coconut_flour", "곡물", 18.0, 14.7, 57.3, 38.5, 9.0, 45, 424, 1, None, "g", 600),
        ("완두콩단백질", "pea_protein", "단백질", 80.0, 7.0, 7.0, 5.0, 2.0, 400, 390, 1, "콩류", "g", 1200),
        ("대두단백질", "soy_protein", "단백질", 90.0, 1.0, 3.0, 3.0, 1.0, 1000, 360, 1, "대두", "g", 900),
        ("햄프시드단백질", "hemp_protein", "단백질", 50.0, 10.0, 30.0, 10.0, 5.0, 50, 400, 1, None, "g", 1500),
        ("코코넛오일", "coconut_oil", "유지", 0.0, 99.1, 0.0, 0.0, 0.0, 0, 862, 1, None, "g", 700),
        ("아마씨유", "flaxseed_oil", "유지", 0.1, 99.9, 0.0, 0.0, 0.0, 0, 900, 1, None, "g", 900),
        ("아보카도오일", "avocado_oil", "유지", 0.0, 100.0, 0.0, 0.0, 0.0, 0, 884, 1, None, "g", 1200),
        ("코코넛슈가", "coconut_sugar", "감미료", 0.5, 0.1, 97.3, 0.0, 74.3, 45, 375, 1, None, "g", 400),
        ("메이플시럽", "maple_syrup", "감미료", 0.0, 0.1, 67.0, 0.0, 60.5, 9, 260, 1, None, "g", 350),
        ("아가베시럽", "agave_syrup", "감미료", 0.1, 0.5, 76.0, 0.2, 68.0, 4, 310, 1, None, "g", 400),
        ("드라이이스트", "dry_yeast", "발효제", 40.4, 7.6, 44.0, 26.9, 0.0, 51, 325, 1, None, "g", 300),
        ("베이킹소다", "baking_soda", "팽창제", 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0, 1, None, "g", 100),
        ("베이킹파우더", "baking_powder", "팽창제", 0.0, 0.0, 27.5, 0.0, 0.0, 0, 55, 1, None, "g", 150),
        ("치아씨드", "chia_seeds", "씨앗", 16.5, 30.7, 42.1, 34.4, 0.0, 16, 486, 1, None, "g", 1100),
        ("아마씨", "flax_seeds", "씨앗", 18.3, 42.2, 28.9, 27.3, 1.5, 30, 534, 1, None, "g", 600),
        ("호박씨", "pumpkin_seeds", "씨앗", 30.2, 49.1, 10.7, 6.0, 1.4, 7, 559, 1, "견과류", "g", 800),
        ("사이리움허스크", "psyllium_husk", "결합제", 2.0, 0.5, 85.0, 71.0, 0.0, 20, 200, 1, None, "g", 800),
        ("잔탄검", "xanthan_gum", "결합제", 0.0, 0.0, 79.0, 0.0, 0.0, 1500, 320, 1, None, "g", 1500),
        ("카카오파우더", "cacao_powder", "풍미", 19.6, 13.7, 57.9, 33.2, 1.7, 21, 228, 1, None, "g", 600),
        ("강황가루", "turmeric", "기능성", 9.7, 3.2, 67.1, 21.1, 3.2, 38, 312, 1, None, "g", 400),
        ("시나몬파우더", "cinnamon", "풍미", 3.9, 1.2, 80.6, 53.1, 2.2, 10, 247, 1, None, "g", 300),
        ("물", "water", "기타", 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0, 1, None, "ml", 0),
        ("소금", "salt", "기타", 0.0, 0.0, 0.0, 0.0, 0.0, 38758, 0, 1, None, "g", 50),
    ]
    cursor.executemany("""
        INSERT INTO ingredients (name, name_en, category, protein, fat, carbs, fiber, sugar, sodium, calories, vegan_certified, allergen, unit, cost_per_100g)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, ingredients)


def _seed_sample_recipes(cursor, conn):
    """샘플 레시피 시드 데이터"""
    recipes = [
        ("고단백 비건 브레드", "완두콩단백질 강화 통밀 브레드", 18.0, 8.0, 55.0, 8.0, 360, None, "approved", 1000, 5, 0.87),
        ("저지방 다이어트 브레드", "귀리 기반 저지방 고식이섬유 브레드", 12.0, 4.0, 65.0, 12.0, 320, None, "approved", 1000, 7, 0.82),
        ("케토 비건 브레드", "아몬드가루 기반 저탄수 고지방 브레드", 15.0, 30.0, 15.0, 10.0, 400, None, "testing", 1000, 10, 0.75),
    ]
    cursor.executemany("""
        INSERT INTO recipes (name, description, target_protein, target_fat, target_carbs, target_fiber, target_calories, client_id, status, total_weight, predicted_lead_time_days, confidence_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, recipes)
    conn.commit()

    # Recipe ingredients for recipe 1 (고단백 비건 브레드)
    ri1 = [
        (1, 1, 50.0, 500),  # 통밀가루 50%
        (1, 6, 15.0, 150),  # 완두콩단백질 15%
        (1, 9, 8.0, 80),    # 코코넛오일 8%
        (1, 12, 5.0, 50),   # 코코넛슈가 5%
        (1, 15, 1.5, 15),   # 드라이이스트 1.5%
        (1, 20, 2.0, 20),   # 사이리움허스크 2%
        (1, 17, 1.0, 10),   # 치아씨드 1%
        (1, 26, 17.5, 175), # 물 17.5%
    ]
    cursor.executemany("""
        INSERT INTO recipe_ingredients (recipe_id, ingredient_id, ratio_percent, weight_g)
        VALUES (?, ?, ?, ?)
    """, ri1)

    # Recipe ingredients for recipe 2 (저지방 다이어트 브레드)
    ri2 = [
        (2, 3, 55.0, 550),  # 귀리가루 55%
        (2, 1, 15.0, 150),  # 통밀가루 15%
        (2, 20, 3.0, 30),   # 사이리움허스크 3%
        (2, 10, 5.0, 50),   # 아마씨유 5%
        (2, 12, 4.0, 40),   # 코코넛슈가 4%
        (2, 15, 1.5, 15),   # 드라이이스트 1.5%
        (2, 26, 16.5, 165), # 물 16.5%
    ]
    cursor.executemany("""
        INSERT INTO recipe_ingredients (recipe_id, ingredient_id, ratio_percent, weight_g)
        VALUES (?, ?, ?, ?)
    """, ri2)

    # Sample client requests
    clients = [
        ("건강한밥상 협동조합", "글루텐프리 고단백 비건 브레드", 20.0, 10.0, 50.0, 10.0, 370, "글루텐프리 필수", "in_progress"),
        ("그린푸드 주식회사", "저탄수 케토 비건 브레드", 15.0, 35.0, 10.0, 8.0, 420, "아몬드가루 기반", "pending"),
        ("발효식품연구소", "발효 통곡물 비건 브레드", 14.0, 6.0, 62.0, 14.0, 340, "장기발효 선호", "completed"),
    ]
    cursor.executemany("""
        INSERT INTO client_requests (client_name, requirements, target_protein, target_fat, target_carbs, target_fiber, target_calories, constraints, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, clients)
