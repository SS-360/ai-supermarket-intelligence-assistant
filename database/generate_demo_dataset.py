"""
Deterministic Demo Dataset Generator for AI Powered Supermarket Intelligence Assistant.

Generates:
1. datasets/demo/products_demo.csv (112 realistic supermarket products across 9 categories)
2. datasets/demo/batches_demo.csv (batch-level stock with healthy, near-expiry, and expired batches)
3. datasets/demo/offers_demo.csv (active and expired promotional offers)
4. datasets/demo/sales_demo.csv (150 days of realistic multi-item POS baskets for ML & Apriori)
5. frontend/public/images/products/*.svg (clean category & product illustrations)
6. database/sample_data.sql (MySQL seed file generated directly from the demo dataset)

All generated items are explicitly flagged `data_source='demo'` to guarantee separation
from genuine supermarket records (`data_source='real'`).
"""

from __future__ import annotations

import csv
import math
import os
import random
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT_DIR / "datasets" / "demo"
IMG_DIR = ROOT_DIR / "frontend" / "public" / "images" / "products"
SAMPLE_SQL_PATH = ROOT_DIR / "database" / "sample_data.sql"

CATEGORIES = [
    ("Dairy & Bakery", "dairy-bakery", "Fresh milk, curd, paneer, butter, cheese, eggs, and artisan breads.", "Aisle 1", "#2563eb", "#dbeafe", "M"),
    ("Rice, Grains & Pulses", "rice-grains-pulses", "Everyday staples including Ponni rice, Basmati, wheat atta, and dals.", "Aisle 2", "#d97706", "#fef3c7", "G"),
    ("Cooking Oils & Masalas", "cooking-oils-masalas", "Cold-pressed oils, pure cow ghee, spice powders, salt, and sugar.", "Aisle 3", "#dc2626", "#fee2e2", "S"),
    ("Beverages, Tea & Coffee", "beverages-tea-coffee", "Filter coffee, Assam tea, health malts, juices, and mineral water.", "Aisle 4", "#7c3aed", "#ede9fe", "B"),
    ("Snacks, Biscuits & Noodles", "snacks-biscuits-noodles", "Tea-time biscuits, namkeen, chips, instant noodles, and vermicelli.", "Aisle 5", "#ea580c", "#ffedd5", "N"),
    ("Fruits & Vegetables", "fruits-vegetables", "Farm-fresh daily vegetables, greens, and seasonal fruits.", "Aisle 6", "#16a34a", "#dcfce7", "F"),
    ("Personal Care & Hygiene", "personal-care-hygiene", "Soaps, shampoos, oral care, skincare, and daily hygiene essentials.", "Aisle 7", "#0891b2", "#cffafe", "P"),
    ("Household & Cleaning", "household-cleaning", "Detergents, dishwash liquids, disinfectants, and paper goods.", "Aisle 8", "#4f46e5", "#e0e7ff", "H"),
    ("Breakfast, Sauces & Spreads", "breakfast-sauces-spreads", "Cereals, oats, jams, ketchup, peanut butter, honey, and pickles.", "Aisle 9", "#be185d", "#fce7f3", "J"),
]

# 112 realistic supermarket products
# Tuple: (sku, name, brand, category, unit, price, aisle, reorder_level, is_featured, shelf_life_days, base_daily_demand, stock_profile, description)
PRODUCTS = [
    # --- 1. Dairy & Bakery (14 items) ---
    ("DAI-001", "Aavin Green Magic Milk", "Aavin", "Dairy & Bakery", "500 ml", 28.00, "Aisle 1 - Cold Case A", 25, True, 4, 28, "normal", "Standardized fresh milk with 4.5% fat, ideal for tea, coffee, and daily cooking."),
    ("DAI-002", "Aavin Nice Toned Milk", "Aavin", "Dairy & Bakery", "500 ml", 24.00, "Aisle 1 - Cold Case A", 25, True, 4, 24, "normal", "Fresh toned milk rich in calcium and protein with 3.0% milk fat."),
    ("DAI-003", "Aavin Full Cream Milk", "Aavin", "Dairy & Bakery", "500 ml", 32.00, "Aisle 1 - Cold Case A", 20, False, 4, 16, "normal", "Rich creamy full-fat milk suited for desserts, curd setting, and filter coffee."),
    ("DAI-004", "Amul Taaza Toned Milk", "Amul", "Dairy & Bakery", "1 L", 72.00, "Aisle 1 - Shelf B", 20, True, 90, 14, "normal", "UHT treated long-life toned milk pack requiring no refrigeration before opening."),
    ("DAI-005", "Amul Pasteurised Butter", "Amul", "Dairy & Bakery", "100 g", 58.00, "Aisle 1 - Cold Case B", 18, True, 120, 16, "normal", "Classic creamy salted table butter made from pure milk fat."),
    ("DAI-006", "Amul Cheese Slices", "Amul", "Dairy & Bakery", "200 g", 145.00, "Aisle 1 - Cold Case B", 12, False, 150, 8, "normal", "10 individually wrapped processed cheddar cheese slices for sandwiches and burgers."),
    ("DAI-007", "Hatsun Fresh Curd", "Hatsun", "Dairy & Bakery", "400 g", 40.00, "Aisle 1 - Cold Case A", 20, False, 7, 15, "expiring_soon", "Thick, creamy set curd fermented with active probiotic cultures."),
    ("DAI-008", "Milky Mist Malai Paneer", "Milky Mist", "Dairy & Bakery", "200 g", 98.00, "Aisle 1 - Cold Case B", 15, True, 14, 12, "low_stock", "Soft vacuum-packed fresh cottage cheese cubes for curries and tikka."),
    ("DAI-009", "Britannia Whole Wheat Bread", "Britannia", "Dairy & Bakery", "400 g", 52.00, "Aisle 1 - Bakery Rack", 20, True, 6, 22, "normal", "Soft sliced 100% whole wheat brown bread high in dietary fiber."),
    ("DAI-010", "Britannia Daily Fresh Milk Bread", "Britannia", "Dairy & Bakery", "400 g", 45.00, "Aisle 1 - Bakery Rack", 20, False, 6, 18, "expiring_soon", "Enriched soft white milk bread slices perfect for daily toast."),
    ("DAI-011", "Modern Burger Buns", "Modern", "Dairy & Bakery", "200 g", 35.00, "Aisle 1 - Bakery Rack", 12, False, 6, 7, "normal", "Pack of 4 sesame-topped soft bakery burger buns."),
    ("DAI-012", "SKM Fresh White Eggs", "SKM", "Dairy & Bakery", "6 pcs", 48.00, "Aisle 1 - Egg Bay", 20, False, 14, 14, "normal", "Hygienically cleaned farm-fresh grade A table eggs."),
    ("DAI-013", "Cavins Chocolate Milkshake", "Cavins", "Dairy & Bakery", "180 ml", 35.00, "Aisle 1 - Cold Case C", 15, False, 120, 9, "expired_mixed", "Ready-to-drink Belgian chocolate dairy milkshake with zinc and vitamins."),
    ("DAI-014", "Milky Mist Fruit Yogurt Cup", "Milky Mist", "Dairy & Bakery", "100 g", 38.00, "Aisle 1 - Cold Case C", 10, False, 10, 5, "expired_only", "Creamy mango-flavored probiotic yogurt cup."),

    # --- 2. Rice, Grains & Pulses (13 items) ---
    ("GRN-001", "Ponni Boiled Rice", "Udhaiyam", "Rice, Grains & Pulses", "5 kg", 345.00, "Aisle 2 - Bay A", 15, True, 365, 13, "normal", "Premium aged Thanjavur Ponni parboiled rice with soft non-sticky texture."),
    ("GRN-002", "Ponni Raw Rice", "Udhaiyam", "Rice, Grains & Pulses", "1 kg", 70.00, "Aisle 2 - Bay A", 18, False, 365, 10, "normal", "Everyday raw Ponni rice ideal for pongal, idli batter, and daily meals."),
    ("GRN-003", "India Gate Classic Basmati Rice", "India Gate", "Rice, Grains & Pulses", "1 kg", 142.00, "Aisle 2 - Bay A", 15, True, 365, 11, "normal", "2-year aged extra-long grain aromatic basmati rice for biryani and pulao."),
    ("GRN-004", "India Gate Basmati Rice Economy", "India Gate", "Rice, Grains & Pulses", "5 kg", 615.00, "Aisle 2 - Bay A", 10, False, 365, 6, "normal", "Family value pack of fluffy aromatic long-grain basmati rice."),
    ("GRN-005", "Sona Masoori Rice", "24 Mantra", "Rice, Grains & Pulses", "5 kg", 320.00, "Aisle 2 - Bay A", 12, False, 365, 8, "normal", "Lightweight aromatic medium-grain Sona Masoori rice."),
    ("GRN-006", "Aashirvaad Shudh Chakki Atta", "Aashirvaad", "Rice, Grains & Pulses", "5 kg", 268.00, "Aisle 2 - Bay B", 15, True, 180, 12, "normal", "100% MP Sharbati whole wheat flour milled in traditional stone chakkis."),
    ("GRN-007", "Tata Sampann Unpolished Toor Dal", "Tata Sampann", "Rice, Grains & Pulses", "1 kg", 168.00, "Aisle 2 - Bay C", 18, True, 270, 15, "normal", "Protein-rich unpolished pigeon pea lentils preserving natural nutrition."),
    ("GRN-008", "Tata Sampann Moong Dal", "Tata Sampann", "Rice, Grains & Pulses", "1 kg", 148.00, "Aisle 2 - Bay C", 14, False, 270, 8, "normal", "Quick-cooking split yellow green gram ideal for khichdi and payasam."),
    ("GRN-009", "Udhaiyam Whole Urad Dal", "Udhaiyam", "Rice, Grains & Pulses", "1 kg", 154.00, "Aisle 2 - Bay C", 14, False, 270, 9, "normal", "Sorted white urad gota lentils ideal for crispy dosas and fluffy idlis."),
    ("GRN-010", "Udhaiyam Chana Dal", "Udhaiyam", "Rice, Grains & Pulses", "500 g", 68.00, "Aisle 2 - Bay C", 14, False, 270, 7, "normal", "Split Bengal gram lentils for vadai, curries, and sweets."),
    ("GRN-011", "Naga Double Roasted Rava", "Naga", "Rice, Grains & Pulses", "500 g", 44.00, "Aisle 2 - Bay B", 16, False, 150, 9, "low_stock", "Hygienically roasted semolina for lump-free upma and kesari."),
    ("GRN-012", "Pillsbury Multigrain Atta", "Pillsbury", "Rice, Grains & Pulses", "2 kg", 136.00, "Aisle 2 - Bay B", 12, False, 150, 6, "normal", "Blend of 7 nutritious grains including wheat, oats, ragi, and soy."),
    ("GRN-013", "Manna Ragi Flour", "Manna", "Rice, Grains & Pulses", "500 g", 58.00, "Aisle 2 - Bay B", 12, False, 180, 5, "normal", "Calcium-rich sprouted finger millet flour for porridge and rotis."),

    # --- 3. Cooking Oils & Masalas (13 items) ---
    ("OIL-001", "Gold Winner Refined Sunflower Oil", "Gold Winner", "Cooking Oils & Masalas", "1 L", 142.00, "Aisle 3 - Bay A", 20, True, 270, 17, "normal", "Light, vitamin-enriched refined sunflower oil suitable for everyday Indian frying."),
    ("OIL-002", "Fortune Sunlite Sunflower Oil", "Fortune", "Cooking Oils & Masalas", "1 L", 148.00, "Aisle 3 - Bay A", 18, False, 270, 11, "normal", "Clear, odorless sunflower cooking oil fortified with Vitamins A & D."),
    ("OIL-003", "Idhayam Gingelly Sesame Oil", "Idhayam", "Cooking Oils & Masalas", "500 ml", 218.00, "Aisle 3 - Bay A", 12, True, 300, 8, "normal", "Traditional cold-pressed sesame oil for authentic South Indian cooking."),
    ("OIL-004", "Parachute Pure Coconut Oil", "Parachute", "Cooking Oils & Masalas", "500 ml", 185.00, "Aisle 3 - Bay A", 12, False, 365, 7, "normal", "100% pure edible-grade coconut oil extracted from sun-dried coconuts."),
    ("OIL-005", "GRB Udhayam Pure Cow Ghee", "GRB", "Cooking Oils & Masalas", "200 ml", 158.00, "Aisle 3 - Bay B", 12, True, 240, 8, "normal", "Granular aromatic clarified cow butter with authentic traditional flavor."),
    ("OIL-006", "Aachi Turmeric Powder", "Aachi", "Cooking Oils & Masalas", "200 g", 56.00, "Aisle 3 - Spice Rack", 18, False, 270, 9, "normal", "Vibrant pure Salem turmeric powder rich in natural curcumin."),
    ("OIL-007", "Aachi Red Chilli Powder", "Aachi", "Cooking Oils & Masalas", "200 g", 78.00, "Aisle 3 - Spice Rack", 18, False, 270, 9, "normal", "Guntur red chilli powder offering rich color and balanced heat."),
    ("OIL-008", "Sakthi Sambar Masala", "Sakthi", "Cooking Oils & Masalas", "200 g", 68.00, "Aisle 3 - Spice Rack", 18, True, 240, 12, "normal", "Classic South Indian roasted spice blend for fragrant sambar."),
    ("OIL-009", "Everest Garam Masala", "Everest", "Cooking Oils & Masalas", "100 g", 86.00, "Aisle 3 - Spice Rack", 15, False, 240, 8, "normal", "Aromatic whole-spice blend for rich curries, gravies, and biryanis."),
    ("OIL-010", "Tata Iodised Crystal Salt", "Tata", "Cooking Oils & Masalas", "1 kg", 28.00, "Aisle 3 - Bay C", 25, False, 730, 15, "normal", "Vacuum-evaporated pure white iodised table salt."),
    ("OIL-011", "Parry's Pure White Sugar", "Parry's", "Cooking Oils & Masalas", "1 kg", 52.00, "Aisle 3 - Bay C", 25, True, 730, 18, "normal", "Sulphur-free fine white cane sugar crystals."),
    ("OIL-012", "Sakthi Coriander Powder", "Sakthi", "Cooking Oils & Masalas", "200 g", 54.00, "Aisle 3 - Spice Rack", 15, False, 240, 7, "low_stock", "Freshly ground coriander seeds for thickening and flavoring gravies."),
    ("OIL-013", "Lion Tamarind Seedless Block", "Lion", "Cooking Oils & Masalas", "500 g", 95.00, "Aisle 3 - Bay C", 12, False, 240, 6, "normal", "Hygienically cleaned seedless tamarind pulp ready for daily rasam and sambar."),

    # --- 4. Beverages, Tea & Coffee (12 items) ---
    ("BEV-001", "3 Roses Dust Tea", "Brooke Bond", "Beverages, Tea & Coffee", "250 g", 165.00, "Aisle 4 - Tea Bay", 18, True, 365, 14, "normal", "Rich Assam CTC tea blend delivering strong color and brisk flavor."),
    ("BEV-002", "Tata Tea Gold Leaf Blend", "Tata Tea", "Beverages, Tea & Coffee", "250 g", 155.00, "Aisle 4 - Tea Bay", 15, False, 365, 9, "normal", "85% Assam CTC blended with 15% long leaf tea for irresistible aroma."),
    ("BEV-003", "Bru Instant Coffee Jar", "Bru", "Beverages, Tea & Coffee", "100 g", 195.00, "Aisle 4 - Coffee Bay", 14, True, 365, 11, "normal", "70% coffee and 30% chicory instant blend for rich frothy coffee."),
    ("BEV-004", "Narasu's Udhayam Filter Coffee", "Narasu's", "Beverages, Tea & Coffee", "200 g", 132.00, "Aisle 4 - Coffee Bay", 14, False, 270, 8, "normal", "Traditional South Indian roasted Arabica and Peaberry roast powder."),
    ("BEV-005", "Lipton Pure Green Tea", "Lipton", "Beverages, Tea & Coffee", "25 bags", 160.00, "Aisle 4 - Tea Bay", 12, False, 365, 6, "normal", "Zero-calorie antioxidant-rich soothing green tea bags."),
    ("BEV-006", "Horlicks Classic Malt Refill", "Horlicks", "Beverages, Tea & Coffee", "500 g", 255.00, "Aisle 4 - Health Drinks", 12, False, 365, 7, "normal", "Nutritious malted milk health drink fortified with 23 vital nutrients."),
    ("BEV-007", "Boost Chocolate Energy Malt", "Boost", "Beverages, Tea & Coffee", "500 g", 265.00, "Aisle 4 - Health Drinks", 12, False, 365, 7, "normal", "Chocolate-flavored stamina nutrition drink mix."),
    ("BEV-008", "Tropicana 100% Orange Juice", "Tropicana", "Beverages, Tea & Coffee", "1 L", 125.00, "Aisle 4 - Juices", 14, False, 180, 8, "expiring_soon", "Refreshing orange juice packed without added preservatives."),
    ("BEV-009", "Bisleri Mineral Water", "Bisleri", "Beverages, Tea & Coffee", "1 L", 20.00, "Aisle 4 - Water Bay", 35, False, 365, 25, "normal", "Pure ozonated bottled drinking water with added minerals."),
    ("BEV-010", "Paper Boat Aamras Mango", "Paper Boat", "Beverages, Tea & Coffee", "250 ml", 35.00, "Aisle 4 - Juices", 16, False, 180, 9, "normal", "Thick Alphonso mango beverage with no artificial colors."),
    ("BEV-011", "Nescafe Classic Instant Coffee", "Nescafe", "Beverages, Tea & Coffee", "90 g", 285.00, "Aisle 4 - Coffee Bay", 10, False, 365, 5, "low_stock", "100% pure granulated Arabica and Robusta coffee beans."),
    ("BEV-012", "Real Mixed Fruit Juice", "Real", "Beverages, Tea & Coffee", "1 L", 118.00, "Aisle 4 - Juices", 12, False, 180, 7, "normal", "Blend of 9 fruits rich in Vitamin C for family breakfasts."),

    # --- 5. Snacks, Biscuits & Noodles (13 items) ---
    ("SNK-001", "Britannia Good Day Butter", "Britannia", "Snacks, Biscuits & Noodles", "200 g", 42.00, "Aisle 5 - Biscuits", 20, True, 180, 15, "normal", "Crispy golden butter cookies baked with rich dairy butter."),
    ("SNK-002", "Britannia Marie Gold Biscuits", "Britannia", "Snacks, Biscuits & Noodles", "250 g", 38.00, "Aisle 5 - Biscuits", 25, True, 180, 19, "normal", "Light, crisp low-fat wheat tea-time biscuits."),
    ("SNK-003", "Sunfeast Dark Fantasy Choco Fills", "Sunfeast", "Snacks, Biscuits & Noodles", "300 g", 135.00, "Aisle 5 - Biscuits", 14, False, 180, 8, "normal", "Crisp dark cookies filled with smooth molten chocolate."),
    ("SNK-004", "Parle-G Gold Glucose Biscuits", "Parle", "Snacks, Biscuits & Noodles", "250 g", 30.00, "Aisle 5 - Biscuits", 25, False, 180, 14, "normal", "Classic Indian glucose energy biscuits."),
    ("SNK-005", "Lay's Classic Salted Chips", "Lay's", "Snacks, Biscuits & Noodles", "90 g", 40.00, "Aisle 5 - Chips & Snacks", 20, True, 120, 15, "normal", "Thin crispy farm-grown potato chips lightly seasoned with salt."),
    ("SNK-006", "Kurkure Masala Munch", "Kurkure", "Snacks, Biscuits & Noodles", "90 g", 20.00, "Aisle 5 - Chips & Snacks", 20, False, 120, 13, "normal", "Crunchy spicy corn and rice puffs seasoned with desi masala."),
    ("SNK-007", "Maggi 2-Minute Masala Noodles", "Maggi", "Snacks, Biscuits & Noodles", "280 g", 56.00, "Aisle 5 - Noodles", 25, True, 240, 20, "normal", "4-pack family pouch of India's favorite masala instant noodles."),
    ("SNK-008", "Sunfeast YiPPee Magic Masala", "Sunfeast", "Snacks, Biscuits & Noodles", "280 g", 54.00, "Aisle 5 - Noodles", 18, False, 240, 10, "normal", "Long non-sticky round noodle block with vegetable masala mix."),
    ("SNK-009", "Haldiram's Aloo Bhujia", "Haldiram's", "Snacks, Biscuits & Noodles", "200 g", 58.00, "Aisle 5 - Namkeen", 15, False, 150, 9, "normal", "Crispy spiced potato and gram flour sev snack."),
    ("SNK-010", "Bambino Roasted Vermicelli", "Bambino", "Snacks, Biscuits & Noodles", "500 g", 48.00, "Aisle 5 - Noodles", 14, False, 240, 7, "normal", "Pre-roasted thin semolina vermicelli for upma and kheer."),
    ("SNK-011", "Britannia Toastea Milk Rusk", "Britannia", "Snacks, Biscuits & Noodles", "273 g", 55.00, "Aisle 5 - Biscuits", 15, False, 150, 8, "expiring_soon", "Twice-baked crunchy wheat and cardamom tea rusks."),
    ("SNK-012", "Cadbury Oreo Vanilla Creme", "Cadbury", "Snacks, Biscuits & Noodles", "120 g", 35.00, "Aisle 5 - Biscuits", 18, False, 180, 10, "normal", "Chocolate wafer sandwich cookies with sweet vanilla creme."),
    ("SNK-013", "Act II Golden Sizzle Popcorn", "Act II", "Snacks, Biscuits & Noodles", "90 g", 36.00, "Aisle 5 - Chips & Snacks", 14, False, 180, 7, "expired_mixed", "Ready-to-cook buttery salted instant popcorn pouch."),

    # --- 6. Fruits & Vegetables (12 items) ---
    ("FRV-001", "Fresh Farm Tomato", "FarmFresh", "Fruits & Vegetables", "1 kg", 38.00, "Aisle 6 - Produce Bin 1", 25, True, 5, 22, "normal", "Juicy red local country tomatoes picked fresh daily."),
    ("FRV-002", "Bellary Red Onion", "FarmFresh", "Fruits & Vegetables", "1 kg", 44.00, "Aisle 6 - Produce Bin 2", 30, True, 18, 24, "normal", "Medium-sized crisp pungent red onions essential for cooking."),
    ("FRV-003", "Fresh Ooty Potato", "FarmFresh", "Fruits & Vegetables", "1 kg", 42.00, "Aisle 6 - Produce Bin 3", 25, False, 20, 18, "normal", "Clean firm potatoes ideal for curries, fries, and masala."),
    ("FRV-004", "Ooty Sweet Carrot", "FarmFresh", "Fruits & Vegetables", "500 g", 36.00, "Aisle 6 - Cold Produce", 15, False, 7, 11, "expiring_soon", "Crunchy orange hill-grown carrots rich in beta-carotene."),
    ("FRV-005", "Yelakki Small Banana", "FarmFresh", "Fruits & Vegetables", "500 g", 48.00, "Aisle 6 - Fruit Stand", 18, True, 5, 14, "normal", "Naturally sweet fragrant mini bananas."),
    ("FRV-006", "Shimla Royal Gala Apple", "FarmFresh", "Fruits & Vegetables", "4 pcs", 145.00, "Aisle 6 - Fruit Stand", 14, False, 14, 9, "normal", "Crisp sweet red apples packed with fiber and antioxidants."),
    ("FRV-007", "Nagpur Sweet Orange", "FarmFresh", "Fruits & Vegetables", "1 kg", 95.00, "Aisle 6 - Fruit Stand", 12, False, 10, 7, "normal", "Easy-peel juicy oranges bursting with Vitamin C."),
    ("FRV-008", "Green Capsicum", "FarmFresh", "Fruits & Vegetables", "500 g", 45.00, "Aisle 6 - Cold Produce", 14, False, 7, 8, "normal", "Crisp glossy green bell peppers for stir-fries and fried rice."),
    ("FRV-009", "Curry Leaves & Coriander Combo", "FarmFresh", "Fruits & Vegetables", "2 bunches", 20.00, "Aisle 6 - Herb Rack", 18, False, 3, 15, "expiring_soon", "Fresh aromatic green herbs harvested every morning."),
    ("FRV-010", "Peeled Farm Garlic", "FarmFresh", "Fruits & Vegetables", "250 g", 58.00, "Aisle 6 - Produce Bin 4", 14, False, 21, 9, "normal", "Aromatic bold garlic pods for tadka and pastes."),
    ("FRV-011", "Fresh Organic Ginger", "FarmFresh", "Fruits & Vegetables", "250 g", 42.00, "Aisle 6 - Produce Bin 4", 14, False, 18, 9, "low_stock", "Juicy fibrous ginger roots great for chai and curries."),
    ("FRV-012", "Pomegranate Ruby Fresh", "FarmFresh", "Fruits & Vegetables", "500 g", 110.00, "Aisle 6 - Fruit Stand", 12, False, 12, 6, "normal", "Sweet deep-red Bhagwa pomegranates."),

    # --- 7. Personal Care & Hygiene (12 items) ---
    ("PRC-001", "Mysore Sandal Gold Soap", "Mysore Sandal", "Personal Care & Hygiene", "150 g", 82.00, "Aisle 7 - Bath Bay", 15, True, 730, 10, "normal", "Traditional pure sandalwood oil bathing soap bar."),
    ("PRC-002", "Dove Cream Beauty Bathing Bar", "Dove", "Personal Care & Hygiene", "3 x 100 g", 198.00, "Aisle 7 - Bath Bay", 12, False, 730, 8, "normal", "1/4 moisturizing cream soap bar for gentle skin nourishment."),
    ("PRC-003", "Colgate Strong Teeth Paste", "Colgate", "Personal Care & Hygiene", "200 g", 112.00, "Aisle 7 - Oral Care", 18, True, 540, 12, "normal", "Calcium-boost anticavity toothpaste for family protection."),
    ("PRC-004", "Pepsodent Germicheck", "Pepsodent", "Personal Care & Hygiene", "150 g", 94.00, "Aisle 7 - Oral Care", 14, False, 540, 7, "normal", "Long-lasting cavity & germ protection mint toothpaste."),
    ("PRC-005", "Clinic Plus Strong & Long Shampoo", "Clinic Plus", "Personal Care & Hygiene", "340 ml", 210.00, "Aisle 7 - Hair Care", 12, False, 730, 7, "normal", "Milk protein enriched daily shampoo for stronger hair."),
    ("PRC-006", "Head & Shoulders Cool Menthol", "Head & Shoulders", "Personal Care & Hygiene", "340 ml", 345.00, "Aisle 7 - Hair Care", 10, False, 730, 5, "normal", "Cooling menthol anti-dandruff shampoo."),
    ("PRC-007", "Dettol Original Liquid Handwash", "Dettol", "Personal Care & Hygiene", "200 ml", 92.00, "Aisle 7 - Hygiene", 16, True, 730, 9, "normal", "Trusted antibacterial pump handwash protecting against 99.9% germs."),
    ("PRC-008", "Nivea Soft Light Moisturiser", "Nivea", "Personal Care & Hygiene", "100 ml", 185.00, "Aisle 7 - Skin Care", 10, False, 730, 5, "normal", "Vitamin E and jojoba oil quick-absorbing cream."),
    ("PRC-009", "Oral-B Classic Toothbrush Twin", "Oral-B", "Personal Care & Hygiene", "2 pcs", 60.00, "Aisle 7 - Oral Care", 14, False, 1095, 7, "normal", "End-rounded medium bristles for gentle plaque removal."),
    ("PRC-010", "Whisper Ultra Clean XL+", "Whisper", "Personal Care & Hygiene", "15 pads", 165.00, "Aisle 7 - Hygiene", 12, False, 730, 6, "normal", "Soft Dri-Weave sanitary protection pads."),
    ("PRC-011", "Himalaya Neem Face Wash", "Himalaya", "Personal Care & Hygiene", "150 ml", 175.00, "Aisle 7 - Skin Care", 12, False, 540, 6, "low_stock", "Soap-free herbal purifying neem and turmeric gel cleanser."),
    ("PRC-012", "Santoor Sandal & Turmeric Soap", "Santoor", "Personal Care & Hygiene", "4 x 100 g", 140.00, "Aisle 7 - Bath Bay", 14, False, 730, 8, "normal", "Value family pack of glowing skin bathing bars."),

    # --- 8. Household & Cleaning (12 items) ---
    ("HHC-001", "Surf Excel Easy Wash Detergent", "Surf Excel", "Household & Cleaning", "1 kg", 148.00, "Aisle 8 - Laundry", 18, True, 730, 14, "normal", "Super-fine stain removal detergent powder for hand and machine wash."),
    ("HHC-002", "Ariel Matic Front Load Powder", "Ariel", "Household & Cleaning", "1 kg", 245.00, "Aisle 8 - Laundry", 12, False, 730, 7, "normal", "Low-foam enzyme detergent formulated for front-load washing machines."),
    ("HHC-003", "Tide Plus Jasmine & Rose", "Tide", "Household & Cleaning", "1 kg", 128.00, "Aisle 8 - Laundry", 15, False, 730, 8, "normal", "Bright whitening laundry powder with lasting floral fragrance."),
    ("HHC-004", "Vim Lemon Dishwash Gel", "Vim", "Household & Cleaning", "500 ml", 115.00, "Aisle 8 - Dishcare", 18, True, 730, 12, "normal", "Concentrated lemon power dishwash gel leaving utensils sparkling clean."),
    ("HHC-005", "Lizol Citrus Floor Disinfectant", "Lizol", "Household & Cleaning", "975 ml", 195.00, "Aisle 8 - Floor Care", 15, True, 730, 10, "normal", "Kills 99.9% germs while leaving a fresh citrus scent across floors."),
    ("HHC-006", "Harpic Power Plus Toilet Cleaner", "Harpic", "Household & Cleaning", "500 ml", 108.00, "Aisle 8 - Bath Care", 14, False, 730, 8, "normal", "Thick clinging gel formula removing tough limescale and stains."),
    ("HHC-007", "Colin Glass & Surface Cleaner", "Colin", "Household & Cleaning", "500 ml", 98.00, "Aisle 8 - Surfaces", 12, False, 730, 6, "normal", "Shine booster spray for mirrors, glass tables, and appliances."),
    ("HHC-008", "Origami Soft Facial Tissues", "Origami", "Household & Cleaning", "100 pulls", 68.00, "Aisle 8 - Paper Bay", 15, False, 1095, 7, "normal", "2-ply soft absorbent virgin pulp tissue box."),
    ("HHC-009", "Scotch-Brite Scrub Pad Pack", "Scotch-Brite", "Household & Cleaning", "3 pcs", 65.00, "Aisle 8 - Dishcare", 16, False, 1095, 8, "normal", "Long-lasting heavy-duty scouring pads for pots and pans."),
    ("HHC-010", "Good Knight Gold Flash Refill", "Good Knight", "Household & Cleaning", "45 ml", 82.00, "Aisle 8 - Home Care", 14, False, 730, 7, "low_stock", "Dual-mode mosquito repellent liquid vaporiser refill."),
    ("HHC-011", "Comfort After Wash Fabric Conditioner", "Comfort", "Household & Cleaning", "860 ml", 215.00, "Aisle 8 - Laundry", 10, False, 540, 5, "normal", "Morning fresh fabric softener keeping clothes silky and fragrant."),
    ("HHC-012", "Exo Touch & Shine Dishwash Bar", "Exo", "Household & Cleaning", "500 g", 48.00, "Aisle 8 - Dishcare", 16, False, 730, 9, "normal", "Anti-bacterial cyclozan dishwashing scrub bar."),

    # --- 9. Breakfast, Sauces & Spreads (14 items) ---
    ("BRK-001", "Kellogg's Corn Flakes Original", "Kellogg's", "Breakfast, Sauces & Spreads", "475 g", 195.00, "Aisle 9 - Cereals", 14, True, 270, 9, "normal", "Golden crunchy corn flakes fortified with Iron and B Vitamins."),
    ("BRK-002", "Quaker Rolled Oats Pouch", "Quaker", "Breakfast, Sauces & Spreads", "1 kg", 198.00, "Aisle 9 - Cereals", 14, True, 300, 10, "normal", "100% natural wholegrain oats rich in soluble beta-glucan fiber."),
    ("BRK-003", "Kissan Mixed Fruit Jam", "Kissan", "Breakfast, Sauces & Spreads", "500 g", 168.00, "Aisle 9 - Spreads", 16, True, 270, 13, "normal", "Sweet smooth spread crafted with 8 real fruit pulps."),
    ("BRK-004", "Kissan Fresh Tomato Ketchup", "Kissan", "Breakfast, Sauces & Spreads", "500 g", 122.00, "Aisle 9 - Sauces", 18, True, 270, 14, "normal", "Tangy 100% real tomato ketchup pouch for snacks and noodles."),
    ("BRK-005", "Pintola Classic Peanut Butter", "Pintola", "Breakfast, Sauces & Spreads", "350 g", 155.00, "Aisle 9 - Spreads", 12, False, 300, 6, "normal", "High-protein creamy roasted peanut butter spread."),
    ("BRK-006", "Dabur Pure Wildflower Honey", "Dabur", "Breakfast, Sauces & Spreads", "500 g", 235.00, "Aisle 9 - Spreads", 12, True, 540, 7, "normal", "100% pure NMR-tested natural honey."),
    ("BRK-007", "Nutella Hazelnut Cocoa Spread", "Nutella", "Breakfast, Sauces & Spreads", "350 g", 390.00, "Aisle 9 - Spreads", 10, False, 300, 5, "normal", "Iconic creamy chocolate hazelnut spread for breads and crepes."),
    ("BRK-008", "Mother's Recipe Mango Pickle", "Mother's Recipe", "Breakfast, Sauces & Spreads", "300 g", 95.00, "Aisle 9 - Pickles", 14, False, 365, 7, "normal", "Traditional spiced raw mango pickle in cold-pressed oil."),
    ("BRK-009", "Kellogg's Muesli Fruit & Nut", "Kellogg's", "Breakfast, Sauces & Spreads", "500 g", 295.00, "Aisle 9 - Cereals", 10, False, 240, 5, "expiring_soon", "Multigrain breakfast cereal loaded with raisins, almonds, and papaya."),
    ("BRK-010", "Saffola Classic Masala Oats", "Saffola", "Breakfast, Sauces & Spreads", "500 g", 185.00, "Aisle 9 - Cereals", 12, False, 240, 7, "normal", "Savory Indian spiced wholegrain oats ready in 3 minutes."),
    ("BRK-011", "MTR Ready Idli Dosa Podi", "MTR", "Breakfast, Sauces & Spreads", "200 g", 88.00, "Aisle 9 - Pickles", 14, False, 240, 7, "normal", "Roasted lentil and red chilli chutney powder."),
    ("BRK-012", "Maggi Rich Tomato Sauce", "Maggi", "Breakfast, Sauces & Spreads", "500 g", 118.00, "Aisle 9 - Sauces", 14, False, 270, 6, "normal", "Classic thick tomato sauce bottle."),
    ("BRK-013", "Ching's Schezwan Chutney", "Ching's", "Breakfast, Sauces & Spreads", "250 g", 92.00, "Aisle 9 - Sauces", 14, False, 270, 8, "low_stock", "Fiery Desi Chinese cooking chutney and dip."),
    ("BRK-014", "Hershey's Chocolate Syrup", "Hershey's", "Breakfast, Sauces & Spreads", "200 g", 115.00, "Aisle 9 - Spreads", 10, False, 365, 4, "expired_mixed", "Smooth chocolate topping syrup for milkshakes and pancakes."),
]


def sql_escape(val: str | None) -> str:
    if val is None:
        return "NULL"
    return "'" + str(val).replace("\\", "\\\\").replace("'", "''") + "'"


def generate_svg_images():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    cat_style = {c[0]: (c[4], c[5], c[6]) for c in CATEGORIES}
    for sku, name, brand, category, unit, price, *_ in PRODUCTS:
        accent, bg, badge = cat_style[category]
        short_brand = brand[:14]
        short_name = name[:24]
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="320" height="240" viewBox="0 0 320 240">
  <defs>
    <linearGradient id="g_{sku}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{bg}"/>
      <stop offset="100%" stop-color="#ffffff"/>
    </linearGradient>
  </defs>
  <rect width="320" height="240" rx="18" fill="url(#g_{sku})" stroke="#e2e8f0" stroke-width="1.5"/>
  <circle cx="160" cy="96" r="46" fill="{accent}" fill-opacity="0.14"/>
  <circle cx="160" cy="96" r="32" fill="{accent}" fill-opacity="0.9"/>
  <text x="160" y="106" text-anchor="middle" font-family="Inter, Arial, sans-serif" font-size="28" font-weight="700" fill="#ffffff">{badge}</text>
  <rect x="24" y="18" width="94" height="24" rx="12" fill="#ffffff" fill-opacity="0.92" stroke="{accent}" stroke-opacity="0.3"/>
  <text x="71" y="34" text-anchor="middle" font-family="Inter, Arial, sans-serif" font-size="11" font-weight="600" fill="{accent}">{short_brand}</text>
  <text x="160" y="168" text-anchor="middle" font-family="Inter, Arial, sans-serif" font-size="15" font-weight="700" fill="#0f172a">{short_name}</text>
  <text x="160" y="192" text-anchor="middle" font-family="Inter, Arial, sans-serif" font-size="12" font-weight="500" fill="#475569">{unit}  •  Rs. {price:.0f}</text>
</svg>
"""
        (IMG_DIR / f"{sku}.svg").write_text(svg, encoding="utf-8")


def main():
    rng = random.Random(42)
    today = date.today()
    now = datetime.now().replace(microsecond=0)
    DEMO_DIR.mkdir(parents=True, exist_ok=True)

    generate_svg_images()

    # 1. products_demo.csv & batches_demo.csv
    products_rows = []
    batches_rows = []

    for idx, p in enumerate(PRODUCTS, start=1):
        sku, name, brand, cat, unit, price, aisle, reorder, featured, shelf_life, base_demand, profile, desc = p
        image_url = f"/images/products/{sku}.svg"
        products_rows.append({
            "id": idx,
            "sku": sku,
            "name": name,
            "brand": brand,
            "category": cat,
            "unit": unit,
            "price": f"{price:.2f}",
            "aisle_location": aisle,
            "reorder_level": reorder,
            "image_url": image_url,
            "is_featured": "true" if featured else "false",
            "popularity_score": int(base_demand * 10 + rng.randint(5, 45)),
            "description": desc,
            "data_source": "demo",
        })

        # Create realistic batch rows per product
        if profile == "normal":
            qty1 = max(reorder + 25, int(base_demand * 5))
            mfg1 = today - timedelta(days=min(30, max(1, shelf_life // 4)))
            exp1 = today + timedelta(days=max(20, shelf_life))
            batches_rows.append({
                "sku": sku,
                "batch_number": f"B-{sku}-01",
                "quantity": qty1,
                "initial_quantity": qty1 + 20,
                "cost_price": f"{price * 0.78:.2f}",
                "manufactured_date": mfg1.isoformat(),
                "expiry_date": exp1.isoformat(),
                "is_expired": "false",
                "data_source": "demo",
            })
        elif profile == "low_stock":
            qty1 = max(2, reorder // 3)
            mfg1 = today - timedelta(days=15)
            exp1 = today + timedelta(days=max(30, shelf_life))
            batches_rows.append({
                "sku": sku,
                "batch_number": f"B-{sku}-01",
                "quantity": qty1,
                "initial_quantity": qty1 + 35,
                "cost_price": f"{price * 0.78:.2f}",
                "manufactured_date": mfg1.isoformat(),
                "expiry_date": exp1.isoformat(),
                "is_expired": "false",
                "data_source": "demo",
            })
        elif profile == "expiring_soon":
            soon_days = rng.randint(3, 10)
            qty_soon = max(8, reorder // 2)
            batches_rows.append({
                "sku": sku,
                "batch_number": f"B-{sku}-NEAR",
                "quantity": qty_soon,
                "initial_quantity": qty_soon + 15,
                "cost_price": f"{price * 0.78:.2f}",
                "manufactured_date": (today - timedelta(days=max(2, shelf_life - soon_days))).isoformat(),
                "expiry_date": (today + timedelta(days=soon_days)).isoformat(),
                "is_expired": "false",
                "data_source": "demo",
            })
            qty_fresh = reorder + 18
            batches_rows.append({
                "sku": sku,
                "batch_number": f"B-{sku}-FRESH",
                "quantity": qty_fresh,
                "initial_quantity": qty_fresh,
                "cost_price": f"{price * 0.78:.2f}",
                "manufactured_date": (today - timedelta(days=1)).isoformat(),
                "expiry_date": (today + timedelta(days=max(21, shelf_life))).isoformat(),
                "is_expired": "false",
                "data_source": "demo",
            })
        elif profile == "expired_mixed":
            # Expired batch MUST be excluded from available stock, fresh batch remains sellable
            batches_rows.append({
                "sku": sku,
                "batch_number": f"B-{sku}-OLD",
                "quantity": 9,
                "initial_quantity": 25,
                "cost_price": f"{price * 0.78:.2f}",
                "manufactured_date": (today - timedelta(days=120)).isoformat(),
                "expiry_date": (today - timedelta(days=5)).isoformat(),
                "is_expired": "true",
                "data_source": "demo",
            })
            batches_rows.append({
                "sku": sku,
                "batch_number": f"B-{sku}-NEW",
                "quantity": reorder + 22,
                "initial_quantity": reorder + 22,
                "cost_price": f"{price * 0.78:.2f}",
                "manufactured_date": (today - timedelta(days=5)).isoformat(),
                "expiry_date": (today + timedelta(days=max(45, shelf_life))).isoformat(),
                "is_expired": "false",
                "data_source": "demo",
            })
        elif profile == "expired_only":
            batches_rows.append({
                "sku": sku,
                "batch_number": f"B-{sku}-EXP",
                "quantity": 12,
                "initial_quantity": 20,
                "cost_price": f"{price * 0.78:.2f}",
                "manufactured_date": (today - timedelta(days=20)).isoformat(),
                "expiry_date": (today - timedelta(days=3)).isoformat(),
                "is_expired": "true",
                "data_source": "demo",
            })

    with open(DEMO_DIR / "products_demo.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(products_rows[0].keys()))
        writer.writeheader()
        writer.writerows(products_rows)

    with open(DEMO_DIR / "batches_demo.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(batches_rows[0].keys()))
        writer.writeheader()
        writer.writerows(batches_rows)

    # 2. offers_demo.csv (14 active offers + 3 expired offers)
    offers_spec = [
        ("Fresh Morning Dairy Deal", "Save Rs. 4 on Amul Pasteurised Butter 100g", "DAI-005", "", "flat", 4.00, 1, -10, 20, True),
        ("Whole Wheat Bread Offer", "10% off Britannia Whole Wheat Bread", "DAI-009", "", "percentage", 10.00, 1, -7, 15, True),
        ("Ponni Rice Family Saver", "Flat Rs. 25 off 5kg Ponni Boiled Rice", "GRN-001", "", "flat", 25.00, 1, -12, 18, True),
        ("Basmati Festival Offer", "12% off India Gate Classic Basmati 1kg", "GRN-003", "", "percentage", 12.00, 1, -5, 25, True),
        ("Toor Dal Essential Deal", "Save Rs. 15 on Tata Sampann Toor Dal", "GRN-007", "", "flat", 15.00, 1, -8, 14, True),
        ("Sunflower Oil Saver", "8% off Gold Winner Sunflower Oil 1L", "OIL-001", "", "percentage", 8.00, 1, -6, 20, True),
        ("Tea Time Special", "10% off 3 Roses Dust Tea 250g", "BEV-001", "", "percentage", 10.00, 1, -9, 21, True),
        ("Instant Coffee Promo", "Flat Rs. 20 off Bru Instant Coffee 100g", "BEV-003", "", "flat", 20.00, 1, -4, 16, True),
        ("Biscuit & Snack Festival", "10% off all Snacks, Biscuits & Noodles", "", "Snacks, Biscuits & Noodles", "percentage", 10.00, 1, -5, 14, True),
        ("Sparkling Home Combo", "15% off Surf Excel Easy Wash 1kg", "HHC-001", "", "percentage", 15.00, 1, -7, 12, True),
        ("Dishcare Discount", "Flat Rs. 12 off Vim Lemon Dishwash Gel", "HHC-004", "", "flat", 12.00, 1, -3, 18, True),
        ("Healthy Breakfast Week", "10% off Quaker Rolled Oats 1kg", "BRK-002", "", "percentage", 10.00, 1, -5, 20, True),
        ("Sweet Jam Treat", "Flat Rs. 18 off Kissan Mixed Fruit Jam 500g", "BRK-003", "", "flat", 18.00, 1, -6, 15, True),
        ("Near-Expiry Fresh Clearance", "20% clearance off Hatsun Fresh Curd", "DAI-007", "", "percentage", 20.00, 1, -2, 6, True),
        # Expired offers (for testing automatic deactivation)
        ("Last Month Diwali Grains Offer", "15% off Sona Masoori Rice (Expired)", "GRN-005", "", "percentage", 15.00, 1, -40, -10, True),
        ("Previous Weekend Produce Deal", "Rs. 10 off Shimla Apples (Expired)", "FRV-006", "", "flat", 10.00, 1, -25, -4, True),
        ("Expired Beverage Flash Sale", "10% off Tropicana Juice (Expired)", "BEV-008", "", "percentage", 10.00, 1, -30, -2, False),
    ]
    offers_rows = []
    for o in offers_spec:
        title, desc, sku, cat, dtype, dval, min_q, start_d, end_d, active = o
        offers_rows.append({
            "title": title,
            "description": desc,
            "sku": sku,
            "category": cat,
            "discount_type": dtype,
            "discount_value": f"{dval:.2f}",
            "min_quantity": min_q,
            "start_date": (now + timedelta(days=start_d)).strftime("%Y-%m-%d %H:%M:%S"),
            "end_date": (now + timedelta(days=end_d)).strftime("%Y-%m-%d %H:%M:%S"),
            "is_active": "true" if active else "false",
            "data_source": "demo",
        })

    with open(DEMO_DIR / "offers_demo.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(offers_rows[0].keys()))
        writer.writeheader()
        writer.writerows(offers_rows)

    # 3. sales_demo.csv (150 days of realistic receipts & planted co-purchase patterns)
    sku_to_product = {p[0]: p for p in PRODUCTS}
    all_skus = [p[0] for p in PRODUCTS if p[0] != "DAI-014"]  # exclude expired-only item from regular sales
    top_daily_skus = [p[0] for p in PRODUCTS if p[10] >= 11 and p[0] != "DAI-014"]

    # Co-purchase basket motifs for genuine Apriori Market Basket Analysis discovery
    baskets = [
        (["DAI-009", "DAI-005", "BRK-003", "DAI-001"], 0.20),   # Bread + Butter + Jam + Milk
        (["GRN-001", "GRN-007", "OIL-001", "OIL-008"], 0.18),   # Ponni Rice + Toor Dal + Sunflower Oil + Sambar Masala
        (["BEV-001", "OIL-011", "SNK-002", "DAI-001"], 0.19),   # Tea + Sugar + Marie Biscuits + Milk
        (["SNK-007", "BRK-004", "SNK-005"], 0.16),              # Maggi + Tomato Ketchup + Lays
        (["BEV-003", "DAI-004", "BRK-002"], 0.12),              # Bru Coffee + Amul Taaza Milk + Quaker Oats
        (["HHC-001", "HHC-004", "HHC-005"], 0.13),              # Surf Excel + Vim Gel + Lizol
        (["FRV-001", "FRV-002", "FRV-003", "FRV-009"], 0.17),   # Tomato + Onion + Potato + Herbs
        (["GRN-006", "OIL-005", "DAI-008"], 0.11),              # Atta + Ghee + Paneer
        (["PRC-003", "PRC-001", "PRC-007"], 0.11),              # Colgate + Mysore Sandal + Dettol Handwash
    ]

    sales_rows = []
    tx_counter = 1
    num_days = 150
    payment_methods = ["UPI", "Card", "Cash", "UPI", "UPI"]
    channels = ["in_store_pos", "in_store_pos", "in_store_pos", "online_pickup"]

    for day_offset in range(num_days, 0, -1):
        sale_day = today - timedelta(days=day_offset)
        dow = sale_day.weekday()  # 0=Mon, 5=Sat, 6=Sun
        weekend_mult = 1.38 if dow >= 5 else (1.12 if dow == 4 else 1.0)
        payday_mult = 1.18 if sale_day.day <= 5 else 1.0
        trend_mult = 1.0 + (num_days - day_offset) * 0.0012
        baskets_today = int(round((11 + rng.randint(0, 4)) * weekend_mult * payday_mult * trend_mult))

        for b_idx in range(baskets_today):
            tx_code = f"DEMO-{sale_day.strftime('%Y%m%d')}-{tx_counter:05d}"
            tx_counter += 1
            hour = rng.randint(8, 21)
            minute = rng.randint(0, 59)
            sale_dt = f"{sale_day.isoformat()} {hour:02d}:{minute:02d}:00"
            pay_method = rng.choice(payment_methods)
            channel = rng.choice(channels)

            chosen_skus = []
            # Pick a primary motif with realistic drop-ins
            r = rng.random()
            cum = 0.0
            for motif, prob in baskets:
                cum += prob
                if r <= cum * 0.65:
                    # Include at least 2-4 correlated items from the motif
                    k = rng.randint(2, len(motif))
                    chosen_skus.extend(motif[:k])
                    if rng.random() < 0.72 and len(motif) >= 3:
                        chosen_skus = list(dict.fromkeys(chosen_skus + [rng.choice(motif)]))
                    break

            # Add 1-3 extra supermarket items
            extra_count = rng.randint(1, 3) if chosen_skus else rng.randint(2, 5)
            for _ in range(extra_count):
                pool = top_daily_skus if rng.random() < 0.55 else all_skus
                s = rng.choice(pool)
                if s not in chosen_skus:
                    chosen_skus.append(s)

            for sku in chosen_skus:
                prod = sku_to_product[sku]
                price = prod[5]
                qty = 1 if price >= 180 else rng.choices([1, 2, 3], weights=[0.65, 0.25, 0.10])[0]
                sales_rows.append({
                    "transaction_code": tx_code,
                    "sale_date": sale_dt,
                    "sku": sku,
                    "quantity": qty,
                    "unit_price": f"{price:.2f}",
                    "discount_amount": "0.00",
                    "payment_method": pay_method,
                    "channel": channel,
                    "data_source": "demo",
                })

    with open(DEMO_DIR / "sales_demo.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(sales_rows[0].keys()))
        writer.writeheader()
        writer.writerows(sales_rows)

    # 4. Generate database/sample_data.sql for pure MySQL direct import
    lines = [
        "-- ============================================================================",
        "-- Sample Demo Dataset SQL Seed (Generated by database/generate_demo_dataset.py)",
        f"-- Products: {len(products_rows)} | Batches: {len(batches_rows)} | Offers: {len(offers_rows)} | Sale Items: {len(sales_rows)}",
        "-- ============================================================================",
        "USE supermarket_db;",
        "SET FOREIGN_KEY_CHECKS = 0;",
        "",
        "-- Categories",
    ]
    cat_id_map = {}
    for cid, (cname, cslug, cdesc, aisle_zone, *_) in enumerate(CATEGORIES, start=1):
        cat_id_map[cname] = cid
        lines.append(
            f"INSERT INTO categories (id, name, slug, description, aisle_zone) VALUES "
            f"({cid}, {sql_escape(cname)}, {sql_escape(cslug)}, {sql_escape(cdesc)}, {sql_escape(aisle_zone)}) "
            f"ON DUPLICATE KEY UPDATE description=VALUES(description), aisle_zone=VALUES(aisle_zone);"
        )

    lines.append("\n-- Products")
    sku_id_map = {}
    for r in products_rows:
        pid = r["id"]
        sku_id_map[r["sku"]] = pid
        lines.append(
            f"INSERT INTO products (id, sku, name, brand, category_id, description, unit, price, aisle_location, image_url, is_featured, is_active, popularity_score, data_source) VALUES "
            f"({pid}, {sql_escape(r['sku'])}, {sql_escape(r['name'])}, {sql_escape(r['brand'])}, {cat_id_map[r['category']]}, "
            f"{sql_escape(r['description'])}, {sql_escape(r['unit'])}, {r['price']}, {sql_escape(r['aisle_location'])}, "
            f"{sql_escape(r['image_url'])}, {1 if r['is_featured']=='true' else 0}, 1, {r['popularity_score']}, 'demo') "
            f"ON DUPLICATE KEY UPDATE price=VALUES(price), is_featured=VALUES(is_featured);"
        )

    lines.append("\n-- Product Batches & Inventory")
    inv_totals = {r["id"]: 0 for r in products_rows}
    for b in batches_rows:
        pid = sku_id_map[b["sku"]]
        if b["is_expired"] == "false":
            inv_totals[pid] += b["quantity"]
        lines.append(
            f"INSERT INTO product_batches (product_id, batch_number, quantity, initial_quantity, cost_price, manufactured_date, expiry_date, is_expired, data_source) VALUES "
            f"({pid}, {sql_escape(b['batch_number'])}, {b['quantity']}, {b['initial_quantity']}, {b['cost_price']}, "
            f"{sql_escape(b['manufactured_date'])}, {sql_escape(b['expiry_date'])}, {1 if b['is_expired']=='true' else 0}, 'demo') "
            f"ON DUPLICATE KEY UPDATE quantity=VALUES(quantity), is_expired=VALUES(is_expired);"
        )

    for r in products_rows:
        pid = r["id"]
        lines.append(
            f"INSERT INTO inventory (product_id, available_quantity, reserved_quantity, reorder_level, max_stock_level, last_restocked_at) VALUES "
            f"({pid}, {inv_totals[pid]}, 0, {r['reorder_level']}, 250, NOW()) "
            f"ON DUPLICATE KEY UPDATE available_quantity=VALUES(available_quantity), reorder_level=VALUES(reorder_level);"
        )

    lines.append("\n-- Offers")
    for o in offers_rows:
        pid_sql = str(sku_id_map[o["sku"]]) if o["sku"] else "NULL"
        cid_sql = str(cat_id_map[o["category"]]) if o["category"] else "NULL"
        lines.append(
            f"INSERT INTO offers (title, description, product_id, category_id, discount_type, discount_value, min_quantity, start_date, end_date, is_active, data_source) VALUES "
            f"({sql_escape(o['title'])}, {sql_escape(o['description'])}, {pid_sql}, {cid_sql}, {sql_escape(o['discount_type'])}, "
            f"{o['discount_value']}, {o['min_quantity']}, {sql_escape(o['start_date'])}, {sql_escape(o['end_date'])}, "
            f"{1 if o['is_active']=='true' else 0}, 'demo');"
        )

    lines.append("\n-- Historical Demo Sales (First 200 transactions preview in SQL; full 150-day dataset loaded via init_db.py)")
    grouped_tx = {}
    for sr in sales_rows:
        grouped_tx.setdefault(sr["transaction_code"], []).append(sr)

    for sid, (tx_code, items) in enumerate(list(grouped_tx.items())[:200], start=1):
        subtotal = sum(float(i["unit_price"]) * int(i["quantity"]) for i in items)
        total_items = sum(int(i["quantity"]) for i in items)
        first = items[0]
        lines.append(
            f"INSERT INTO sales (id, transaction_code, channel, total_items, subtotal, discount_amount, total_amount, payment_method, sale_date, data_source) VALUES "
            f"({sid}, {sql_escape(tx_code)}, {sql_escape(first['channel'])}, {total_items}, {subtotal:.2f}, 0.00, {subtotal:.2f}, "
            f"{sql_escape(first['payment_method'])}, {sql_escape(first['sale_date'])}, 'demo') "
            f"ON DUPLICATE KEY UPDATE total_amount=VALUES(total_amount);"
        )
        for it in items:
            pid = sku_id_map[it["sku"]]
            lt = float(it["unit_price"]) * int(it["quantity"])
            lines.append(
                f"INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, discount_amount, line_total) VALUES "
                f"({sid}, {pid}, {it['quantity']}, {it['unit_price']}, 0.00, {lt:.2f});"
            )

    lines.append("SET FOREIGN_KEY_CHECKS = 1;")
    SAMPLE_SQL_PATH.write_text("\n".join(lines), encoding="utf-8")

    print(f"Generated {len(products_rows)} products, {len(batches_rows)} batches, {len(offers_rows)} offers, {len(sales_rows)} sale items across {len(grouped_tx)} transactions.")
    print(f"Generated {len(PRODUCTS)} SVG images in {IMG_DIR}")


if __name__ == "__main__":
    main()
