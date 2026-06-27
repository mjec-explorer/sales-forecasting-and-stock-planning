# -*- coding: utf-8 -*-
"""
catalog.py
Defines the 20-dish catalog for a synthetic B2B corporate catering kitchen.

Each dish has:
- category: Hot or Cold (drives weather sensitivity)
- tier: core (near-daily, most-ordered) | regular | rotating (occasional)
- base_demand: average daily orders WHEN this dish is offered, before adjustments
- introduced_week: week index (0-based) when the dish first becomes available.
  Most dishes start at week 0; a few are introduced later to simulate
  menu rotation / cold-start (new dish has no history).
- bom: ingredient -> quantity per portion (in grams or ml, unit included in name)
"""

DISH_CATALOG = [
    # ---- CORE dishes (near-daily, highest volume; "most ordered") ----
    {"dish": "Chicken Tikka Curry", "category": "Hot", "tier": "core", "base_demand": 38,
     "introduced_week": 0,
     "bom": {"chicken_breast_g": 150, "curry_sauce_ml": 120, "basmati_rice_g": 180, "onion_g": 30}},
    {"dish": "Mediterranean Bowl", "category": "Cold", "tier": "core", "base_demand": 34,
     "introduced_week": 0,
     "bom": {"quinoa_g": 120, "feta_g": 40, "cherry_tomato_g": 60, "cucumber_g": 50, "olive_oil_ml": 15}},
    {"dish": "Classic Beef Lasagna", "category": "Hot", "tier": "core", "base_demand": 33,
     "introduced_week": 0,
     "bom": {"beef_mince_g": 130, "pasta_sheet_g": 100, "tomato_sauce_ml": 100, "mozzarella_g": 40}},
    {"dish": "Caesar Salad", "category": "Cold", "tier": "core", "base_demand": 30,
     "introduced_week": 0,
     "bom": {"romaine_lettuce_g": 100, "chicken_breast_g": 100, "parmesan_g": 20, "caesar_dressing_ml": 30}},

    # ---- REGULAR dishes (appear several times a week) ----
    {"dish": "Tomato Basil Soup", "category": "Hot", "tier": "regular", "base_demand": 20,
     "introduced_week": 0,
     "bom": {"tomato_g": 250, "basil_g": 5, "cream_ml": 30, "vegetable_stock_ml": 100}},
    {"dish": "Salmon Poke Bowl", "category": "Cold", "tier": "regular", "base_demand": 22,
     "introduced_week": 0,
     "bom": {"salmon_g": 110, "sushi_rice_g": 150, "edamame_g": 30, "soy_sauce_ml": 15, "avocado_g": 40}},
    {"dish": "Beef Goulash Stew", "category": "Hot", "tier": "regular", "base_demand": 18,
     "introduced_week": 0,
     "bom": {"beef_chunk_g": 160, "potato_g": 120, "paprika_sauce_ml": 80, "carrot_g": 40}},
    {"dish": "Falafel Wrap", "category": "Cold", "tier": "regular", "base_demand": 19,
     "introduced_week": 0,
     "bom": {"falafel_g": 120, "tortilla_wrap_g": 60, "hummus_g": 30, "mixed_greens_g": 40}},
    {"dish": "Spinach Gnocchi", "category": "Hot", "tier": "regular", "base_demand": 17,
     "introduced_week": 0,
     "bom": {"gnocchi_g": 200, "spinach_g": 80, "cream_ml": 40, "parmesan_g": 20}},
    {"dish": "Greek Salad", "category": "Cold", "tier": "regular", "base_demand": 16,
     "introduced_week": 0,
     "bom": {"cucumber_g": 60, "feta_g": 40, "olive_g": 20, "red_onion_g": 20, "olive_oil_ml": 15}},

    # ---- ROTATING dishes (occasional, lower volume, more intermittent) ----
    {"dish": "Spicy Ramen Noodles", "category": "Hot", "tier": "rotating", "base_demand": 12,
     "introduced_week": 0,
     "bom": {"ramen_noodle_g": 150, "miso_broth_ml": 200, "pork_belly_g": 60, "spring_onion_g": 10}},
    {"dish": "Tuna Nicoise Salad", "category": "Cold", "tier": "rotating", "base_demand": 11,
     "introduced_week": 0,
     "bom": {"tuna_g": 100, "green_bean_g": 60, "egg_unit": 1, "potato_g": 80, "olive_g": 15}},
    {"dish": "Mushroom Risotto", "category": "Hot", "tier": "rotating", "base_demand": 13,
     "introduced_week": 0,
     "bom": {"arborio_rice_g": 180, "mushroom_g": 100, "parmesan_g": 25, "vegetable_stock_ml": 150}},
    {"dish": "Gazpacho Andaluz", "category": "Cold", "tier": "rotating", "base_demand": 9,
     "introduced_week": 0,
     "bom": {"tomato_g": 200, "cucumber_g": 50, "bell_pepper_g": 50, "olive_oil_ml": 20}},
    {"dish": "Lamb Kebab Plate", "category": "Hot", "tier": "rotating", "base_demand": 14,
     "introduced_week": 0,
     "bom": {"lamb_g": 150, "basmati_rice_g": 150, "tzatziki_ml": 40, "tomato_g": 30}},
    {"dish": "Caprese Sandwich", "category": "Cold", "tier": "rotating", "base_demand": 10,
     "introduced_week": 0,
     "bom": {"ciabatta_g": 90, "mozzarella_g": 60, "tomato_g": 50, "basil_g": 5}},
    {"dish": "Pumpkin Curry", "category": "Hot", "tier": "rotating", "base_demand": 11,
     "introduced_week": 0,
     "bom": {"pumpkin_g": 180, "coconut_milk_ml": 100, "basmati_rice_g": 150, "curry_paste_g": 20}},

    # ---- NEW / cold-start dishes (introduced mid-timeline) ----
    {"dish": "Korean Bibimbap Bowl", "category": "Hot", "tier": "regular", "base_demand": 16,
     "introduced_week": 30,
     "bom": {"sushi_rice_g": 150, "beef_strip_g": 100, "carrot_g": 40, "spinach_g": 40, "gochujang_ml": 20}},
    {"dish": "Watermelon Feta Salad", "category": "Cold", "tier": "rotating", "base_demand": 9,
     "introduced_week": 45,
     "bom": {"watermelon_g": 150, "feta_g": 40, "mint_g": 5, "olive_oil_ml": 10}},
    {"dish": "Butternut Squash Soup", "category": "Hot", "tier": "rotating", "base_demand": 10,
     "introduced_week": 60,
     "bom": {"butternut_squash_g": 220, "cream_ml": 30, "vegetable_stock_ml": 100, "ginger_g": 5}},
]

assert len(DISH_CATALOG) == 20, f"Expected 20 dishes, got {len(DISH_CATALOG)}"
