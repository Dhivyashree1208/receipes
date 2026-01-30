import json
import os
import re
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv('MONGO_URI')
client = MongoClient(MONGO_URI)
db = client.get_database() 
collection = db.recipes

def clean_number(val):
    if val == 'NaN' or val is None:
        return None
    try:
        if isinstance(val, (int, float)):
             return val
        return float(val)
    except (ValueError, TypeError):
        return None

def clean_nutrient(val):
    if isinstance(val, str):
        num_str = re.sub(r'[^0-9.]', '', val)
        try:
            return float(num_str) if num_str else None
        except ValueError:
            return None
    return val

def import_data():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(base_dir, '..', 'US_recipes_null.Pdf.json')
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)
        recipes_list = list(raw_data.values())
        
        cleaned_recipes = []
        for recipe in recipes_list:
            nutrients = recipe.get('nutrients', {})
            cleaned_nutrients = {}
            if isinstance(nutrients, dict):
                for k, v in nutrients.items():
                    cleaned_nutrients[k] = clean_nutrient(v)
            
            cleaned_recipe = {
                "cuisine": recipe.get('cuisine'),
                "title": recipe.get('title'),
                "rating": clean_number(recipe.get('rating')),
                "prep_time": clean_number(recipe.get('prep_time')),
                "cook_time": clean_number(recipe.get('cook_time')),
                "total_time": clean_number(recipe.get('total_time')),
                "description": recipe.get('description'),
                "nutrients": cleaned_nutrients,
                "serves": recipe.get('serves'),
                "image": recipe.get('image'),
                "instructions": recipe.get('instructions'),
                "ingredients": recipe.get('ingredients')
            }
            cleaned_recipes.append(cleaned_recipe)
        collection.delete_many({})
        if cleaned_recipes:
            collection.insert_many(cleaned_recipes)
        
        print("Data Imported Successfully!")
        
    except Exception as e:
        print(f"Error with data import: {e}")

if __name__ == '__main__':
    import_data()
